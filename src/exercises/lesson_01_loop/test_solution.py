"""第 1 课练习参考答案测试。"""

import io
import unittest
from contextlib import redirect_stdout

from .solution import loop


class Lesson01SolutionTest(unittest.TestCase):
    def test_model_can_stop_before_reaching_target(self) -> None:
        with redirect_stdout(io.StringIO()):
            self.assertEqual(loop.run(target=3), 2)

    def test_step_limit_still_works(self) -> None:
        with redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
            loop.run(target=3, max_steps=1)


if __name__ == "__main__":
    unittest.main()
