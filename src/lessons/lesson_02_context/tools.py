"""第 2 课：计数器工具与 OpenAI 工具 schema。"""

from collections.abc import Callable


def add_one(count: int) -> int:
    """返回计数加 1 后的值。"""
    return count + 1


def add_two(count: int) -> int:
    """返回计数加 2 后的值。"""
    return count + 2


TOOLS: dict[str, Callable[..., int]] = {
    "add_one": add_one,
    "add_two": add_two,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "add_one",
            "description": "把当前计数加 1，并返回新的计数。",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_two",
            "description": "把当前计数加 2，并返回新的计数。",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]
