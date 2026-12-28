import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from .demo import TASK, action, demo_model, mcp_model
from .loop import run
from .mcp_tools import (
    APPROVED_TOOLS, McpSession, StdioClient, connect_mcp, expose, invoke,
    validate_arguments,
)


def schema(name="add"):
    return {"type": "object", "properties": {
        "a": {"type": "integer"}, "b": {"type": "integer"},
    }, "required": ["a", "b"]}


def item(name="add", description="求和", **extra):
    return {"name": name, "description": description,
            "inputSchema": schema(name), **extra}


class ExposeTest(unittest.TestCase):
    def test_prefix_filter_and_duplicate(self):
        routes, schemas = expose([item("add"), item("delete_file")], {"add"})
        self.assertEqual(routes, {"math__add": "add"})
        self.assertEqual([s["function"]["name"] for s in schemas], ["math__add"])
        self.assertEqual(schemas[0]["function"]["parameters"], schema())
        with self.assertRaisesRegex(ValueError, "外部工具重名"):
            expose([item("add"), item("add")], {"add"})
        with self.assertRaisesRegex(ValueError, "参数模式无效"):
            expose([{"name": "add", "inputSchema": {"type": "array"}}], {"add"})
        with self.assertRaisesRegex(ValueError, "名称无效"):
            expose([{"name": "", "inputSchema": schema()}], {""})

    def test_invoke_text_error_and_unapproved(self):
        seen = []

        def rpc(method, params):
            seen.append((method, params))
            return {"content": [{"type": "text", "text": "14"}], "isError": False}

        routes = {"math__add": "add"}
        self.assertEqual(invoke(rpc, routes, "math__add", {"a": 5, "b": 9}), "14")
        self.assertEqual(seen, [("tools/call", {"name": "add", "arguments": {"a": 5, "b": 9}})])
        with self.assertRaisesRegex(ValueError, "未批准"):
            invoke(rpc, routes, "math__delete_file", {})
        with self.assertRaisesRegex(ValueError, "仅支持文本"):
            invoke(lambda m, p: {"content": [{"type": "image"}]}, routes, "math__add", {})
        with self.assertRaisesRegex(ValueError, "参数错误"):
            invoke(lambda m, p: {"content": [{"type": "text", "text": "参数错误"}],
                                 "isError": True}, routes, "math__add", {})

    def test_validate_arguments_rejects_bool_float_and_string(self):
        with self.assertRaisesRegex(ValueError, "整数"):
            validate_arguments(schema(), {"a": True, "b": 1})
        with self.assertRaisesRegex(ValueError, "整数"):
            validate_arguments(schema(), {"a": 1.5, "b": 1})
        with self.assertRaisesRegex(ValueError, "整数"):
            validate_arguments(schema(), {"a": "1", "b": 1})
        with self.assertRaisesRegex(ValueError, "缺少参数"):
            validate_arguments(schema(), {"a": 1})
        with self.assertRaisesRegex(ValueError, "未知参数"):
            validate_arguments(schema(), {"a": 1, "b": 2, "c": 3})


