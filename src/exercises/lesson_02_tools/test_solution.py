"""第 2 课练习参考答案测试。"""

import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from .solution import loop
from .solution.tools import add_one, add_two


class Lesson02SolutionTest(unittest.TestCase):
    def test_tools(self) -> None:
        self.assertEqual(add_one(2), 3)
        self.assertEqual(add_one(2, amount=2), 4)
        self.assertEqual(add_two(2), 4)

    def test_all_targets_reach_exact_value(self) -> None:
        for target in range(5):
            with self.subTest(target=target), redirect_stdout(io.StringIO()):
                self.assertEqual(loop.run(target, max_steps=10), target)

    def test_target_three_uses_three_rounds(self) -> None:
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(loop.run(3), 3)
        self.assertEqual(output.getvalue().count("轮："), 3)

    def test_unknown_tool(self) -> None:
        action = {"tool": "subtract_one", "arguments": {}}
        with patch.object(loop, "mock_model", return_value=action):
            with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "未知工具"):
                loop.run(1)

    def test_invalid_arguments(self) -> None:
        action = {"tool": "add_two", "arguments": {"amount": 1}}
        with patch.object(loop, "mock_model", return_value=action):
            with redirect_stdout(io.StringIO()), self.assertRaisesRegex(ValueError, "参数不合法"):
                loop.run(1)

    def test_step_limit(self) -> None:
        action = {"tool": "add_one", "arguments": {"amount": 1}}
        with patch.object(loop, "mock_model", return_value=action):
            with redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
                loop.run(3, max_steps=3)


if __name__ == "__main__":
    unittest.main()
