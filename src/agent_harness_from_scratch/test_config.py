import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .config import apply_config, load_config


class ConfigTest(unittest.TestCase):
    def write_config(self, folder, payload):
        path = Path(folder) / "config.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_load_deepseek_config(self):
        with TemporaryDirectory() as tmp:
            path = self.write_config(tmp, {"llm": {
                "base_url": "https://api.deepseek.com/v1",
                "api_key": "sk-test",
                "model": "deepseek-chat",
            }})
            self.assertEqual(load_config(path), {
                "base_url": "https://api.deepseek.com/v1",
                "api_key": "sk-test",
                "model": "deepseek-chat",
            })

    def test_missing_file_returns_empty_config(self):
        with TemporaryDirectory() as tmp:
            self.assertEqual(load_config(Path(tmp) / "missing.json"), {})
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(apply_config(Path(tmp) / "missing.json"), {})
                self.assertNotIn("LLM_API_KEY", os.environ)

    def test_apply_config_sets_unset_environment(self):
        with TemporaryDirectory() as tmp:
            path = self.write_config(tmp, {"llm": {
                "base_url": "https://api.deepseek.com/v1",
                "api_key": "sk-test",
                "model": "deepseek-chat",
            }})
            with patch.dict(os.environ, {}, clear=True):
                apply_config(path)
                self.assertEqual(os.environ["LLM_BASE_URL"],
                                 "https://api.deepseek.com/v1")
                self.assertEqual(os.environ["LLM_API_KEY"], "sk-test")
                self.assertEqual(os.environ["LLM_MODEL"], "deepseek-chat")

    def test_environment_takes_precedence(self):
        with TemporaryDirectory() as tmp:
            path = self.write_config(tmp, {"llm": {
                "api_key": "sk-config",
                "model": "deepseek-chat",
            }})
            env = {"LLM_API_KEY": "sk-env"}
            with patch.dict(os.environ, env, clear=True):
                apply_config(path)
                self.assertEqual(os.environ["LLM_API_KEY"], "sk-env")
                self.assertEqual(os.environ["LLM_MODEL"], "deepseek-chat")

    def test_invalid_config_raises_clear_error(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            path.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "无法读取配置文件"):
                load_config(path)

            path = self.write_config(tmp, {"llm": "deepseek"})
            with self.assertRaisesRegex(ValueError, "llm 必须是对象"):
                load_config(path)

            path = self.write_config(tmp, {"llm": {"api_key": 123}})
            with self.assertRaisesRegex(ValueError, "必须是字符串"):
                load_config(path)

    def test_example_config_uses_deepseek(self):
        root = Path(__file__).resolve().parents[2]
        config = load_config(root / "config.example.json")
        self.assertEqual(config["base_url"], "https://api.deepseek.com")
        self.assertEqual(config["model"], "deepseek-flash")
        self.assertEqual(config["api_key"], "")


if __name__ == "__main__":
    unittest.main()
