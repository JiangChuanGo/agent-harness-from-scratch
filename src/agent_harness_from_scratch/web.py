"""本地教学工作台。每次 POST 运行一次，逐行发送事件。"""
import json
import os
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock

from ..lessons.lesson_10_subagent.client import call_model
from .config import apply_config
from .demo import (
    NOTES_TASK, TASK, compact_model, demo_model, mcp_model, notes_model,
    skills_model,
)
from .evaluation import CASES, run_cases
from .loop import run
from .mcp_tools import connect_mcp
from .skills import load_catalog

NOTES = "周五前确认场地。\n联系人稍后补充。"
SKILL_DEMO = Path(__file__).with_name("skill_demo")
SKILL_TASK = "请按技能目录复核 5 + 9。"
MAX_SESSION_ID = 128
_sessions = {}
_sessions_lock = Lock()


def _read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except (FileNotFoundError, OSError, UnicodeDecodeError):
        return None


def snapshot_files(memory_path, workspace=None):
    """返回当前 memory.json 与工作区文件的快照，键为 kind:name。"""
    files = {}
    if memory_path is not None:
        files["memory:memory.json"] = (
            "memory.json", "memory", _read_text(memory_path)
        )
    if workspace is not None:
        workspace = Path(workspace)
        if workspace.exists():
            for path in sorted(workspace.rglob("*")):
                if path.is_file():
                    name = path.relative_to(workspace).as_posix()
                    files["workspace:" + name] = (
                        name, "workspace", _read_text(path)
                    )
    return files


def file_payload(memory_path, workspace, baseline):
    """对比运行前基线，生成工作台 Files 标签需要的文件清单。"""
    current = snapshot_files(memory_path, workspace)
    keys = sorted(
        set(baseline) | set(current),
        key=lambda key: (0 if key.startswith("memory:") else 1, key),
    )
    files = []
    for key in keys:
        name, kind, content = current.get(key) or baseline[key]
        existed = key in baseline
        exists = key in current
        initial = baseline[key][2] if existed else None
        files.append({
            "name": name,
            "kind": kind,
            "exists": exists and content is not None,
            "changed": exists != existed or (exists and content != initial),
            "initial": initial,
            "content": content if exists else None,
        })
    return files


class LiveSession:
    """自由任务会话：保留 memory.json 与跨轮消息历史，/clear 只清历史。"""

    def __init__(self):
        self._folder = TemporaryDirectory()
        self.memory_path = Path(self._folder.name) / "memory.json"
        self.memory_path.write_text("{}", encoding="utf-8")
        self.baseline = snapshot_files(self.memory_path)
        self.history = None
        self.pause_requested = False
        self.lock = Lock()

    def files(self):
        return file_payload(self.memory_path, None, self.baseline)

    def checkpoint_path(self, mode):
        return Path(self._folder.name) / f"checkpoint-{mode}.json"

    def clear(self):
        self.history = None
        self.pause_requested = False
        for path in Path(self._folder.name).glob("checkpoint-*.json"):
            path.unlink(missing_ok=True)

    def close(self):
        self._folder.cleanup()


def get_session(session_id):
    with _sessions_lock:
        session = _sessions.get(session_id)
        if session is None:
            session = LiveSession()
            _sessions[session_id] = session
        return session


def close_sessions():
    with _sessions_lock:
        for session in _sessions.values():
            session.close()
        _sessions.clear()


def run_live_session(session, task, model=None, *, budget=7,
                     track_files=False, emit=None, **options):
    """在持久会话中运行一轮自由任务，成功后才提交新的历史。"""
    model = call_model if model is None else model

    def send(event):
        if track_files:
            event["files"] = session.files()
        if emit is not None:
            emit(event)

    answer, history = run(task, model, max_steps=8, budget=budget,
                          memory_path=session.memory_path,
                          history=session.history, emit=send, **options)
    if answer is not None:
        session.history = history
    return answer, history


