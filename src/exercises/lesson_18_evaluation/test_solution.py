import unittest

from .solution import evaluate


def events():
    return [
        {"kind": "start", "agent": "main", "run_id": 1, "parent_run_id": None,
         "context": [], "data": "task"},
        {"kind": "request", "agent": "main", "run_id": 1, "parent_run_id": None,
         "context": [{"role": "system"}, {"role": "user"}], "data": {}},
        {"kind": "call", "agent": "main", "run_id": 1, "parent_run_id": None,
         "context": [], "data": {"function": {"name": "delegate"}}},
        {"kind": "start", "agent": "child", "run_id": 2, "parent_run_id": 1,
         "context": [], "data": "sub"},
        {"kind": "request", "agent": "child", "run_id": 2, "parent_run_id": 1,
         "context": [{"role": "system"}, {"role": "user"}, {"role": "tool"}],
         "data": {}},
        {"kind": "call", "agent": "child", "run_id": 2, "parent_run_id": 1,
         "context": [], "data": {"function": {"name": "add"}}},
        {"kind": "finish", "agent": "child", "run_id": 2, "parent_run_id": 1,
         "context": [], "data": "5"},
        {"kind": "request", "agent": "main", "run_id": 1, "parent_run_id": None,
         "context": [{"role": "system"}, {"role": "user"},
                     {"role": "assistant"}, {"role": "tool"}], "data": {}},
        {"kind": "finish", "agent": "main", "run_id": 1, "parent_run_id": None,
         "context": [], "data": "14"},
    ]


class EvaluationExerciseTest(unittest.TestCase):
    def test_success_and_run_stats(self):
        result = evaluate("14", events(), "14", 1)
        self.assertTrue(result["passed"])
        self.assertEqual(result["checks"], {
            "answer": True, "delegation": True, "finished": True,
        })
        self.assertEqual(result["requests"], 3)
        self.assertEqual(result["peak_messages"], 4)
        self.assertEqual(result["main_requests"], 2)
        self.assertEqual(result["child_requests"], 1)
        self.assertEqual(result["main_calls"], 1)
        self.assertEqual(result["child_calls"], 1)
        self.assertEqual(result["runs"][1]["calls"], ["delegate"])
        self.assertEqual(result["runs"][2]["calls"], ["add"])

    def test_negative_controls(self):
        result = evaluate("14", events()[:-1], "14", 1)
        self.assertFalse(result["passed"])
        self.assertFalse(result["checks"]["finished"])
        result = evaluate("14", events(), "14", 2)
        self.assertFalse(result["checks"]["delegation"])
        result = evaluate("13", events(), "14", 1)
        self.assertFalse(result["checks"]["answer"])
        with self.assertRaisesRegex(ValueError, "委派次数无效"):
            evaluate("14", events(), "14", -1)


if __name__ == "__main__":
    unittest.main()
