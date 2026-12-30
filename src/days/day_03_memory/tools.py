"""第 3 日：长期记忆工具 remember 的 OpenAI schema。"""

from .memory import MEMORY_KEYS

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "remember",
            "description": "保存或更新用户姓名或回答风格。",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {
                        "type": "string",
                        "enum": list(MEMORY_KEYS),
                        "description": "user_name 表示用户姓名，answer_style 表示回答风格。",
                    },
                    "value": {
                        "type": "string",
                        "description": "要记住的内容。",
                    },
                },
                "required": ["key", "value"],
            },
        },
    }
]
