"""第 6 课练习起点：为模型构建受预算限制的上下文。"""


def build_context(messages: list[dict], max_messages: int = 6) -> list[dict]:
    """返回要发送给模型的上下文。"""
    # TODO: 保留 system、user 和最近若干完整消息组，不超过 max_messages。
    # 注意不能拆开 assistant(tool_calls) 和对应的 tool 消息。
    return messages
