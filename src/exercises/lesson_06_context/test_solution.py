"""第 6 课练习参考答案测试。"""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from .solution import loop
from .solution.context import build_context


def assistant_call(call_id: str, *extra_ids: str) -> dict:
    ids = (call_id, *extra_ids)
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": item_id,
                "type": "function",
                "function": {"name": "add_one", "arguments": '{"amount": 1}'},
            }
            for item_id in ids
        ],
    }


def tool_result(call_id: str, value: str) -> dict:
    return {"role": "tool", "tool_call_id": call_id, "content": value}


HEAD = [
    {"role": "system", "content": "system"},
    {"role": "user", "content": "目标：3"},
]


class Lesson06SolutionTest(unittest.TestCase):
    def test_keeps_all_messages_when_within_budget(self) -> None:
        messages = [
            *HEAD,
            assistant_call("call_1"),
            tool_result("call_1", "1"),
            assistant_call("call_2"),
            tool_result("call_2", "2"),
        ]
        self.assertEqual(build_context(messages, 6), messages)

    def test_trims_oldest_complete_groups(self) -> None:
        messages = [
            *HEAD,
            assistant_call("call_1"),
            tool_result("call_1", "1"),
            assistant_call("call_2"),
            tool_result("call_2", "2"),
            assistant_call("call_3"),
            tool_result("call_3", "3"),
        ]
        original = [dict(message) for message in messages]

        result = build_context(messages, 6)

        self.assertEqual(result, [*HEAD, *messages[4:]])
        self.assertEqual(messages, original)
        assistant_ids = {
            call["id"]
            for message in result
            if message["role"] == "assistant"
            for call in message.get("tool_calls", [])
        }
        for message in result:
            if message["role"] == "tool":
                self.assertIn(message["tool_call_id"], assistant_ids)

    def test_multiple_tool_messages_group_stays_together(self) -> None:
        messages = [
            *HEAD,
            assistant_call("old"),
            tool_result("old", "0"),
            assistant_call("call_1", "call_2"),
            tool_result("call_1", "1"),
            tool_result("call_2", "3"),
            assistant_call("call_3"),
            tool_result("call_3", "4"),
        ]

        result = build_context(messages, 7)

        self.assertEqual(result, [*HEAD, *messages[4:]])
        self.assertIn(assistant_call("call_1", "call_2"), result)
        self.assertIn(tool_result("call_1", "1"), result)
        self.assertIn(tool_result("call_2", "3"), result)

    def test_budget_validation(self) -> None:
        with self.assertRaisesRegex(ValueError, "max_messages"):
            build_context(HEAD, 1)
        self.assertEqual(build_context([*HEAD, assistant_call("call_1"), tool_result("call_1", "1")], 2), HEAD)
        with self.assertRaisesRegex(ValueError, "system 和 user"):
            build_context([{"role": "user", "content": "3"}], 4)
        with self.assertRaisesRegex(ValueError, "前两条"):
            build_context(
                [
                    {"role": "user", "content": "3"},
                    {"role": "system", "content": "system"},
                ],
                4,
            )

    def test_run_sends_trimmed_context_and_preserves_pairs(self) -> None:
        contexts = []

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

        with patch.object(loop, "call_model", side_effect=fake_model):
            with redirect_stdout(io.StringIO()):
                result, messages = loop.run(target=3, max_context_messages=4)

        self.assertEqual(result, 3)
        self.assertEqual([len(context) for context in contexts], [2, 4, 4, 4])
        for context in contexts:
            self.assertLessEqual(len(context), 4)
            assistant_ids = {
                call["id"]
                for message in context
                if message["role"] == "assistant"
                for call in message.get("tool_calls", [])
            }
            for message in context:
                if message["role"] == "tool":
                    self.assertIn(message["tool_call_id"], assistant_ids)
        self.assertEqual(len(messages), 9)


if __name__ == "__main__":
    unittest.main()
