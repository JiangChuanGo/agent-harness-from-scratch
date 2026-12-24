"""第 5 课练习参考答案测试。"""

import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from .solution import client, loop
from .solution.tools import TOOL_SCHEMAS


def tool_call_message(*calls: tuple[str, str, str]) -> dict:
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": call_id,
                "type": "function",
                "function": {"name": name, "arguments": arguments},
            }
            for call_id, name, arguments in calls
        ],
    }


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self.payload = payload

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *args: object) -> bool:
        return False

    def read(self) -> bytes:
        return json.dumps(self.payload).encode("utf-8")


class Lesson05SolutionTest(unittest.TestCase):
    def test_parse_arguments(self) -> None:
        self.assertEqual(loop.parse_arguments(""), {})
        self.assertEqual(loop.parse_arguments('{"amount": 2}'), {"amount": 2})
        with self.assertRaisesRegex(ValueError, "合法 JSON"):
            loop.parse_arguments("{not-json")
        with self.assertRaisesRegex(ValueError, "JSON 对象"):
            loop.parse_arguments("[1, 2]")

    def test_native_tool_loop(self) -> None:
        responses = iter(
            [
                tool_call_message(("call_1", "add_one", '{"amount": 1}')),
                tool_call_message(("call_2", "add_one", '{"amount": 1}')),
                tool_call_message(("call_3", "add_one", '{"amount": 1}')),
                {"role": "assistant", "content": "完成，计数是 3。"},
            ]
        )
        with patch.object(loop, "call_model", side_effect=lambda messages, tools=None: next(responses)):
            with redirect_stdout(io.StringIO()):
                result, messages = loop.run(target=3)

        self.assertEqual(result, 3)
        tool_messages = [message for message in messages if message["role"] == "tool"]
        self.assertEqual(
            [(message["tool_call_id"], message["content"]) for message in tool_messages],
            [("call_1", "1"), ("call_2", "2"), ("call_3", "3")],
        )
        self.assertEqual(messages[-1]["role"], "assistant")
        self.assertNotIn("tool_calls", messages[-1])

    def test_multiple_tool_calls_in_one_turn(self) -> None:
        responses = iter(
            [
                tool_call_message(
                    ("call_1", "add_one", '{"amount": 1}'),
                    ("call_2", "add_one", '{"amount": 2}'),
                ),
                {"role": "assistant", "content": "完成，计数是 3。"},
            ]
        )
        with patch.object(loop, "call_model", side_effect=lambda messages, tools=None: next(responses)):
            with redirect_stdout(io.StringIO()):
                result, messages = loop.run(target=3)

        self.assertEqual(result, 3)
        tool_messages = [message for message in messages if message["role"] == "tool"]
        self.assertEqual(
            [(message["tool_call_id"], message["content"]) for message in tool_messages],
            [("call_1", "1"), ("call_2", "3")],
        )

    def test_unknown_tool_error_is_returned_with_tool_call_id(self) -> None:
        responses = iter(
            [
                tool_call_message(("call_bad", "divide", "{}")),
                tool_call_message(("call_1", "add_one", '{"amount": 1}')),
                tool_call_message(("call_2", "add_one", '{"amount": 1}')),
                tool_call_message(("call_3", "add_one", '{"amount": 1}')),
                {"role": "assistant", "content": "完成，计数是 3。"},
            ]
        )
        with patch.object(loop, "call_model", side_effect=lambda messages, tools=None: next(responses)):
            with redirect_stdout(io.StringIO()):
                result, messages = loop.run(target=3)

        self.assertEqual(result, 3)
        tool_messages = [message for message in messages if message["role"] == "tool"]
        self.assertEqual(tool_messages[0]["tool_call_id"], "call_bad")
        self.assertIn("错误：未知工具：divide", tool_messages[0]["content"])
        self.assertEqual(
            [(message["tool_call_id"], message["content"]) for message in tool_messages[1:]],
            [("call_1", "1"), ("call_2", "2"), ("call_3", "3")],
        )

    def test_invalid_json_arguments_error_is_returned(self) -> None:
        responses = iter(
            [
                tool_call_message(("call_bad", "add_one", "{not-json")),
                tool_call_message(("call_1", "add_one", '{"amount": 1}')),
                tool_call_message(("call_2", "add_one", '{"amount": 1}')),
                tool_call_message(("call_3", "add_one", '{"amount": 1}')),
                {"role": "assistant", "content": "完成，计数是 3。"},
            ]
        )
        with patch.object(loop, "call_model", side_effect=lambda messages, tools=None: next(responses)):
            with redirect_stdout(io.StringIO()):
                result, messages = loop.run(target=3)

        self.assertEqual(result, 3)
        tool_messages = [message for message in messages if message["role"] == "tool"]
        self.assertEqual(tool_messages[0]["tool_call_id"], "call_bad")
        self.assertIn("错误：工具参数不是合法 JSON", tool_messages[0]["content"])

    def test_step_limit(self) -> None:
        response = tool_call_message(("call_1", "add_one", '{"amount": 1}'))
        with patch.object(loop, "call_model", return_value=response):
            with redirect_stdout(io.StringIO()), self.assertRaises(RuntimeError):
                loop.run(target=3, max_steps=2)

    def test_missing_api_key(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "LLM_API_KEY"):
                client.call_model([{"role": "user", "content": "3"}], tools=TOOL_SCHEMAS)

    def test_client_sends_tools_and_returns_assistant_message(self) -> None:
        captured = {}
        assistant_message = tool_call_message(("call_1", "add_one", '{"amount": 1}'))

        def fake_urlopen(request, timeout):
            captured["url"] = request.full_url
            captured["body"] = json.loads(request.data.decode("utf-8"))
            return FakeResponse({"choices": [{"message": assistant_message}]})

        env = {
            "LLM_BASE_URL": "https://example.test/v1/",
            "LLM_API_KEY": "secret",
            "LLM_MODEL": "test-model",
        }
        messages = [{"role": "user", "content": "目标：3"}]
        with patch.dict(os.environ, env, clear=True), patch.object(
            client, "urlopen", side_effect=fake_urlopen
        ):
            result = client.call_model(messages, tools=TOOL_SCHEMAS)

        self.assertEqual(captured["url"], "https://example.test/v1/chat/completions")
        self.assertEqual(captured["body"]["tools"], TOOL_SCHEMAS)
        self.assertEqual(captured["body"]["messages"], messages)
        self.assertEqual(result["role"], "assistant")
        self.assertEqual(result["tool_calls"][0]["id"], "call_1")


if __name__ == "__main__":
    unittest.main()
