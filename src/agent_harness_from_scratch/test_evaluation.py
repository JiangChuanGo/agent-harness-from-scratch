import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from . import evaluation
from .demo import TASK, demo_model
from .evaluation import evaluate, run_case, run_cases
from .loop import run


def synthetic_events(delegations=1, finish_agent="main", expected_calls=None):
    events = [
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
         "context": [{"role": "system"}, {"role": "user"}, {"role": "assistant"},
                     {"role": "tool"}], "data": {}},
        {"kind": "finish", "agent": finish_agent, "run_id": 1,
         "parent_run_id": None, "context": [], "data": "14"},
    ]
    if delegations == 0:
        del events[2]
    elif delegations > 1:
        extra = [{"kind": "call", "agent": "main", "run_id": 1,
                  "parent_run_id": None, "context": [],
                  "data": {"function": {"name": "delegate"}}}
                 for _ in range(delegations - 1)]
        events[3:3] = extra
    if expected_calls is not None:
        events = expected_calls
    return events


class EvaluateTest(unittest.TestCase):
    def test_success_and_run_id_statistics(self):
        events = synthetic_events()
        result = evaluate("14", events, "14", 1)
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
        self.assertEqual(result["runs"][2]["parent_run_id"], 1)

    def test_negative_controls_and_validation(self):
        result = evaluate("14", synthetic_events(delegations=0), "14", 1)
        self.assertFalse(result["passed"])
        self.assertFalse(result["checks"]["delegation"])
        result = evaluate("14", synthetic_events(delegations=2), "14", 1)
        self.assertFalse(result["checks"]["delegation"])
        result = evaluate("13", synthetic_events(), "14", 1)
        self.assertFalse(result["checks"]["answer"])
        result = evaluate("14", synthetic_events(finish_agent="child"), "14", 1)
        self.assertFalse(result["checks"]["finished"])
        with self.assertRaisesRegex(ValueError, "委派次数无效"):
            evaluate("14", synthetic_events(), "14", -1)
        with self.assertRaisesRegex(ValueError, "事件列表无效"):
            evaluate("14", None, "14", 1)


class RunnerTest(unittest.TestCase):
    def test_notes_rejects_fixed_answer_even_after_reading(self):
        original = evaluation.notes_model

        def fixed_answer(messages, tools):
            reply = original(messages, tools)
            if not reply.get("tool_calls"):
                reply["content"] = "周五确认场地。"
            return reply

        case = next(case for case in evaluation.CASES if case["id"] == "notes")
        with patch.object(evaluation, "notes_model", fixed_answer):
            report = run_case(case)
        self.assertTrue(report["checks"]["file_evidence_2"])
        self.assertTrue(report["checks"]["answer_1"])
        self.assertFalse(report["checks"]["answer_2"])
        self.assertFalse(report["passed"])

    def test_required_cases_pass(self):
        report = run_cases()
        self.assertTrue(report["passed"])
        self.assertEqual(report["summary"], {"total": 10, "passed": 10, "failed": 0})
        ids = [case["id"] for case in report["cases"]]
        for name in ("notes", "default", "direct_guess", "budget_no_compact",
                     "budget_compact", "stream_interrupted", "resume",
                     "unapproved_write", "skills", "mcp"):
            self.assertIn(name, ids)
        by_id = {case["id"]: case for case in report["cases"]}
        self.assertEqual(by_id["default"]["requests"], 7)
        self.assertEqual(by_id["default"]["peak_messages"], 7)
        self.assertFalse(by_id["direct_guess"]["evaluation"]["passed"])
        self.assertIn("加法结果已被裁剪", by_id["budget_no_compact"]["expected_error"])

    def test_unexpected_failure_is_reported_with_replay(self):
        def bad_case(events):
            run(TASK, demo_model, emit=events.append)
            return {"checks": {"intentional": False},
                    "reasons": ["故意失败用于验证报告"]}

        case = {"id": "bad", "title": "故意失败", "run": bad_case}
        report = run_case(case)
        self.assertFalse(report["passed"])
        self.assertEqual(report["reasons"], ["故意失败用于验证报告"])
        with TemporaryDirectory() as tmp:
            full = run_cases([case], replay_dir=tmp)
            self.assertFalse(full["passed"])
            replay = Path(full["cases"][0]["replay"])
            self.assertTrue(replay.exists())
            self.assertIn("运行回放", replay.read_text(encoding="utf-8"))

    def test_cli_json_and_nonzero_on_failure(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                code = evaluation.main(["--json", str(path), "--case", "default",
                                        "--case", "direct_guess"])
            self.assertEqual(code, 0)
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(data["passed"])
            self.assertEqual(data["summary"]["total"], 2)

            def failing(events):
                return {"checks": {"ok": False}, "reasons": ["预期外失败"]}

            with patch.object(evaluation, "CASES", [
                {"id": "failing", "title": "失败样例", "run": failing}
            ]):
                buffer = io.StringIO()
                with redirect_stdout(buffer):
                    code = evaluation.main([])
            self.assertEqual(code, 1)
            self.assertIn("FAIL failing", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
