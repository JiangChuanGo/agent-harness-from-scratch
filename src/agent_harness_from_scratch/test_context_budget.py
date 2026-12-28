import json
import unittest
from copy import deepcopy

from .context_budget import fit, measure_bytes
from .demo import TASK, compact_model, demo_model
from .loop import run


class FitTest(unittest.TestCase):
    def setUp(self):
        self.head = [
            {"role": "system", "content": "s"},
            {"role": "user", "content": "u"},
        ]
        self.groups = [
            [{"role": "assistant", "tool_calls": [{"id": "a", "type": "function",
              "function": {"name": "add", "arguments": "{}"}}]},
             {"role": "tool", "tool_call_id": "a", "content": "2"}],
            [{"role": "assistant", "tool_calls": [{"id": "b", "type": "function",
              "function": {"name": "add", "arguments": "{}"}}]},
             {"role": "tool", "tool_call_id": "b", "content": "3"}],
        ]
        self.tools = [{"type": "function", "function": {"name": "add"}}]
        self.measure = lambda payload: len(json.dumps(payload, ensure_ascii=False))

    def cost(self, messages, tools=None):
        return self.measure({"messages": messages, "tools": self.tools if tools is None else tools})

    def test_exact_fit_and_plus_one_unit(self):
        full = self.head + self.groups[0] + self.groups[1]
        exact = self.cost(full)
        window, cost = fit(self.head, self.groups, self.tools, self.measure, exact, 0)
        self.assertEqual(window, full)
        self.assertEqual(cost, exact)
        window, cost = fit(self.head, self.groups, self.tools, self.measure, exact - 1, 0)
        self.assertEqual(window, self.head + self.groups[1])
        self.assertEqual(cost, self.cost(self.head + self.groups[1]))

    def test_tools_and_head_limits(self):
        heavy_tools = [{"type": "function", "function": {"name": "x" * 100}}]
        with self.assertRaisesRegex(ValueError, "固定输入超限"):
            fit(self.head, [], heavy_tools, self.measure, 10, 0)
        with self.assertRaisesRegex(ValueError, "固定输入超限"):
            fit(self.head, [], [], self.measure, self.cost(self.head, []) - 1, 0)

    def test_latest_group_too_large_and_no_orphan_results(self):
        head_cost = self.cost(self.head)
        latest_cost = self.cost(self.head + self.groups[-1])
        with self.assertRaisesRegex(ValueError, "最新调用组超限"):
            fit(self.head, self.groups, self.tools, self.measure, latest_cost - 1, 0)
        window, _ = fit(self.head, self.groups, self.tools, self.measure, latest_cost, 0)
        self.assertEqual(window, self.head + self.groups[-1])
        self.assertEqual(window[-1]["role"], "tool")
        self.assertEqual(window[-2]["role"], "assistant")

    def test_invalid_reserve_and_original_unchanged(self):
        before = deepcopy((self.head, self.groups))
        with self.assertRaisesRegex(ValueError, "预留量无效"):
            fit(self.head, self.groups, self.tools, self.measure, 100, 100)
        fit(self.head, self.groups, self.tools, self.measure, 100000, 10)
        self.assertEqual((self.head, self.groups), before)

    def test_measure_bytes_counts_utf8(self):
        payload = {"messages": [{"role": "user", "content": "中文"}]}
        self.assertEqual(measure_bytes(payload),
                         len(json.dumps(payload, ensure_ascii=False).encode("utf-8")))


class CompactRunTest(unittest.TestCase):
    def test_compact_recovers_sum_fact(self):
        with self.assertRaises(RuntimeError):
            run(TASK, demo_model, budget=5)
        events = []
        answer, history = run(TASK, compact_model, budget=5, compact=True,
                              emit=events.append)
        self.assertEqual(answer, "14")
        requests = [e for e in events
                    if e["kind"] == "request" and e["agent"] == "main"]
        last = requests[-1]["data"]
        self.assertEqual(last["unit"], "bytes")
        self.assertEqual(last["limit"], 8192)
        self.assertEqual(last["reserve"], 1024)
        self.assertEqual(last["facts"][-1]["call_id"], "sum")
        self.assertEqual(last["facts"][-1]["value"], 14)
        self.assertEqual(history[-1]["content"], "14")

    def test_compact_model_reads_fact_and_validates_type(self):
        messages = [
            {"role": "user", "content": '{"call_id": "sum", "value": 15}'},
            {"role": "tool", "tool_call_id": "done", "content": "done"},
        ]
        self.assertEqual(compact_model(messages, [])["content"], "15")
        messages[0]["content"] = '{"call_id": "sum", "value": "15"}'
        with self.assertRaisesRegex(RuntimeError, "必须是整数"):
            compact_model(messages, [])


if __name__ == "__main__":
    unittest.main()
