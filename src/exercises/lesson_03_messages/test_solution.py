"""第 3 课练习参考答案测试。"""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from .solution import loop


class Lesson03SolutionTest(unittest.TestCase):
    def test_records_full_history(self) -> None:
        with redirect_stdout(io.StringIO()):
            result, messages = loop.run(target=3)

        self.assertEqual(result, 3)
        self.assertEqual(
            [message["role"] for message in messages],
            [
                "system",
                "user",
                "assistant",
                "tool",
                "assistant",
                "tool",
                "assistant",
                "tool",
                "assistant",
            ],
        )
        self.assertEqual(
            [message["content"] for message in messages if message["role"] == "tool"],
            ["1", "2", "3"],
        )
        self.assertEqual(messages[-1], {"role": "assistant", "content": "done"})

    def test_target_zero(self) -> None:
        with redirect_stdout(io.StringIO()):
            result, messages = loop.run(target=0)

        self.assertEqual(result, 0)
        self.assertEqual(len(messages), 3)

    def test_tool_error_is_recorded_and_loop_recovers(self) -> None:
        original = loop.mock_model

        def flaky_model(messages: list[loop.Message]) -> str:
            if not any(message["role"] == "assistant" for message in messages):
                return "divide"
            return original(messages)

        with patch.object(loop, "mock_model", side_effect=flaky_model):
            with redirect_stdout(io.StringIO()):
                result, messages = loop.run(target=3)

        self.assertEqual(result, 3)
        errors = [
            message["content"]
            for message in messages
            if message["role"] == "tool" and message["content"].startswith("错误：")
        ]
        self.assertEqual(len(errors), 1)
        self.assertIn("未知工具：divide", errors[0])

    def test_step_limit(self) -> None:
        with redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
            loop.run(target=3, max_steps=3)


if __name__ == "__main__":
    unittest.main()
