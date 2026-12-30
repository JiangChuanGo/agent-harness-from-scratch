import json
import os
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
from urllib.request import Request, urlopen

from .web import (
    Handler, LiveSession, NOTES, close_sessions, experiment, file_payload,
    get_session, run_live_session, snapshot_files,
)


class FileTrackingTest(unittest.TestCase):
    def test_notes_run_tracks_memory_change(self):
        events = []
        answer, _ = experiment(
            "notes", None, NOTES, budget=7, track_files=True, emit=events.append
        )
        self.assertEqual(answer, "周五前确认场地。")
        start = {file["name"]: file for file in events[0]["files"]}
        end = {file["name"]: file for file in events[-1]["files"]}
        self.assertEqual(start["memory.json"]["content"], "{}")
        self.assertFalse(start["memory.json"]["changed"])
        self.assertTrue(end["memory.json"]["changed"])
        self.assertIn("answer_style", end["memory.json"]["content"])
        self.assertFalse(end["notes.txt"]["changed"])
        self.assertIn("周五前确认场地。", end["notes.txt"]["content"])

    def test_math_run_tracks_memory_change(self):
        events = []
        answer, _ = experiment(
            "math", None, NOTES, track_files=True, emit=events.append
        )
        self.assertEqual(answer, "14")
        end = {file["name"]: file for file in events[-1]["files"]}
        self.assertTrue(end["memory.json"]["changed"])
        self.assertNotIn("notes.txt", end)

    def test_payload_handles_create_modify_and_delete(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            memory = root / "memory.json"
            memory.write_text("{}", encoding="utf-8")
            workspace = root / "workspace"
            workspace.mkdir()
            old = workspace / "old.txt"
            old.write_text("old", encoding="utf-8")
            baseline = snapshot_files(memory, workspace)

            memory.write_text('{"k": "v"}', encoding="utf-8")
            old.write_text("changed", encoding="utf-8")
            new = workspace / "new.txt"
            new.write_text("new", encoding="utf-8")
            payload = {item["name"]: item for item in
                       file_payload(memory, workspace, baseline)}
            self.assertTrue(payload["memory.json"]["changed"])
            self.assertTrue(payload["old.txt"]["changed"])
            self.assertEqual(payload["old.txt"]["initial"], "old")
            self.assertEqual(payload["old.txt"]["content"], "changed")
            self.assertIsNone(payload["new.txt"]["initial"])
            self.assertTrue(payload["new.txt"]["changed"])

            old.unlink()
            payload = {item["name"]: item for item in
                       file_payload(memory, workspace, baseline)}
            self.assertFalse(payload["old.txt"]["exists"])
            self.assertTrue(payload["old.txt"]["changed"])
            self.assertIsNone(payload["old.txt"]["content"])

    def test_without_tracking_events_have_no_files(self):
        events = []
        experiment("notes", None, NOTES, budget=7, emit=events.append)
        self.assertTrue(events)
        self.assertFalse(any("files" in event for event in events))


class ConfigEndpointTest(unittest.TestCase):
    def tearDown(self):
        close_sessions()

    def test_config_endpoint_reports_live_without_leaking_key(self):
        with patch.dict(os.environ, {"LLM_API_KEY": "sk-secret"}, clear=False):
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                url = f"http://127.0.0.1:{server.server_port}/config"
                with urlopen(url) as response:
                    body = response.read().decode("utf-8")
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)
        data = json.loads(body)
        self.assertTrue(data["live"])
        self.assertNotIn("sk-secret", body)
        self.assertNotIn("api_key", data)


