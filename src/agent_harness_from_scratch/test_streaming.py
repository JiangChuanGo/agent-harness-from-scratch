import unittest
from unittest.mock import patch

from . import loop
from .demo import TASK, action, demo_model
from .loop import run
from .streaming import assemble, reply_chunks, stream_model


class StreamingTest(unittest.TestCase):
    def test_assemble_text_and_deltas(self):
        deltas = []
        reply = assemble([
            {"kind": "text", "text": "你"},
            {"kind": "text", "text": "好"},
            {"kind": "end"},
        ], deltas.append)
        self.assertEqual(reply, {"role": "assistant", "content": "你好"})
        self.assertEqual([part["kind"] for part in deltas], ["text", "text"])

    def test_assemble_interleaved_tools(self):
        chunks = [
            {"kind": "tool", "index": 0, "id": "a", "name": "add", "arguments": '{"a":2,'},
            {"kind": "tool", "index": 1, "id": "b", "name": "add", "arguments": '{"a":5,'},
            {"kind": "tool", "index": 0, "arguments": '"b":3}'},
            {"kind": "tool", "index": 1, "arguments": '"b":9}'},
            {"kind": "end"},
        ]
        reply = assemble(chunks, None)
        self.assertEqual(reply["content"], None)
        self.assertEqual(reply["tool_calls"][0]["id"], "a")
        self.assertEqual(reply["tool_calls"][0]["function"]["arguments"], '{"a":2,"b":3}')
        self.assertEqual(reply["tool_calls"][1]["id"], "b")
        self.assertEqual(reply["tool_calls"][1]["function"]["arguments"], '{"a":5,"b":9}')

    def test_assemble_rejects_invalid_chunks(self):
        with self.assertRaisesRegex(ValueError, "工具序号不连续"):
            assemble([
                {"kind": "tool", "index": 1, "id": "x", "name": "add", "arguments": "{}"},
                {"kind": "end"},
            ], None)
        with self.assertRaisesRegex(ValueError, "工具序号无效"):
            assemble([{"kind": "tool", "index": -1}], None)
        with self.assertRaisesRegex(ValueError, "未知分片"):
            assemble([{"kind": "other"}], None)
        with self.assertRaisesRegex(RuntimeError, "响应提前中断"):
            assemble([{"kind": "text", "text": "半"}], None)

    def test_reply_chunks_and_single_model_call(self):
        calls = []

        def model(messages, tools=None):
            calls.append((messages, tools))
            return {"role": "assistant", "content": "你好",
                    "tool_calls": [action("c1", "add", a=2, b=3)]}

        chunks = list(stream_model(model, [{"role": "user", "content": "x"}]))
        self.assertEqual(len(calls), 1)
        self.assertEqual(chunks[-1], {"kind": "end"})
        reply = assemble(chunks, None)
        self.assertEqual(reply["content"], "你好")
        self.assertEqual(reply["tool_calls"][0]["function"]["name"], "add")
        self.assertEqual(list(reply_chunks({"role": "assistant", "content": ""}))[-1],
                         {"kind": "end"})

    def test_stream_loop_events_and_history(self):
        plain_events, stream_events = [], []
        plain_answer, plain_history = run(TASK, demo_model, emit=plain_events.append)
        stream_answer, stream_history = run(
            TASK, demo_model, stream=True, emit=stream_events.append
        )
        self.assertEqual(stream_answer, plain_answer)
        self.assertEqual(stream_history, plain_history)
        self.assertTrue(any(e["kind"] == "delta" for e in stream_events))
        kinds = [e["kind"] for e in stream_events]
        first_delta = kinds.index("delta")
        self.assertLess(first_delta, kinds.index("response"))
        self.assertTrue(all(e["kind"] != "delta" for e in plain_events))

    def test_run_ids_and_parent_fields(self):
        events = []
        run(TASK, demo_model, emit=events.append)
        main_ids = {e["run_id"] for e in events if e["agent"] == "main"}
        child_ids = {e["run_id"] for e in events if e["agent"] == "child"}
        self.assertEqual(len(main_ids), 1)
        self.assertEqual(len(child_ids), 1)
        main_id = next(iter(main_ids))
        child_events = [e for e in events if e["agent"] == "child"]
        self.assertTrue(all(e["parent_run_id"] == main_id for e in child_events))
        self.assertEqual(child_events[0]["parent_call_id"], "part")

    def test_interrupted_stream_executes_no_tools(self):
        def broken_stream(model, messages, tools=None):
            yield {"kind": "tool", "index": 0, "id": "x", "name": "add",
                   "arguments": '{"a":2,"b":3}'}

        events = []
        with patch.object(loop, "stream_model", broken_stream):
            with self.assertRaisesRegex(RuntimeError, "响应提前中断"):
                run("x", demo_model, stream=True, emit=events.append)
        self.assertEqual(events[-1]["kind"], "error")
        self.assertFalse(any(e["kind"] == "call" for e in events))


if __name__ == "__main__":
    unittest.main()