def experiment(mode, task, notes, **options):
    track_files = options.pop("track_files", False)
    emit = options.pop("emit", None)
    with TemporaryDirectory() as folder:
        root = Path(folder)
        workspace = root / "workspace"
        workspace.mkdir()
        memory_path = root / "memory.json"
        # 恢复时由检查点恢复记忆，不把新建空文件当作外部持久记忆快照。
        if options.get("resume") is None:
            memory_path.write_text("{}", encoding="utf-8")
        run_options = {}
        if mode == "notes":
            (workspace / "notes.txt").write_text(notes, encoding="utf-8")
            model, run_task = notes_model, NOTES_TASK
            run_options["workspace"] = str(workspace)
        elif mode == "math":
            model = compact_model if options.get("compact") else demo_model
            run_task = TASK
        elif mode == "skills":
            model, run_task = skills_model, SKILL_TASK
            run_options["skill_root"] = SKILL_DEMO
            run_options["skill_catalog"] = load_catalog(SKILL_DEMO)
        elif mode == "mcp":
            model, run_task = mcp_model, TASK
        elif mode == "live":
            model, run_task = call_model, task
        else:
            raise ValueError(f"未知模式：{mode}")
        tracked_workspace = workspace if mode == "notes" else None
        baseline = snapshot_files(memory_path, tracked_workspace)

        def send(event):
            if track_files:
                event["files"] = file_payload(
                    memory_path, tracked_workspace, baseline
                )
            if emit is not None:
                emit(event)

        call_options = {**run_options, **options}
        with ExitStack() as stack:
            if mode == "mcp":
                call_options["mcp"] = stack.enter_context(connect_mcp())
            return run(run_task, model, memory_path=memory_path, emit=send,
                       **call_options)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            body = Path(__file__).with_name("workbench.html").read_bytes()
            mime = "text/html"
        elif self.path == "/config":
            body = json.dumps(dict(
                notes=NOTES, notesTask=NOTES_TASK, mathTask=TASK,
                skillsTask=SKILL_TASK, mcpTask=TASK,
                live=bool(os.getenv("LLM_API_KEY", "").strip()),
                skillCatalogs=[{"id": "verify", "label": "verify 示例（10 份指南）"}],
                mcpServices=[{"id": "math", "label": "math（仅批准 add）"}],
                evaluation=[{"id": case["id"], "title": case["title"]}
                            for case in CASES],
            )).encode()
            mime = "application/json"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        address = f"127.0.0.1:{self.server.server_port}"
        if (self.headers.get("Host") != address or
                self.headers.get("Origin") != "http://" + address or
                self.headers.get_content_type() != "application/json"):
            self.send_error(403)
            return None
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 65536:
                self.send_error(413)
                return None
            return json.loads(self.rfile.read(size))
        except (ValueError, UnicodeDecodeError):
            self.send_error(400)
            return None

    def _session_id(self, data):
        session_id = data.get("session", "default")
        if (not isinstance(session_id, str) or not session_id.strip()
                or len(session_id) > MAX_SESSION_ID):
            self.send_error(400)
            return None
        return session_id

    def do_POST(self):
        if self.path not in ("/run", "/clear", "/evaluate", "/pause"):
            return self.send_error(404)
        data = self._read_json()
        if data is None:
            return
        if not isinstance(data, dict):
            return self.send_error(400)
        session_id = self._session_id(data)
        if session_id is None:
            return
        if self.path == "/clear":
            return self._clear(session_id)
        if self.path == "/pause":
            return self._pause(session_id)
        if self.path == "/evaluate":
            return self._evaluate(data)
        try:
            mode, budget = data["mode"], data["budget"]
            task, notes = data["task"], data["notes"]
            stream = data.get("stream", False)
            compact = data.get("compact", False)
            compact_limit = data.get("compact_limit", 8192)
            compact_reserve = data.get("compact_reserve", 1024)
            pause_after = data.get("pause_after", 0)
            resume = data.get("resume", False)
            skill_catalog = data.get("skill_catalog", "verify")
            mcp_service = data.get("mcp_service", "math")
            if (mode not in ("notes", "math", "live", "skills", "mcp")
                    or type(budget) is not int or not 2 <= budget <= 100
                    or not isinstance(notes, str)
                    or not isinstance(task, str) or not task.strip()
                    or type(stream) is not bool or type(compact) is not bool
                    or type(compact_limit) is not int
                    or type(compact_reserve) is not int
                    or not 0 < compact_limit <= 1000000
                    or not 0 <= compact_reserve < compact_limit
                    or type(pause_after) is not int
                    or not 0 <= pause_after <= 100
                    or type(resume) is not bool
                    or skill_catalog not in ("verify",)
                    or mcp_service not in ("math",)):
                return self.send_error(400)
        except (KeyError, TypeError):
            return self.send_error(400)

        self.send_response(200)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

        def send(event):
            self.wfile.write(json.dumps(event, ensure_ascii=False).encode() + b"\n")
            self.wfile.flush()

        try:
            session = get_session(session_id)
            with session.lock:
                session.pause_requested = False
                checkpoint = session.checkpoint_path(mode)
                def should_stop(step):
                    return session.pause_requested or (not resume and 0 < pause_after <= step)

                common = dict(
                    budget=budget, track_files=True, emit=send,
                    stream=stream, compact=compact,
                    compact_limit=compact_limit, compact_reserve=compact_reserve,
                    checkpoint=checkpoint, stop_after=should_stop,
                )
                if resume:
                    common["resume"] = checkpoint
                if mode == "live":
                    run_live_session(session, task, **common)
                else:
                    experiment(mode, task, notes, **common)
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception as exc:
            # 循环已发送 error，额外标记传输结束，兼容初始化失败。
            try:
                send({"failure": str(exc)})
            except (BrokenPipeError, ConnectionResetError):
                pass

    def _evaluate(self, data):
        cases = None
        try:
            ids = data.get("cases")
            if ids is not None:
                if (not isinstance(ids, list) or not ids
                        or any(not isinstance(item, str) for item in ids)):
                    return self.send_error(400)
                by_id = {case["id"]: case for case in CASES}
                if any(item not in by_id for item in ids):
                    return self.send_error(400)
                cases = [by_id[item] for item in ids]
        except (KeyError, TypeError):
            return self.send_error(400)
        try:
            report = run_cases(cases, include_events=True)
            payload = {"report": report}
        except Exception as exc:
            payload = {"failure": str(exc)}
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def _pause(self, session_id):
        session = get_session(session_id)
        session.pause_requested = True
        body = json.dumps({"paused": True}).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def _clear(self, session_id):
        session = get_session(session_id)
        with session.lock:
            session.clear()
            files = session.files()
        body = json.dumps({"files": files}, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)


def serve(port):
    try:
        apply_config()
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc
    try:
        with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
            print(f"agent harness from scratch  http://127.0.0.1:{server.server_port}  ·  Ctrl+C 停止", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    finally:
        close_sessions()
