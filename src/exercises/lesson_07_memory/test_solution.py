"""第 7 课练习参考答案测试。"""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from .solution import loop
from .solution.memory import load_state, save_state


def assistant_call(call_id: str) -> dict:
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": call_id,
                "type": "function",
                "function": {"name": "add_one", "arguments": '{"amount": 1}'},
            }
        ],
    }


def tool_result(call_id: str, value: str) -> dict:
    return {"role": "tool", "tool_call_id": call_id, "content": value}


HEAD = [
    {"role": "system", "content": "system"},
    {"role": "user", "content": "目标：3"},
]


class Lesson07SolutionTest(unittest.TestCase):
    def test_load_missing_file_returns_none(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNone(load_state(Path(tmp) / "missing.json"))

    def test_save_and_load_roundtrip(self) -> None:
        state = {
            "target": 3,
            "count": 2,
            "messages": [*HEAD, assistant_call("call_1"), tool_result("call_1", "1")],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "state.json"

            save_state(path, state)

            self.assertEqual(load_state(path), state)
            raw = path.read_text(encoding="utf-8")
            self.assertIn("目标：3", raw)
            self.assertNotIn("\\u76ee\\u6807", raw)
            self.assertFalse((path.parent / "state.json.tmp").exists())

    def test_load_rejects_invalid_state(self) -> None:
        invalid_contents = {
            "不是合法 JSON": "{not json",
            "顶层不是对象": "[]",
            "缺少 target": json.dumps({"count": 0, "messages": []}),
            "target 是 bool": json.dumps({"target": True, "count": 0, "messages": []}),
            "count 类型错误": json.dumps({"target": 3, "count": "0", "messages": []}),
            "messages 不是列表": json.dumps({"target": 3, "count": 0, "messages": {}}),
            "messages 元素不是对象": json.dumps(
                {"target": 3, "count": 0, "messages": ["bad"]}
            ),
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            for name, content in invalid_contents.items():
                with self.subTest(name=name):
                    path.write_text(content, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_state(path)

    def test_run_resumes_from_checkpoint(self) -> None:
        contexts: list[list[dict]] = []

        def fake_model(messages, tools=None):
            contexts.append(messages)
            last_tool = next(
                (message for message in reversed(messages) if message["role"] == "tool"),
                None,
            )
            count = int(last_tool["content"]) if last_tool else 0
            if count >= 3:
                return {"role": "assistant", "content": "完成，计数是 3。"}
            return assistant_call(f"call_{len(contexts)}")

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            with patch.object(loop, "call_model", side_effect=fake_model):
                with redirect_stdout(io.StringIO()):
                    with self.assertRaisesRegex(RuntimeError, "2 轮"):
                        loop.run(
                            target=3,
                            max_steps=2,
                            max_context_messages=4,
                            memory_path=path,
                            reset=True,
                        )

                    interrupted = load_state(path)
                    self.assertEqual(interrupted["target"], 3)
                    self.assertEqual(interrupted["count"], 2)
                    self.assertEqual(len(interrupted["messages"]), 6)

                    result, messages = loop.run(
                        target=3,
                        max_steps=10,
                        max_context_messages=4,
                        memory_path=path,
                    )

            self.assertEqual(result, 3)
            self.assertEqual(len(messages), 9)
            self.assertEqual([len(context) for context in contexts], [2, 4, 4, 4])
            final_state = load_state(path)
            self.assertEqual(final_state["count"], 3)
            self.assertEqual(len(final_state["messages"]), 9)

            for context in contexts:
                assistant_ids = {
                    call["id"]
                    for message in context
                    if message["role"] == "assistant"
                    for call in message.get("tool_calls", [])
                }
                for message in context:
                    if message["role"] == "tool":
                        self.assertIn(message["tool_call_id"], assistant_ids)

    def test_target_mismatch_raises_without_changing_state(self) -> None:
        state = {
            "target": 3,
            "count": 2,
            "messages": [*HEAD, assistant_call("call_1"), tool_result("call_1", "1")],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            save_state(path, state)

            with patch.object(loop, "call_model") as mocked_model:
                with self.assertRaisesRegex(ValueError, "不一致"):
                    loop.run(target=5, memory_path=path)

            mocked_model.assert_not_called()
            self.assertEqual(load_state(path), state)

    def test_reset_starts_fresh_even_if_state_exists(self) -> None:
        state = {
            "target": 3,
            "count": 2,
            "messages": [*HEAD, assistant_call("call_1"), tool_result("call_1", "1")],
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            save_state(path, state)

            def fake_model(messages, tools=None):
                return {"role": "assistant", "content": "新的开始。"}

            with patch.object(loop, "call_model", side_effect=fake_model):
                with redirect_stdout(io.StringIO()):
                    result, messages = loop.run(
                        target=5,
                        max_steps=1,
                        memory_path=path,
                        reset=True,
                    )

            self.assertEqual(result, 0)
            self.assertEqual(len(messages), 3)
            saved = load_state(path)
            self.assertEqual(saved["target"], 5)
            self.assertEqual(saved["count"], 0)
            self.assertEqual(saved["messages"], messages)


if __name__ == "__main__":
    unittest.main()
