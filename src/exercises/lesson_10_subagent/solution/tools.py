"""第 10 课：加法工具、委派工具与参数解析。"""

import json


def add(a: int, b: int) -> int:
    if (
        not isinstance(a, int)
        or isinstance(a, bool)
        or not isinstance(b, int)
        or isinstance(b, bool)
    ):
        raise ValueError("add 需要两个整数")
    return a + b


def parse_arguments(raw: str) -> dict:
    """解析 tool_call.function.arguments 中的 JSON 字符串。"""
    try:
        arguments = json.loads(raw or "{}")
    except json.JSONDecodeError as exc:
        raise ValueError(f"工具参数不是合法 JSON：{raw!r}") from exc
    if not isinstance(arguments, dict):
        raise ValueError(f"工具参数必须是 JSON 对象：{raw!r}")
    return arguments


ADD_SCHEMA = {
    "type": "function",
    "function": {
        "name": "add",
        "description": "计算两个整数之和。",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "integer", "description": "第一个整数。"},
                "b": {"type": "integer", "description": "第二个整数。"},
            },
            "required": ["a", "b"],
        },
    },
}

DELEGATE_SCHEMA = {
    "type": "function",
    "function": {
        "name": "delegate",
        "description": "把独立的子任务委派给子 Agent，返回子 Agent 的最终结果。",
        "parameters": {
            "type": "object",
            "properties": {
                "task": {
                    "type": "string",
                    "description": "清晰、独立的子任务描述。",
                }
            },
            "required": ["task"],
        },
    },
}

CHILD_TOOL_SCHEMAS = [ADD_SCHEMA]
PARENT_TOOL_SCHEMAS = [ADD_SCHEMA, DELEGATE_SCHEMA]
