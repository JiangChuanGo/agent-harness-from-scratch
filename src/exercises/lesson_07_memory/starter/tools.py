"""第 7 课：长期记忆工具 remember 的 OpenAI schema。"""

TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "remember",
            "description": "把用户的名字、偏好等值得长期记住的信息保存到长期记忆。",
            "parameters": {
                "type": "object",
                "properties": {
                    "key": {
                        "type": "string",
                        "description": "记忆的键，例如：用户名字、回答偏好。",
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