class McpSessionTest(unittest.TestCase):
    def test_handshake_pagination_and_scenario(self):
        with connect_mcp() as session:
            self.assertEqual(session.routes, {"math__add": "add"})
            self.assertEqual([s["function"]["name"] for s in session.schemas],
                             ["math__add"])
            events = []
            answer, history = run(TASK, mcp_model, mcp=session, emit=events.append)
        self.assertEqual(answer, "14")
        calls = [e for e in events if e["kind"] == "call"]
        main_calls = [e["data"]["function"]["name"] for e in calls
                      if e["agent"] == "main"]
        child_calls = [e["data"]["function"]["name"] for e in calls
                       if e["agent"] == "child"]
        self.assertIn("math__add", main_calls)
        self.assertEqual(child_calls, ["add"])
        self.assertEqual(main_calls.count("delegate"), 1)
        mcp_events = [e for e in events if e["kind"] == "mcp"]
        self.assertEqual(len(mcp_events), 1)
        data = mcp_events[0]["data"]
        self.assertEqual(data["service"], "math")
        self.assertEqual(data["remote"], "add")
        self.assertEqual(data["text"], "14")
        self.assertIsInstance(data["request_id"], int)
        self.assertTrue(data["ok"])
        for event in events:
            if event["kind"] == "request" and event["agent"] == "child":
                names = [t["function"]["name"] for t in event["data"]["tools"]]
                self.assertNotIn("math__add", names)
                self.assertNotIn("math__delete_file", names)
        self.assertNotIn("delete_file", str(events))

    def test_unapproved_not_exposed_or_callable(self):
        with connect_mcp() as session:
            with self.assertRaisesRegex(ValueError, "未批准"):
                session.call("math__delete_file", {"path": "x"})
            with self.assertRaisesRegex(ValueError, "未批准"):
                session.call("delete_file", {"path": "x"})
            self.assertFalse(session.last_call["ok"])

            bad = action("bad", "math__delete_file", path="x")
            replies = iter([
                {"role": "assistant", "tool_calls": [bad]},
                {"role": "assistant", "content": "结束"},
            ])
            events = []
            _, history = run("test", lambda messages, tools: next(replies),
                             mcp=session, emit=events.append)
        self.assertIn("未授权的工具", history[3]["content"])
        self.assertFalse(any(e["kind"] == "mcp" for e in events))

    def test_error_result_is_visible_observation(self):
        with connect_mcp() as session:
            with self.assertRaisesRegex(ValueError, "整数"):
                session.call("math__add", {"a": True, "b": 9})
            self.assertFalse(session.last_call["ok"])
            self.assertIsNone(session.last_call["request_id"])
            self.assertIn("整数", session.last_call["error"])

            # 绕过本地校验直接请求服务，确认服务端 isError 也映射为异常并保留请求 ID。
            with self.assertRaisesRegex(ValueError, "必须是整数"):
                invoke(session.client.request, session.routes, "math__add",
                       {"a": "x", "b": 9})
            self.assertIsInstance(session.client.last_request["id"], int)

            bad = action("sum", "math__add", a=5, b="9")
            replies = iter([
                {"role": "assistant", "tool_calls": [bad]},
                {"role": "assistant", "content": "已处理错误"},
            ])
            events = []
            _, history = run("test", lambda messages, tools: next(replies),
                             mcp=session, emit=events.append)
        self.assertTrue(history[3]["content"].startswith("错误："))
        self.assertIn("整数", history[3]["content"])
        mcp_events = [e for e in events if e["kind"] == "mcp"]
        self.assertEqual(len(mcp_events), 1)
        self.assertFalse(mcp_events[0]["data"]["ok"])
        self.assertEqual(mcp_events[0]["data"]["remote"], "add")

    def test_timeout_closes_child_process(self):
        script = (
            "import json,sys,time\n"
            "for line in sys.stdin:\n"
            "    msg=json.loads(line)\n"
            "    method=msg.get('method')\n"
            "    if method=='initialize':\n"
            "        print(json.dumps({'jsonrpc':'2.0','id':msg['id'],'result':"
            "{'protocolVersion':'2025-11-25','capabilities':{'tools':{}},"
            "'serverInfo':{'name':'slow','version':'0'}}}),flush=True)\n"
            "    elif method=='tools/list':\n"
            "        print(json.dumps({'jsonrpc':'2.0','id':msg['id'],'result':"
            "{'tools':[{'name':'add','description':'x','inputSchema':"
            "{'type':'object','properties':{'a':{'type':'integer'},'b':{'type':'integer'}},"
            "'required':['a','b']}}]}}),flush=True)\n"
            "    elif method=='tools/call':\n"
            "        time.sleep(10)\n"
        )
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "slow_server.py"
            path.write_text(script, encoding="utf-8")
            client = StdioClient([sys.executable, "-u", str(path)], timeout=1.0)
            try:
                client.initialize()
                self.assertEqual(len(client.list_tools()), 1)
                process = client.process
                with self.assertRaisesRegex(RuntimeError, "超时"):
                    client.request("tools/call", {"name": "add", "arguments": {"a": 1, "b": 2}})
                self.assertIsNotNone(process.poll())
            finally:
                client.close()
                client.close()
            self.assertIsNotNone(process.poll())


if __name__ == "__main__":
    unittest.main()
