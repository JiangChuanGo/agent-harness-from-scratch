"""第 8 课练习参考答案测试。"""

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from .solution import loop
from .solution.permissions import PermissionDenied, PermissionManager


def tool_call(call_id: str, name: str, arguments: dict) -> dict:
    import json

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


class Lesson08SolutionTest(unittest.TestCase):
    def test_resolve_path_blocks_absolute_and_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manager = PermissionManager(tmp)
            nested = manager.resolve_path("sub/note.txt")
            self.assertEqual(nested, (Path(tmp).resolve() / "sub" / "note.txt"))

            for raw_path in ["", "   ", "/etc/passwd", "../escape.txt", "sub/../../escape.txt"]:
                with self.subTest(raw_path=raw_path):
                    with self.assertRaises(PermissionDenied):
                        manager.resolve_path(raw_path)

    def test_read_tools_are_auto_allowed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / "a.txt").write_text("hello", encoding="utf-8")
            manager = PermissionManager(workspace)

            resolved = manager.authorize("read_file", {"path": "a.txt"})
            self.assertEqual(resolved, workspace.resolve() / "a.txt")
            self.assertIsNone(manager.authorize("list_files", {}))

            self.assertEqual([event["decision"] for event in manager.events], ["allow", "allow"])

    def test_write_requires_approval(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            calls = []

            def approve_all(name: str, arguments: dict) -> bool:
                calls.append((name, arguments))
                return True

            manager = PermissionManager(tmp, approver=approve_all)
            resolved = manager.authorize("write_file", {"path": "a.txt", "content": "hi"})
            self.assertEqual(resolved, Path(tmp).resolve() / "a.txt")
            self.assertEqual(calls, [("write_file", {"path": "a.txt", "content": "hi"})])

            denied = PermissionManager(tmp, approver=lambda name, arguments: False)
            with self.assertRaises(PermissionDenied):
                denied.authorize("delete_file", {"path": "a.txt"})
            self.assertEqual(denied.events[-1]["decision"], "deny")

            default_denied = PermissionManager(tmp)
            with self.assertRaises(PermissionDenied):
                default_denied.authorize("write_file", {"path": "a.txt", "content": "hi"})

    def test_unknown_tool_is_denied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            manager = PermissionManager(tmp)
            with self.assertRaisesRegex(PermissionDenied, "权限不足"):
                manager.authorize("rm_rf", {})
            self.assertEqual(manager.events[-1]["decision"], "deny")

    def test_run_executes_allowed_tools_and_returns_denied_errors(self) -> None:
        approval_requests: list[str] = []

        def approver(tool_name: str, arguments: dict) -> bool:
            approval_requests.append(tool_name)
            return tool_name != "delete_file"

        def fake_model(messages, tools=None):
            call_number = len(calls) + 1
            calls.append(messages)
            if call_number == 1:
                return tool_call("call_1", "write_file", {"path": "notes.txt", "content": "hello"})
            if call_number == 2:
                return tool_call("call_2", "read_file", {"path": "notes.txt"})
            if call_number == 3:
                return tool_call("call_3", "delete_file", {"path": "notes.txt"})
            self.assertEqual(messages[-1]["role"], "tool")
            self.assertTrue(messages[-1]["content"].startswith("错误：权限不足"))
            return {"role": "assistant", "content": "删除被拒绝，notes.txt 仍然保留。"}

        calls: list[list[dict]] = []
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            with patch.object(loop, "call_model", side_effect=fake_model):
                with redirect_stdout(io.StringIO()):
                    answer, messages = loop.run(
                        "创建并读取 notes.txt，然后删除它。",
                        workspace,
                        approver=approver,
                    )

            self.assertEqual(answer, "删除被拒绝，notes.txt 仍然保留。")
            self.assertEqual((workspace / "notes.txt").read_text(encoding="utf-8"), "hello")
            self.assertEqual(approval_requests, ["write_file", "delete_file"])
            tool_messages = [message for message in messages if message["role"] == "tool"]
            self.assertEqual(tool_messages[0]["content"], "已写入 notes.txt（5 字符）")
            self.assertEqual(tool_messages[1]["content"], "hello")
            self.assertTrue(tool_messages[2]["content"].startswith("错误：权限不足"))

    def test_run_blocks_path_traversal(self) -> None:
        def fake_model(messages, tools=None):
            if len(calls) == 0:
                calls.append(messages)
                return tool_call("call_1", "read_file", {"path": "../outside.txt"})
            self.assertTrue(messages[-1]["content"].startswith("错误："))
            self.assertIn("越出工作区", messages[-1]["content"])
            return {"role": "assistant", "content": "路径被拒绝。"}

        calls: list[list[dict]] = []
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp) / "workspace"
            outside = Path(tmp) / "outside.txt"
            outside.write_text("secret", encoding="utf-8")
            with patch.object(loop, "call_model", side_effect=fake_model):
                with redirect_stdout(io.StringIO()):
                    answer, messages = loop.run("读取 ../outside.txt", workspace)

            self.assertEqual(answer, "路径被拒绝。")
            self.assertTrue(messages[3]["content"].startswith("错误："))
            self.assertNotIn("secret", messages[3]["content"])


if __name__ == "__main__":
    unittest.main()
