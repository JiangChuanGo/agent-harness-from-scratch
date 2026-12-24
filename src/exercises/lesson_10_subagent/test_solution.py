"""第 10 课练习参考答案测试。"""

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from .solution import loop, subagent
from .solution.subagent import run_subagent
from .solution.tools import CHILD_TOOL_SCHEMAS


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


class Lesson10SolutionTest(unittest.TestCase):
    def test_subagent_uses_isolated_context_and_calls_add(self) -> None:
        contexts: list[list[dict]] = []

        def fake_child(messages, tools=None):
            contexts.append(messages)
            if len(contexts) == 1:
                return tool_call("child_call_1", "add", {"a": 2, "b": 3})
            self.assertEqual(messages[-1]["role"], "tool")
            self.assertEqual(messages[-1]["tool_call_id"], "child_call_1")
            self.assertEqual(messages[-1]["content"], "5")
            return {"role": "assistant", "content": "5"}

        with patch.object(subagent, "call_model", side_effect=fake_child):
            with redirect_stdout(io.StringIO()):
                result = run_subagent("计算 2+3")

        self.assertEqual(result, "5")
        self.assertEqual([len(context) for context in contexts], [2, 4])
        self.assertEqual([message["role"] for message in contexts[0]], ["system", "user"])
        self.assertEqual(contexts[0][1]["content"], "计算 2+3")
        self.assertEqual(contexts[0][0]["content"], subagent.SUBAGENT_SYSTEM_PROMPT)
        self.assertEqual(CHILD_TOOL_SCHEMAS[0]["function"]["name"], "add")

    def test_subagent_returns_tool_errors_to_model(self) -> None:
        contexts: list[list[dict]] = []

        def fake_child(messages, tools=None):
            contexts.append(messages)
            if len(contexts) == 1:
                return tool_call("child_call_1", "delegate", {"task": "不支持的委派"})
            self.assertTrue(messages[-1]["content"].startswith("错误："))
            self.assertIn("不支持工具", messages[-1]["content"])
            return {"role": "assistant", "content": "工具不可用，但我完成了。"}

        with patch.object(subagent, "call_model", side_effect=fake_child):
            with redirect_stdout(io.StringIO()):
                result = run_subagent("测试错误")

        self.assertEqual(result, "工具不可用，但我完成了。")

    def test_subagent_max_steps_raises(self) -> None:
        def fake_child(messages, tools=None):
            return tool_call("child_call", "add", {"a": 1, "b": 1})

        with patch.object(subagent, "call_model", side_effect=fake_child):
            with redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(RuntimeError, "2 轮"):
                    run_subagent("死循环", max_steps=2)

    def test_parent_delegates_and_aggregates_results(self) -> None:
        parent_contexts: list[list[dict]] = []
        child_contexts: list[list[dict]] = []

        def fake_parent(messages, tools=None):
            parent_contexts.append(messages)
            call_number = len(parent_contexts)
            if call_number == 1:
                return tool_call("parent_1", "delegate", {"task": "计算 2+3"})
            if call_number == 2:
                self.assertEqual(messages[-1]["content"], "子 Agent 结果：5")
                return tool_call("parent_2", "delegate", {"task": "计算 4+5"})
            if call_number == 3:
                self.assertEqual(messages[-1]["content"], "子 Agent 结果：9")
                return tool_call("parent_3", "add", {"a": 5, "b": 9})
            self.assertEqual(messages[-1]["content"], "14")
            return {"role": "assistant", "content": "14"}

        def fake_child(messages, tools=None):
            child_contexts.append(messages)
            task = messages[1]["content"]
            if messages[-1]["role"] == "tool":
                return {"role": "assistant", "content": messages[-1]["content"]}
            if task == "计算 2+3":
                return tool_call("child_1", "add", {"a": 2, "b": 3})
            return tool_call("child_2", "add", {"a": 4, "b": 5})

        with patch.object(loop, "call_model", side_effect=fake_parent):
            with patch.object(subagent, "call_model", side_effect=fake_child):
                with redirect_stdout(io.StringIO()):
                    result, messages = loop.run(
                        "请分别计算 2+3 和 4+5，然后把两个结果相加。"
                    )

        self.assertEqual(result, "14")
        self.assertEqual(len(parent_contexts), 4)
        self.assertEqual(len(child_contexts), 4)
        # 子 Agent 每次都从独立的两条消息开始，看不到父 Agent 历史
        self.assertEqual([len(context) for context in child_contexts], [2, 4, 2, 4])
        self.assertEqual(child_contexts[0][1]["content"], "计算 2+3")
        self.assertEqual(child_contexts[2][1]["content"], "计算 4+5")
        # 父 Agent 只看到委派结果，不包含子 Agent 内部 add 消息
        parent_tools = [message for message in messages if message["role"] == "tool"]
        self.assertEqual(
            [message["content"] for message in parent_tools],
            ["子 Agent 结果：5", "子 Agent 结果：9", "14"],
        )
        all_tool_ids = {
            call["id"]
            for message in messages
            if message["role"] == "assistant"
            for call in message.get("tool_calls", [])
        }
        self.assertEqual(all_tool_ids, {"parent_1", "parent_2", "parent_3"})

    def test_parent_returns_child_failure_as_tool_error(self) -> None:
        def fake_parent(messages, tools=None):
            if len(parent_contexts) == 0:
                parent_contexts.append(messages)
                return tool_call("parent_1", "delegate", {"task": "失败任务"})
            self.assertTrue(messages[-1]["content"].startswith("错误："))
            return {"role": "assistant", "content": "子任务失败。"}

        def failing_child(messages, tools=None):
            return tool_call("child", "add", {"a": 1, "b": 1})

        parent_contexts: list[list[dict]] = []
        with patch.object(loop, "call_model", side_effect=fake_parent):
            with patch.object(subagent, "call_model", side_effect=failing_child):
                with redirect_stdout(io.StringIO()):
                    result, messages = loop.run("委派失败任务")

        self.assertEqual(result, "子任务失败。")
        self.assertTrue(messages[3]["content"].startswith("错误："))
        self.assertIn("子 Agent 已用完", messages[3]["content"])


if __name__ == "__main__":
    unittest.main()
