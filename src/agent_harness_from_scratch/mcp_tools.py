"""第 17 课：把受控的 MCP stdio 服务适配为本地工具。"""
import json
import queue
import subprocess
import sys
import threading
import time
from itertools import count
from pathlib import Path

PROTOCOL_VERSION = "2025-11-25"
SERVICE = "math"
APPROVED_TOOLS = frozenset({"add"})
DEFAULT_TIMEOUT = 5.0
DEFAULT_MAX_BYTES = 65536
_TYPES = ("string", "integer", "number", "boolean", "array", "object")


def default_command():
    """固定启动仓库示例服务，模型不能选择启动命令。"""
    return [sys.executable, str(Path(__file__).with_name("mcp_demo_server.py"))]


def _validate_schema(schema):
    if not isinstance(schema, dict) or schema.get("type") != "object":
        raise ValueError("外部工具参数模式无效")
    properties = schema.get("properties", {})
    if not isinstance(properties, dict):
        raise ValueError("外部工具参数模式无效")
    required = schema.get("required", [])
    if not isinstance(required, list) or any(not isinstance(key, str) for key in required):
        raise ValueError("外部工具参数模式无效")
    for key in required:
        if key not in properties:
            raise ValueError("外部工具必填参数未声明")
    for item in properties.values():
        if not isinstance(item, dict) or item.get("type") not in _TYPES:
            raise ValueError("外部工具参数类型无效")
    return schema


def expose(items, approved):
    """只暴露获准的远端工具，并为本地名称加 math__ 前缀避免冲突。"""
    if not isinstance(items, list):
        raise ValueError("外部工具列表无效")
    try:
        approved = set(approved)
    except TypeError as exc:
        raise ValueError("批准列表无效") from exc
    routes, schemas = {}, []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("外部工具声明无效")
        remote = item.get("name")
        if not isinstance(remote, str) or not remote:
            raise ValueError("外部工具名称无效")
        if remote not in approved:
            continue
        local = SERVICE + "__" + remote
        if local in routes:
            raise ValueError("外部工具重名")
        description = item.get("description", "")
        if not isinstance(description, str):
            raise ValueError("外部工具说明无效")
        schema = _validate_schema(item.get("inputSchema"))
        routes[local] = remote
        schemas.append({"type": "function", "function": {
            "name": local, "description": description, "parameters": schema,
        }})
    return routes, schemas


def validate_arguments(schema, args):
    """按输入 schema 做最小校验，整数参数拒绝 bool、浮点和字符串。"""
    if not isinstance(args, dict):
        raise ValueError("工具参数必须是对象")
    properties = schema.get("properties", {})
    for key in args:
        if key not in properties:
            raise ValueError(f"未知参数：{key}")
    for key in schema.get("required", []):
        if key not in args:
            raise ValueError(f"缺少参数：{key}")
    for key, value in args.items():
        kind = properties[key].get("type")
        if kind == "integer" and type(value) is not int:
            raise ValueError(f"参数 {key} 必须是整数")
        if kind == "string" and not isinstance(value, str):
            raise ValueError(f"参数 {key} 必须是字符串")
        if kind == "number" and (type(value) not in (int, float)):
            raise ValueError(f"参数 {key} 必须是数字")
        if kind == "boolean" and type(value) is not bool:
            raise ValueError(f"参数 {key} 必须是布尔值")
        if kind == "array" and not isinstance(value, list):
            raise ValueError(f"参数 {key} 必须是数组")
        if kind == "object" and not isinstance(value, dict):
            raise ValueError(f"参数 {key} 必须是对象")
    return args


def _result_text(result):
    if isinstance(result, dict) and isinstance(result.get("content"), list):
        texts = [block.get("text") for block in result["content"]
                 if isinstance(block, dict) and isinstance(block.get("text"), str)]
        if texts:
            return "\n".join(texts)
    return ""


