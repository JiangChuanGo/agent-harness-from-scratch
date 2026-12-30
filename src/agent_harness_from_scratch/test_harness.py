import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ..days.day_01_loop import tools as day_one
from ..days.day_02_context import tools as day_two
from .demo import TASK, action, demo_model
from .loop import run
from .replay import export


def scripted(*calls):
    replies = iter([{"role": "assistant", "tool_calls": list(calls)},
                    {"role": "assistant", "content": "ok"}])
    return lambda messages, tools: next(replies)


class HarnessTest(unittest.TestCase):
    def test_counter_tools(self):
        for module in (day_one, day_two):
            self.assertEqual(module.add_one(0), 1)
            self.assertEqual(module.add_two(0), 2)
            self.assertEqual(set(module.TOOLS), {"add_one", "add_two"})
            names = [schema["function"]["name"] for schema in module.TOOL_SCHEMAS]
            self.assertEqual(names, ["add_one", "add_two"])

    def test_context_and_isolation(self):
        events = []
        sent = []

        def capture(messages, tools):
            sent.append(messages)
            return demo_model(messages, tools)

        result, history = run(TASK, capture, emit=events.append)
        self.assertEqual(result, "14")
        self.assertEqual(history[1]["content"], TASK)
        requests = [e for e in events if e["kind"] == "request"]
        self.assertEqual(sent, [e["context"] for e in requests])
        self.assertEqual([len(m) for m in sent], [2, 5, 2, 4, 7, 7, 7])
        self.assertIn("answer_style", sent[1][1]["content"])
        self.assertNotIn("answer_style", str(sent[2]))
        self.assertNotIn("'id': 'sub'", str(history))
        self.assertEqual(len(requests[0]["history"]), 2)
        self.assertIn("[x]", sent[-1][1]["content"])
        self.assertEqual(events[-1]["kind"], "finish")

    def test_budget_and_steps(self):
        for options in ({"budget": 4}, {"budget": 5}, {"max_steps": 1}):
            events = []
            with self.assertRaises(RuntimeError):
                run(TASK, demo_model, emit=events.append, **options)
            self.assertEqual(events[-1]["kind"], "error")

    def test_invalid_arguments_and_recovery(self):
        bad = action("x", "add")
        bad["function"]["arguments"] = "{"
        model = scripted(bad, action("y", "add", a=1, b=2))
        _, history = run("test", model)
        self.assertTrue(history[3]["content"].startswith("错误"))
        self.assertEqual(history[4]["content"], "3")

    def test_files_and_batch_validation(self):
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "note"
            write = action("w", "write_file", path="note", content="hi")
            _, history = run("test", scripted(write), workspace=tmp)
            self.assertIn("权限不足", history[3]["content"])
            self.assertFalse(file.exists())
            opts = dict(workspace=tmp, approver=lambda name, args: True)
            with self.assertRaises(ValueError):
                run("test", scripted(write, write), **opts)
            self.assertFalse(file.exists())
            run("test", scripted(write), **opts)
            self.assertEqual(file.read_text(), "hi")

    def test_memory_across_runs(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.json"
            run(TASK, demo_model, memory_path=path)
            events = []
            run("偏好？", lambda messages, tools: {"role": "assistant", "content": "简洁"},
                memory_path=path, emit=events.append)
            self.assertIn("answer_style", events[1]["context"][1]["content"])

    def test_html_roundtrip(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.html"
            events = [{"data": "</script><script>alert(1)</script>"}]
            export(events, path)
            html = path.read_text(encoding="utf-8")
            self.assertNotIn(events[0]["data"], html)
            data = html.split('id="data">')[1].split('</script>')[0]
            self.assertEqual(json.loads(data)["events"], events)


class TurnBudgetTest(unittest.TestCase):
    def test_current_task_survives_tool_round(self):
        prior = [{"role": "system", "content": "s"}, {"role": "user", "content": "old"},
                 {"role": "assistant", "content": "finished"}]
        for compact in (False, True):
            events = []
            _, history = run("new", scripted(action("x", "add", a=1, b=2)),
                             history=prior, budget=4, compact=compact, emit=events.append)
            request = [e for e in events if e["kind"] == "request"][-1]
            self.assertEqual(request["context"], [history[0], *history[3:6]])
            self.assertEqual(history[:3], prior)

    def test_delegation_enforces_child_cost(self):
        events = []
        def measure(payload):
            return 100 if len(payload["tools"]) == 1 else 1
        _, history = run("delegate", scripted(action("d", "delegate", task="calculate")),
                         compact=True, compact_limit=10, compact_reserve=2,
                         measure=measure, emit=events.append)
        self.assertIn("固定输入超限", history[3]["content"])
        self.assertFalse(any(e["agent"] == "child" and e["kind"] == "request" for e in events))
