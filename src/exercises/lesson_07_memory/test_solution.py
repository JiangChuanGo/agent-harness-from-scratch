"""第 7 课练习参考答案测试。"""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from .solution import loop
from .solution.context import inject_memory
from .solution.memory import MemoryStore


def remember_call(call_id: str, key: str, value: str) -> dict:
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": call_id,
                "type": "function",
                "function": {
                    "name": "remember",
                    "arguments": json.dumps({"key": key, "value": value}, ensure_ascii=False),
                },
            }
        ],
    }


class Lesson07SolutionTest(unittest.TestCase):
    def test_memory_store_without_path_stays_in_memory(self) -> None:
        store = MemoryStore()

        self.assertEqual(len(store), 0)
        self.assertEqual(store.render(), "")

        store.remember("用户名字", "小明")

        self.assertEqual(store.get("用户名字"), "小明")
        self.assertEqual(len(store), 1)
        self.assertEqual(store.render(), "长期记忆：\n- 用户名字：小明")

    def test_remember_persists_and_updates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "memory.json"
            store = MemoryStore(path)

            store.remember(" 用户名字 ", " 小明 ")
            store.remember("回答偏好", "简洁")
            store.remember("用户名字", "小红")

            reloaded = MemoryStore(path)
            self.assertEqual(reloaded.entries, {"用户名字": "小红", "回答偏好": "简洁"})
            raw = path.read_text(encoding="utf-8")
            self.assertIn("小红", raw)
            self.assertIn("回答偏好", raw)
            self.assertFalse((path.parent / "memory.json.tmp").exists())

    def test_remember_rejects_empty_key_or_value(self) -> None:
        store = MemoryStore()
        for key, value in [("", "x"), ("k", "  "), ("  ", "v")]:
            with self.subTest(key=key, value=value):
                with self.assertRaises(ValueError):
                    store.remember(key, value)
        self.assertEqual(store.entries, {})

    def test_load_missing_file_and_reject_invalid_content(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.json"
            self.assertEqual(MemoryStore(missing).entries, {})

            invalid_contents = {
                "不是合法 JSON": "{not json",
                "顶层不是对象": "[]",
                "值是数字": json.dumps({"用户名字": 123}, ensure_ascii=False),
                "值是对象": json.dumps({"用户名字": {"value": "小明"}}, ensure_ascii=False),
            }
            path = Path(tmp) / "memory.json"
            for name, content in invalid_contents.items():
                with self.subTest(name=name):
                    path.write_text(content, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        MemoryStore(path)

    def test_inject_memory_does_not_mutate_context(self) -> None:
        context = [
            {"role": "system", "content": "基础提示"},
            {"role": "user", "content": "我叫什么？"},
        ]

        result = inject_memory(context, "长期记忆：\n- 用户名字：小明")

        self.assertEqual(context[0]["content"], "基础提示")
        self.assertEqual(
            result[0]["content"],
            "基础提示\n\n长期记忆：\n- 用户名字：小明",
        )
        self.assertEqual(result[1], context[1])
        self.assertEqual(inject_memory(context, ""), context)

    def test_run_writes_memory_and_injects_it_in_later_calls(self) -> None:
        contexts: list[list[dict]] = []

        def fake_model(messages, tools=None):
            contexts.append(messages)
            call_number = len(contexts)
            if call_number == 1:
                return remember_call("call_1", "用户名字", "小明")
            if call_number == 2:
                tool_message = messages[-1]
                self.assertEqual(tool_message["role"], "tool")
                self.assertEqual(tool_message["tool_call_id"], "call_1")
                self.assertEqual(tool_message["content"], "已记住：用户名字=小明")
                return {"role": "assistant", "content": "好的，我记住了。"}
            return {"role": "assistant", "content": "你叫小明。"}

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "memory.json"
            with patch.object(loop, "call_model", side_effect=fake_model):
                with redirect_stdout(io.StringIO()):
                    answer1, messages1 = loop.run(
                        "请记住：我叫小明。",
                        memory_path=path,
                    )
                    answer2, messages2 = loop.run(
                        "我的名字是什么？",
                        memory_path=path,
                    )

            self.assertEqual(answer1, "好的，我记住了。")
            self.assertEqual(answer2, "你叫小明。")
            self.assertEqual(len(messages1), 5)
            self.assertEqual(len(messages2), 3)

            self.assertNotIn("长期记忆：\n-", contexts[0][0]["content"])
            self.assertIn("长期记忆：\n- 用户名字：小明", contexts[1][0]["content"])
            self.assertIn("长期记忆：\n- 用户名字：小明", contexts[2][0]["content"])
            self.assertNotIn("长期记忆：\n-", messages2[0]["content"])
            self.assertEqual(MemoryStore(path).entries, {"用户名字": "小明"})

    def test_tool_errors_are_returned_to_model(self) -> None:
        contexts: list[list[dict]] = []

        def fake_model(messages, tools=None):
            contexts.append(messages)
            if len(contexts) == 1:
                return {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call_bad",
                            "type": "function",
                            "function": {"name": "unknown_tool", "arguments": "{}"},
                        }
                    ],
                }
            self.assertEqual(contexts[-1][-1]["role"], "tool")
            self.assertTrue(contexts[-1][-1]["content"].startswith("错误："))
            return {"role": "assistant", "content": "工具调用失败，但对话继续。"}

        with patch.object(loop, "call_model", side_effect=fake_model):
            with redirect_stdout(io.StringIO()):
                answer, messages = loop.run("测试错误处理")

        self.assertEqual(answer, "工具调用失败，但对话继续。")
        self.assertEqual(messages[3]["role"], "tool")
        self.assertEqual(messages[3]["tool_call_id"], "call_bad")
        self.assertTrue(messages[3]["content"].startswith("错误："))


if __name__ == "__main__":
    unittest.main()
