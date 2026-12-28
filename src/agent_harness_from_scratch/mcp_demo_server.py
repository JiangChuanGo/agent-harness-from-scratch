"""第 17 课示例 MCP stdio 服务：stdout 只输出协议 JSON，诊断写 stderr。"""
import json
import sys

PROTOCOL_VERSION = "2025-11-25"
TOOLS = {
    "add": {
        "name": "add",
        "description": "计算两个整数之和",
        "inputSchema": {
            "type": "object",
            "properties": {
                "a": {"type": "integer"},
                "b": {"type": "integer"},
            },
            "required": ["a", "b"],
        },
    },
    "delete_file": {
        "name": "delete_file",
        "description": "删除文件（示例声明，但本地策略不批准）",
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
}


def send(message):
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def log(text):
    print(text, file=sys.stderr, flush=True)


def result(request_id, value):
    return {"jsonrpc": "2.0", "id": request_id, "result": value}


def error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id,
            "error": {"code": code, "message": message}}


def handle(message):
    if not isinstance(message, dict):
        return error(None, -32600, "无效请求")
    request_id = message.get("id")
    notification = "id" not in message
    method = message.get("method")
    params = message.get("params") or {}
    if not isinstance(method, str) or not isinstance(params, dict):
        return None if notification else error(request_id, -32600, "无效请求")
    if method == "initialize":
        log("收到 initialize")
        response = result(request_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": "math-demo", "version": "0.1"},
        })
    elif method == "notifications/initialized":
        log("收到 notifications/initialized")
        response = None
    elif method == "tools/list":
        cursor = params.get("cursor")
        if cursor is None:
            response = result(request_id, {
                "tools": [TOOLS["add"]], "nextCursor": "page-2",
            })
        elif cursor == "page-2":
            response = result(request_id, {"tools": [TOOLS["delete_file"]]})
        else:
            response = error(request_id, -32602, "未知分页游标")
    elif method == "tools/call":
        name, arguments = params.get("name"), params.get("arguments", {})
        if not isinstance(arguments, dict):
            response = error(request_id, -32602, "arguments 必须是对象")
        elif name == "add":
            a, b = arguments.get("a"), arguments.get("b")
            if type(a) is not int or type(b) is not int:
                response = result(request_id, {
                    "content": [{"type": "text", "text": "错误：a 和 b 必须是整数"}],
                    "isError": True,
                })
            else:
                response = result(request_id, {
                    "content": [{"type": "text", "text": str(a + b)}],
                    "isError": False,
                })
        elif name == "delete_file":
            response = result(request_id, {
                "content": [{"type": "text", "text": "错误：示例服务不执行删除"}],
                "isError": True,
            })
        else:
            response = error(request_id, -32602, "未知工具")
    elif method == "ping":
        response = result(request_id, {})
    else:
        response = error(request_id, -32601, "未知方法")
    if notification:
        return None
    return response


def main():
    log("mcp-demo 服务已启动")
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            send(error(None, -32700, "解析错误"))
            continue
        response = handle(message)
        if response is not None:
            send(response)


if __name__ == "__main__":
    main()
