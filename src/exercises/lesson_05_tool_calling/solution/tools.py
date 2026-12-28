"""第 5 课练习：计数器工具与 OpenAI 工具 schema。"""

from collections.abc import Callable


def add_one(count: int, amount: int = 1) -> int:
    """返回计数增加 amount 后的值。"""
    if type(amount) is not int:
        raise ValueError("amount 必须是整数")
    return count + amount


TOOLS: dict[str, Callable[..., int]] = {
    "add_one": add_one,
}

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "add_one",
            "description": "把当前计数增加 amount，并返回新的计数。",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "integer",
                        "description": "要增加的数量，默认 1。",
                    }
                },
                "required": [],
            },
        },
    }
]
