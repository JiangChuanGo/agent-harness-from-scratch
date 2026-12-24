"""第 9 课练习参考答案测试。"""

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from .solution import loop
from .solution.context import inject_plan
from .solution.plan import Plan


def tool_call(call_id: str, name: str, arguments: dict) -> dict:
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": call_id,
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": json.dumps(arguments, ensure_ascii=False),
                },
            }
        ],
    }


def multi_tool_call(call_id: str, *calls: tuple[str, dict]) -> dict:
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": f"{call_id}_{index}",
                "type": "function",
                "function": {
                    "name": name,
                    "arguments": json.dumps(arguments, ensure_ascii=False),
                },
            }
            for index, (name, arguments) in enumerate(calls, 1)
        ],
    }


class Lesson09SolutionTest(unittest.TestCase):
    def test_plan_set_complete_and_render(self) -> None:
        plan = Plan()
        self.assertEqual(plan.render(), "")
        self.assertFalse(plan.completed)

        plan.set_steps([" 加 1 ", "再加 1"])
        self.assertEqual(
            plan.render(),
            "当前计划：\n1. [ ] 加 1\n2. [ ] 再加 1",
        )
        self.assertFalse(plan.completed)

        plan.complete_step(1)
        self.assertEqual(
            plan.render(),
            "当前计划：\n1. [x] 加 1\n2. [ ] 再加 1",
        )
        self.assertFalse(plan.completed)

        plan.complete_step(2)
        self.assertTrue(plan.completed)

    def test_plan_validation(self) -> None:
        plan = Plan()
        for steps in [[], [""], ["ok", "  "], "not a list", [1]]:
            with self.subTest(steps=steps):
                with self.assertRaises(ValueError):
                    plan.set_steps(steps)  # type: ignore[arg-type]

        plan.set_steps(["a", "b"])
        for index in [0, 3, -1, True, "1"]:
            with self.subTest(index=index):
                with self.assertRaises(ValueError):
                    plan.complete_step(index)  # type: ignore[arg-type]

    def test_inject_plan_does_not_mutate_context(self) -> None:
        context = [
            {"role": "system", "content": "基础提示"},
            {"role": "user", "content": "目标：2"},
        ]
        plan_text = "当前计划：\n1. [ ] 加 1"

        result = inject_plan(context, plan_text)

        self.assertEqual(context[0]["content"], "基础提示")
        self.assertEqual(result[0]["content"], f"基础提示\n\n{plan_text}")
        self.assertEqual(result[1], context[1])
        self.assertEqual(inject_plan(context, ""), context)

    def test_run_creates_plan_and_injects_progress(self) -> None:
        contexts: list[list[dict]] = []

        def fake_model(messages, tools=None):
            contexts.append(messages)
            call_number = len(contexts)
            if call_number == 1:
                return tool_call(
                    "call_1",
                    "set_plan",
                    {"steps": ["把计数加到 1", "把计数加到 2"]},
                )
            if call_number == 2:
                self.assertIn("1. [ ] 把计数加到 1", messages[0]["content"])
                return multi_tool_call(
                    "call_2",
                    ("add_one", {"amount": 1}),
                    ("complete_step", {"index": 1}),
                )
            if call_number == 3:
                self.assertIn("1. [x] 把计数加到 1", messages[0]["content"])
                self.assertIn("2. [ ] 把计数加到 2", messages[0]["content"])
                return multi_tool_call(
                    "call_3",
                    ("add_one", {"amount": 1}),
                    ("complete_step", {"index": 2}),
                )
            self.assertIn("1. [x] 把计数加到 1", messages[0]["content"])
            self.assertIn("2. [x] 把计数加到 2", messages[0]["content"])
            return {"role": "assistant", "content": "完成，计数是 2。"}

        with patch.object(loop, "call_model", side_effect=fake_model):
            with redirect_stdout(io.StringIO()):
                result, messages = loop.run(target=2, max_context_messages=6)

        self.assertEqual(result, 2)
        self.assertEqual(len(contexts), 4)
        self.assertNotIn("当前计划", contexts[0][0]["content"])
        self.assertIn("当前计划：", contexts[1][0]["content"])
        self.assertEqual(messages[-1]["content"], "完成，计数是 2。")
        tool_messages = [message for message in messages if message["role"] == "tool"]
        self.assertEqual(tool_messages[0]["content"], "计划已更新：2 步")
        self.assertEqual(tool_messages[1]["content"], "1")
        self.assertEqual(tool_messages[2]["content"], "步骤 1 已完成")
        self.assertEqual(tool_messages[3]["content"], "2")
        self.assertEqual(tool_messages[4]["content"], "步骤 2 已完成")

    def test_tool_errors_are_returned_to_model(self) -> None:
        contexts: list[list[dict]] = []

        def fake_model(messages, tools=None):
            contexts.append(messages)
            if len(contexts) == 1:
                return tool_call("call_1", "complete_step", {"index": 99})
            self.assertTrue(messages[-1]["content"].startswith("错误："))
            return {"role": "assistant", "content": "步骤不存在，任务结束。"}

        with patch.object(loop, "call_model", side_effect=fake_model):
            with redirect_stdout(io.StringIO()):
                result, messages = loop.run(target=1)

        self.assertEqual(result, 0)
        self.assertEqual(messages[3]["content"], "错误：步骤编号超出范围：99")
        self.assertEqual(messages[-1]["content"], "步骤不存在，任务结束。")


if __name__ == "__main__":
    unittest.main()
