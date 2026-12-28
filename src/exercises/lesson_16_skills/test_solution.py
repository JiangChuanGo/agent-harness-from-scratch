import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from .solution import read_skill


class SkillsExerciseTest(unittest.TestCase):
    def test_read_skill_rejects_bad_names_paths_links_and_size(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "skills"
            root.mkdir()
            outside = Path(tmp) / "outside.md"
            outside.write_text("secret", encoding="utf-8")
            (root / "verify.md").write_text("交换加数后再算一次。", encoding="utf-8")
            (root / "big.md").write_text("x" * 32, encoding="utf-8")
            link = root / "link.md"
            try:
                link.symlink_to(outside)
                has_link = True
            except OSError:
                has_link = False
            catalog = {
                "verify": {"description": "复核算术结果", "file": "verify.md"},
                "big": {"description": "过长", "file": "big.md"},
                "escape": {"description": "越界", "file": "../outside.md"},
                "absolute": {"description": "绝对路径", "file": str(outside)},
            }
            if has_link:
                catalog["link"] = {"description": "软链接", "file": "link.md"}

            self.assertIn("交换", read_skill(root, catalog, "verify"))
            with self.assertRaisesRegex(ValueError, "未知技能"):
                read_skill(root, catalog, "missing")
            with self.assertRaisesRegex(ValueError, "未知技能"):
                read_skill(root, catalog, "verify.md")
            with self.assertRaisesRegex(ValueError, "相对路径"):
                read_skill(root, catalog, "absolute")
            with self.assertRaisesRegex(ValueError, "路径无效"):
                read_skill(root, catalog, "escape")
            with self.assertRaisesRegex(ValueError, "过长"):
                read_skill(root, catalog, "big", max_bytes=8)
            if has_link:
                with self.assertRaisesRegex(ValueError, "路径无效"):
                    read_skill(root, catalog, "link")


if __name__ == "__main__":
    unittest.main()