def invoke(rpc, routes, name, args):
    """调用获准的外部工具，只接受文本结果并把 isError 转为异常。"""
    if name not in routes:
        raise ValueError("未批准的外部工具")
    result = rpc("tools/call", {"name": routes[name], "arguments": args})
    if not isinstance(result, dict):
        raise ValueError("外部工具返回格式无效")
    blocks = result.get("content")
    if (not isinstance(blocks, list) or not blocks
            or any(not isinstance(block, dict) or block.get("type") != "text"
                   for block in blocks)):
        raise ValueError("示例仅支持文本结果")
    text = "\n".join(block.get("text") for block in blocks)
    if result.get("isError"):
        raise ValueError(text)
    return text


class StdioClient:
    """每行一条 JSON-RPC 消息的受控 stdio 客户端。"""

    def __init__(self, command=None, *, timeout=DEFAULT_TIMEOUT,
                 max_bytes=DEFAULT_MAX_BYTES):
        if (not isinstance(timeout, (int, float)) or isinstance(timeout, bool)
                or timeout <= 0):
            raise ValueError("超时时间无效")
        if type(max_bytes) is not int or max_bytes <= 0:
            raise ValueError("响应长度上限无效")
        self.command = list(default_command() if command is None else command)
        if not self.command or any(not isinstance(part, str) or not part
                                   for part in self.command):
            raise ValueError("启动命令无效")
        self.timeout = float(timeout)
        self.max_bytes = max_bytes
        self._ids = count(1)
        self._lines = queue.Queue()
        self._stderr = []
        self._closed = False
        self.last_request = None
        try:
            self.process = subprocess.Popen(
                self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, bufsize=0,
            )
        except OSError as exc:
            raise RuntimeError(f"无法启动 MCP 服务：{exc}") from exc
        self._stdout_thread = threading.Thread(target=self._read_stdout, daemon=True)
        self._stderr_thread = threading.Thread(target=self._read_stderr, daemon=True)
        self._stdout_thread.start()
        self._stderr_thread.start()

    def _read_stdout(self):
        stream = self.process.stdout
        try:
            while True:
                line = stream.readline(self.max_bytes + 1)
                if not line:
                    break
                if len(line) > self.max_bytes or not line.endswith(b"\n"):
                    self._lines.put(("too_long", None))
                    return
                self._lines.put(("line", line))
        except (OSError, ValueError):
            pass
        finally:
            self._lines.put(("eof", None))

    def _read_stderr(self):
        stream = self.process.stderr
        try:
            for line in stream:
                self._stderr.append(line.decode("utf-8", "replace").rstrip())
                if len(self._stderr) > 50:
                    del self._stderr[0]
        except (OSError, ValueError):
            pass

    def diagnostics(self):
        return list(self._stderr)

    def _send(self, message):
        if self._closed:
            raise RuntimeError("MCP 连接已关闭")
        data = json.dumps(message, ensure_ascii=False).encode("utf-8") + b"\n"
        try:
            self.process.stdin.write(data)
            self.process.stdin.flush()
        except (BrokenPipeError, OSError, ValueError) as exc:
            raise RuntimeError("MCP 服务已关闭") from exc

    def notify(self, method, params=None):
        message = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        self._send(message)

    def request(self, method, params):
        if self._closed:
            raise RuntimeError("MCP 连接已关闭")
        request_id = next(self._ids)
        self._send({"jsonrpc": "2.0", "id": request_id, "method": method,
                    "params": params})
        deadline = time.monotonic() + self.timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self.close()
                raise RuntimeError(f"MCP 请求超时：{method}")
            try:
                kind, data = self._lines.get(timeout=remaining)
            except queue.Empty:
                self.close()
                raise RuntimeError(f"MCP 请求超时：{method}")
            if kind == "too_long":
                self.close()
                raise RuntimeError("MCP 响应过长")
            if kind == "eof":
                self.close()
                raise RuntimeError("MCP 服务提前退出")
            try:
                message = json.loads(data.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                self.close()
                raise RuntimeError("MCP 响应格式无效") from exc
            if not isinstance(message, dict):
                self.close()
                raise RuntimeError("MCP 响应格式无效")
            if "id" not in message:
                continue
            if message["id"] != request_id:
                self.close()
                raise RuntimeError("MCP 响应 ID 不匹配")
            if "error" in message:
                error = message["error"]
                self.last_request = {"id": request_id, "method": method,
                                     "params": params, "error": error}
                detail = error.get("message") if isinstance(error, dict) else error
                raise RuntimeError(f"MCP 协议错误：{detail}")
            result = message.get("result")
            self.last_request = {"id": request_id, "method": method,
                                 "params": params, "result": result}
            return result

    def initialize(self):
        result = self.request("initialize", {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {},
            "clientInfo": {"name": "agent-harness-from-scratch", "version": "0.1"},
        })
        if not isinstance(result, dict):
            raise RuntimeError("MCP 初始化结果无效")
        if result.get("protocolVersion") != PROTOCOL_VERSION:
            raise RuntimeError("MCP 协议版本不匹配")
        capabilities = result.get("capabilities")
        if (not isinstance(capabilities, dict)
                or not isinstance(capabilities.get("tools"), dict)):
            raise RuntimeError("MCP 服务未声明工具能力")
        self.notify("notifications/initialized")
        return result

    def list_tools(self):
        tools, cursor, seen = [], None, set()
        for _ in range(100):
            params = {} if cursor is None else {"cursor": cursor}
            result = self.request("tools/list", params)
            if not isinstance(result, dict) or not isinstance(result.get("tools"), list):
                raise RuntimeError("MCP 工具列表格式无效")
            tools.extend(result["tools"])
            cursor = result.get("nextCursor")
            if cursor is None:
                return tools
            if not isinstance(cursor, str) or not cursor or cursor in seen:
                raise RuntimeError("MCP 分页游标无效")
            seen.add(cursor)
        raise RuntimeError("MCP 工具列表分页过多")

    def close(self):
        if self._closed:
            return
        self._closed = True
        process = self.process
        try:
            if process.stdin is not None:
                process.stdin.close()
        except OSError:
            pass
        try:
            process.wait(timeout=0.5)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                process.wait(timeout=1.0)
            except subprocess.TimeoutExpired:
                process.kill()
                try:
                    process.wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    pass
        for stream in (process.stdout, process.stderr):
            try:
                if stream is not None:
                    stream.close()
            except OSError:
                pass
        for thread in (self._stdout_thread, self._stderr_thread):
            thread.join(timeout=1.0)


class McpSession:
    """一次已初始化的本地 MCP 会话，保存本地路由、schema 与最近调用信息。"""

    def __init__(self, client, routes, schemas):
        self.client = client
        self.routes = routes
        self.schemas = schemas
        self.last_call = None
        self._schemas = {
            schema["function"]["name"]: schema["function"]["parameters"]
            for schema in schemas
        }

    def call(self, local, args):
        remote = self.routes.get(local)
        if remote is None:
            self.last_call = {
                "service": SERVICE, "local": local, "remote": None,
                "request_id": None, "ok": False,
                "error": "未批准的外部工具", "text": "",
            }
            raise ValueError("未批准的外部工具")
        self.client.last_request = None
        try:
            validate_arguments(self._schemas[local], args)
            text = invoke(self.client.request, self.routes, local, args)
        except Exception as exc:
            request = self.client.last_request or {}
            self.last_call = {
                "service": SERVICE, "local": local, "remote": remote,
                "request_id": request.get("id"), "ok": False,
                "error": str(exc), "text": _result_text(request.get("result")),
            }
            raise
        request = self.client.last_request or {}
        self.last_call = {
            "service": SERVICE, "local": local, "remote": remote,
            "request_id": request.get("id"), "ok": True, "text": text,
        }
        return text

    def close(self):
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def connect_mcp(command=None, approved=APPROVED_TOOLS,
                timeout=DEFAULT_TIMEOUT, max_bytes=DEFAULT_MAX_BYTES):
    """启动示例服务，完成初始化和工具发现，返回已获准的本地会话。"""
    client = StdioClient(command, timeout=timeout, max_bytes=max_bytes)
    try:
        client.initialize()
        items = client.list_tools()
        routes, schemas = expose(items, approved)
        if not routes:
            raise RuntimeError("没有获准的外部工具")
        return McpSession(client, routes, schemas)
    except Exception:
        client.close()
        raise
