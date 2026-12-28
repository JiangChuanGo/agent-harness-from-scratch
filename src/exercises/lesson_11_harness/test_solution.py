import unittest

from ...lessons.lesson_11_harness.loop import run
from .solution import model


class ModelTest(unittest.TestCase):
    def test_decisions(self):
        answer, history = run("2 + 3", model, max_steps=2)
        self.assertEqual(answer, "5")
        self.assertEqual([m["role"] for m in history],
                         ["system", "user", "assistant", "tool", "assistant"])
        self.assertEqual(model([{"role": "tool", "content": "17"}], [])["content"], "17")