class LiveSessionTest(unittest.TestCase):
    def tearDown(self):
        close_sessions()

    def test_history_accumulates_and_clear_keeps_memory(self):
        session = LiveSession()
        try:
            replies = iter([
                {"role": "assistant", "tool_calls": [{
                    "id": "m1",
                    "type": "function",
                    "function": {
                        "name": "remember",
                        "arguments": '{"key": "answer_style", "value": "简洁"}',
                    },
                }]},
                {"role": "assistant", "content": "记住了"},
                {"role": "assistant", "content": "第二轮回答"},
                {"role": "assistant", "content": "新话题回答"},
            ])
            seen = []

            def model(messages, tools):
                seen.append(messages)
                return next(replies)

            events = []
            answer, history = run_live_session(
                session, "记住我喜欢简洁", model, budget=10,
                track_files=True, emit=events.append,
            )
            self.assertEqual(answer, "记住了")
            self.assertEqual(
                [m["role"] for m in history],
                ["system", "user", "assistant", "tool", "assistant"],
            )
            self.assertIn("answer_style", session.memory_path.read_text(encoding="utf-8"))

            answer2, history2 = run_live_session(
                session, "第二轮", model, budget=10
            )
            self.assertEqual(answer2, "第二轮回答")
            self.assertEqual(history2[1]["content"], "记住我喜欢简洁")
            self.assertEqual(history2[-2], {"role": "user", "content": "第二轮"})
            self.assertEqual(history2[-1], {"role": "assistant", "content": "第二轮回答"})
            self.assertEqual(seen[2][-1]["role"], "user")
            self.assertEqual(seen[2][-1]["content"].splitlines()[0], "第二轮")
            self.assertIn("answer_style：简洁", seen[2][-1]["content"])

            session.clear()
            self.assertIsNone(session.history)
            files = {file["name"]: file for file in session.files()}
            self.assertTrue(files["memory.json"]["changed"])
            self.assertIn("answer_style", files["memory.json"]["content"])

            answer3, history3 = run_live_session(
                session, "新话题", model, budget=10
            )
            self.assertEqual(answer3, "新话题回答")
            self.assertEqual(
                [m["role"] for m in history3],
                ["system", "user", "assistant"],
            )
            self.assertNotIn("第二轮", json.dumps(history3, ensure_ascii=False))
            self.assertIn("answer_style", seen[-1][1]["content"])
        finally:
            session.close()


class LiveSessionEndpointTest(unittest.TestCase):
    def tearDown(self):
        close_sessions()

    def post_json(self, port, path, payload):
        request = Request(
            f"http://127.0.0.1:{port}{path}",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Origin": f"http://127.0.0.1:{port}",
            },
            method="POST",
        )
        with urlopen(request) as response:
            return response.read().decode("utf-8")

    def test_live_conversation_accumulates_and_clear_keeps_memory(self):
        replies = iter([
            {"role": "assistant", "tool_calls": [{
                "id": "m1",
                "type": "function",
                "function": {
                    "name": "remember",
                    "arguments": '{"key": "answer_style", "value": "简洁"}',
                },
            }]},
            {"role": "assistant", "content": "记住了"},
            {"role": "assistant", "content": "第二轮回答"},
            {"role": "assistant", "content": "新话题回答"},
        ])
        seen = []

        def model(messages, tools):
            seen.append(messages)
            return next(replies)

        with patch("src.agent_harness_from_scratch.web.call_model", model):
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                port = server.server_port
                base = {
                    "mode": "live", "notes": "x", "budget": 10,
                    "session": "test-live-session",
                }
                events1 = [
                    json.loads(line) for line in
                    self.post_json(port, "/run", {**base, "task": "记住我喜欢简洁"}).splitlines()
                    if line.strip()
                ]
                self.assertEqual(events1[-1]["kind"], "finish")
                self.assertEqual(events1[-1]["data"], "记住了")
                self.assertEqual(
                    [m["role"] for m in events1[-1]["history"]],
                    ["system", "user", "assistant", "tool", "assistant"],
                )

                events2 = [
                    json.loads(line) for line in
                    self.post_json(port, "/run", {**base, "task": "第二轮"}).splitlines()
                    if line.strip()
                ]
                history2 = events2[-1]["history"]
                self.assertEqual(events2[-1]["data"], "第二轮回答")
                self.assertEqual(history2[1]["content"], "记住我喜欢简洁")
                self.assertIn("第二轮", [m.get("content") for m in history2])

                cleared = json.loads(
                    self.post_json(port, "/clear", {"session": "test-live-session"})
                )
                files = {file["name"]: file for file in cleared["files"]}
                self.assertTrue(files["memory.json"]["changed"])
                self.assertIn("answer_style", files["memory.json"]["content"])

                events3 = [
                    json.loads(line) for line in
                    self.post_json(port, "/run", {**base, "task": "新话题"}).splitlines()
                    if line.strip()
                ]
                history3 = events3[-1]["history"]
                self.assertEqual(events3[-1]["data"], "新话题回答")
                self.assertEqual(
                    [m["role"] for m in history3],
                    ["system", "user", "assistant"],
                )
                self.assertNotIn("第二轮", json.dumps(history3, ensure_ascii=False))
                self.assertIn("answer_style", seen[-1][1]["content"])
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)


