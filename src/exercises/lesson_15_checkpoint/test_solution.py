import unittest

from .solution import next_step, validate_history


class CheckpointExerciseTest(unittest.TestCase):
    def test_next_step(self):
        state = {"version": 1, "phase": "ready", "completed_steps": 2}
        self.assertEqual(next_step(state, 5), 3)
        with self.assertRaisesRegex(ValueError, "不能自动恢复"):
            next_step({**state, "phase": "finished"}, 5)
        with self.assertRaisesRegex(ValueError, "预算耗尽"):
            next_step({**state, "completed_steps": 5}, 5)
        with self.assertRaisesRegex(ValueError, "预算耗尽"):
            next_step({**state, "completed_steps": True}, 5)

    def test_validate_history(self):
        history = [
            {"role": "system", "content": "s"},
            {"role": "user", "content": "u"},
            {"role": "assistant", "tool_calls": [
                {"id": "c1", "type": "function",
                 "function": {"name": "add", "arguments": "{}"}}
            ]},
            {"role": "tool", "tool_call_id": "c1", "content": "2"},
        ]
        validate_history(history)
        with self.assertRaisesRegex(ValueError, "不完整"):
            validate_history(history[:-1])
        with self.assertRaisesRegex(ValueError, "没有对应调用"):
            validate_history(history[:2] + [{"role": "tool", "tool_call_id": "x"}])


if __name__ == "__main__":
    unittest.main()
