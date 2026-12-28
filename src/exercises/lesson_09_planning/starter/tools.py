"""第 9 课：计数器工具与计划工具的 OpenAI schema。"""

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
    },
    {
        "type": "function",
        "function": {
            "name": "set_plan",
            "description": "为当前任务制定步骤计划，覆盖旧计划。",
            "parameters": {
                "type": "object",
                "properties": {
                    "steps": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "按顺序排列的步骤描述。",
                    }
                },
                "required": ["steps"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "complete_step",
            "description": "把计划中的某一步标记为完成。",
            "parameters": {
                "type": "object",
                "properties": {
                    "index": {
                        "type": "integer",
                        "description": "从 1 开始的步骤编号。",
                    }
                },
                "required": ["index"],
            },
        },
    },
]
