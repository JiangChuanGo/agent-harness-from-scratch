"""第 5 日：计数器工具与计划工具的 OpenAI schema。"""

from collections.abc import Callable


def add_one(count: int) -> int:
    """返回计数加 1 后的值。"""
    return count + 1


TOOLS: dict[str, Callable[..., int]] = {
    "add_one": add_one,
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
