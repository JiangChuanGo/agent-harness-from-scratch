import unittest

from ...agent_harness_from_scratch.demo import TASK, demo_model
from ...agent_harness_from_scratch.loop import run
from .solution import trimmed


class TraceTest(unittest.TestCase):
    def test_windows(self):
        for budget, expected in [(7, [0, 0, 0, 3, 5]), (20, [0] * 5)]:
            events = []
            run(TASK, demo_model, budget=budget, emit=events.append)
            self.assertEqual(trimmed(events), expected)
