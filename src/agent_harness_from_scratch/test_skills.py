import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from .demo import TASK, action, demo_model, skills_model
from .loop import run
from .skills import load_catalog, read_skill, render_catalog

SKILL_DEMO = Path(__file__).with_name("skill_demo")


class SkillsTest(unittest.TestCase):
    def test_read_skill_and_catalog(self):
        catalog = load_catalog(SKILL_DEMO)
        text = read_skill(SKILL_DEMO, catalog, "verify")
        self.assertIn("交换", text)
        self.assertIn("verify", render_catalog(catalog))
        with self.assertRaisesRegex(ValueError, "未知技能"):
            read_skill(SKILL_DEMO, catalog, "missing")
        with self.assertRaisesRegex(ValueError, "未知技能"):
            read_skill(SKILL_DEMO, catalog, "verify.md")

    def test_read_skill_rejects_paths_links_and_large_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            root.mkdir()
            outside = Path(tmp) / "outside.md"
            outside.write_text("secret", encoding="utf-8")
            (root / "ok.md").write_text("ok", encoding="utf-8")
            (root / "big.md").write_text("x" * 20, encoding="utf-8")
            (root / "note.txt").write_text("no", encoding="utf-8")
            link = root / "link.md"
            try:
                link.symlink_to(outside)
            except OSError:
                link = None
            catalog = {
                "ok": {"description": "ok", "file": "ok.md"},
                "abs": {"description": "abs", "file": "/etc/hosts"},
                "big": {"description": "big", "file": "big.md"},
                "txt": {"description": "txt", "file": "note.txt"},
                "escape": {"description": "escape", "file": "../outside.md"},
            }
            if link is not None:
                catalog["link"] = {"description": "link", "file": "link.md"}
            self.assertEqual(read_skill(root, catalog, "ok"), "ok")
            with self.assertRaisesRegex(ValueError, "相对路径"):
                read_skill(root, catalog, "abs")
            with self.assertRaisesRegex(ValueError, "过长"):
                read_skill(root, catalog, "big", max_bytes=10)
            with self.assertRaisesRegex(ValueError, "路径无效"):
                read_skill(root, catalog, "txt")
            with self.assertRaisesRegex(ValueError, "路径无效"):
                read_skill(root, catalog, "escape")
            if link is not None:
                with self.assertRaisesRegex(ValueError, "路径无效"):
                    read_skill(root, catalog, "link")

    def test_scenario_loads_body_only_after_read(self):
        catalog = load_catalog(SKILL_DEMO)
        events = []
        answer, _ = run("请按技能目录复核 5 + 9。", skills_model,
                        skill_root=SKILL_DEMO, skill_catalog=catalog,
                        emit=events.append)
        self.assertEqual(answer, "复核相等：14")
        requests = [e for e in events if e["kind"] == "request"]
        self.assertEqual(len(requests), 3)
        self.assertNotIn("算术复核指南", str(requests[0]["context"]))
        self.assertIn("复核加法结果", str(requests[0]["context"]))
        self.assertIn("算术复核指南", str(requests[1]["context"]))
        calls = [e["data"]["function"]["name"] for e in events if e["kind"] == "call"]
        self.assertEqual(calls, ["read_skill", "add", "add"])
        self.assertFalse(any("UNRELATED_BODY" in str(e) for e in events))

    def test_child_does_not_inherit_skills_and_bad_args_rejected(self):
        catalog = load_catalog(SKILL_DEMO)
        events = []
        run(TASK, demo_model, skill_root=SKILL_DEMO, skill_catalog=catalog,
            emit=events.append)
        for event in events:
            if event["kind"] != "request":
                continue
            names = [tool["function"]["name"] for tool in event["data"]["tools"]]
            if event["agent"] == "main":
                self.assertIn("read_skill", names)
            else:
                self.assertNotIn("read_skill", names)

        bad = {"id": "s", "type": "function", "function": {
            "name": "read_skill",
            "arguments": json.dumps({"path": "verify.md"}),
        }}
        events = []
        _, history = run("x", lambda messages, tools: (
            {"role": "assistant", "tool_calls": [bad]}
            if messages[-1]["role"] == "user"
            else {"role": "assistant", "content": "done"}
        ), skill_root=SKILL_DEMO, skill_catalog=catalog, emit=events.append)
        self.assertIn("只接受 name", history[3]["content"])


if __name__ == "__main__":
    unittest.main()
