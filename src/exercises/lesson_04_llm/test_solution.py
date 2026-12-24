"""第 4 课练习参考答案测试。"""

import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from .solution import client, loop


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> bool:
        return False

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


class Lesson04SolutionTest(unittest.TestCase):
    def test_parse_action(self) -> None:
        self.assertEqual(loop.parse_action(" add_one\n"), "add_one")
        self.assertEqual(loop.parse_action("```done```"), "done")
        with self.assertRaises(ValueError):
            loop.parse_action("I think we should add one.")

    def test_normal_loop_with_mocked_model(self) -> None:
        responses = iter(["add_one", "add_one", "add_one", "done"])
        with patch.object(loop, "call_model", side_effect=lambda messages: next(responses)):
            with redirect_stdout(io.StringIO()):
                result, messages = loop.run(target=3)

        self.assertEqual(result, 3)
        self.assertTrue(all(message["role"] != "tool" for message in messages))
        self.assertEqual(
            [
                message["content"]
                for message in messages
                if message["role"] == "user" and message["content"].startswith("工具结果：")
            ],
            ["工具结果：count=1", "工具结果：count=2", "工具结果：count=3"],
        )

    def test_invalid_response_is_recorded_and_retried(self) -> None:
        responses = iter(["maybe", "add_one", "add_one", "add_one", "done"])
        with patch.object(loop, "call_model", side_effect=lambda messages: next(responses)):
            with redirect_stdout(io.StringIO()):
                result, messages = loop.run(target=3)

        self.assertEqual(result, 3)
        self.assertIn({"role": "assistant", "content": "maybe"}, messages)
        corrections = [
            message["content"]
            for message in messages
            if message["role"] == "user" and message["content"].startswith("无法识别的动作")
        ]
        self.assertEqual(len(corrections), 1)
        self.assertEqual(
            [
                message["content"]
                for message in messages
                if message["role"] == "user" and message["content"].startswith("工具结果：")
            ],
            ["工具结果：count=1", "工具结果：count=2", "工具结果：count=3"],
        )

    def test_invalid_responses_respect_max_steps(self) -> None:
        with patch.object(loop, "call_model", return_value="maybe"):
            with redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
                loop.run(target=3, max_steps=3)

    def test_missing_api_key(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "LLM_API_KEY"):
                client.call_model([{"role": "user", "content": "3"}])

    def test_client_builds_openai_compatible_request(self) -> None:
        captured = {}

        def fake_urlopen(request, timeout):
            captured["url"] = request.full_url
            captured["auth"] = request.get_header("Authorization")
            captured["body"] = json.loads(request.data.decode("utf-8"))
            return FakeResponse({"choices": [{"message": {"content": " done "}}]})

        messages = [{"role": "user", "content": "3"}]
        env = {
            "LLM_BASE_URL": "https://example.test/v1/",
            "LLM_API_KEY": "secret",
            "LLM_MODEL": "test-model",
        }
        with patch.dict(os.environ, env, clear=True), patch.object(
            client, "urlopen", side_effect=fake_urlopen
        ):
            result = client.call_model(messages)

        self.assertEqual(result, "done")
        self.assertEqual(captured["url"], "https://example.test/v1/chat/completions")
        self.assertEqual(captured["auth"], "Bearer secret")
        self.assertEqual(captured["body"]["model"], "test-model")
        self.assertEqual(captured["body"]["messages"], messages)
        self.assertEqual(captured["body"]["temperature"], 0)


if __name__ == "__main__":
    unittest.main()