class FeatureEndpointTest(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_port

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        close_sessions()

    def post(self, path, payload):
        request = Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Origin": f"http://127.0.0.1:{self.port}",
            },
            method="POST",
        )
        with urlopen(request) as response:
            return response.read().decode("utf-8")

    def run_events(self, payload):
        return [json.loads(line) for line in
                self.post("/run", payload).splitlines() if line.strip()]

    def test_stream_compact_skills_mcp_and_evaluate(self):
        base = {"mode": "math", "task": "x", "notes": "n", "budget": 7,
                "session": "feature-session"}
        events = self.run_events({**base, "stream": True})
        self.assertEqual(events[-1]["kind"], "finish")
        self.assertEqual(events[-1]["data"], "14")
        self.assertTrue(any(e["kind"] == "delta" for e in events))

        events = self.run_events({**base, "budget": 5, "compact": True})
        self.assertEqual(events[-1]["data"], "14")
        requests = [e for e in events
                    if e["kind"] == "request" and e["agent"] == "main"]
        facts = requests[-1]["data"]["facts"]
        self.assertEqual(facts[-1]["call_id"], "sum")
        self.assertEqual(facts[-1]["value"], 14)

        events = self.run_events({**base, "mode": "skills"})
        self.assertEqual(events[-1]["data"], "复核相等：14")
        events = self.run_events({**base, "mode": "mcp"})
        self.assertEqual(events[-1]["data"], "14")
        mcp = [e for e in events if e["kind"] == "mcp"]
        self.assertEqual(mcp[0]["data"]["remote"], "add")
        self.assertEqual(mcp[0]["data"]["text"], "14")

        report = json.loads(self.post(
            "/evaluate", {"session": "feature-session",
                          "cases": ["default", "direct_guess"]}
        ))["report"]
        self.assertEqual(report["summary"], {"total": 2, "passed": 2, "failed": 0})
        self.assertEqual(len(report["cases"][0]["events"]), 32)
        self.assertTrue(report["cases"][1]["events"])

    def test_pause_resume_and_clear_checkpoint(self):
        base = {"mode": "math", "task": "x", "notes": "n", "budget": 7,
                "session": "pause-session"}
        events = self.run_events({**base, "pause_after": 2})
        self.assertEqual(events[-1]["kind"], "paused")
        self.assertEqual(events[-1]["data"]["completed_steps"], 2)
        resumed = self.run_events({**base, "resume": True})
        self.assertEqual(resumed[-1]["kind"], "finish")
        self.assertEqual(resumed[-1]["data"], "14")
        self.assertEqual(sum(1 for e in resumed if e["kind"] == "resume"), 1)

        paused = json.loads(self.post("/pause", {"session": "pause-session"}))
        self.assertTrue(paused["paused"])
        session = get_session("pause-session")
        self.assertTrue(session.pause_requested)
        checkpoint = session.checkpoint_path("math")
        self.assertTrue(checkpoint.exists())
        cleared = json.loads(self.post("/clear", {"session": "pause-session"}))
        self.assertIn("files", cleared)
        self.assertFalse(session.pause_requested)
        self.assertFalse(checkpoint.exists())


if __name__ == "__main__":
    unittest.main()
