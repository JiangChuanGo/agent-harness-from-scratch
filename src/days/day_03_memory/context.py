"""第 3 日：短期上下文裁剪，以及把长期记忆注入 system prompt。"""


def _group_messages(messages: list[dict]) -> list[list[dict]]:
    """把 assistant(tool_calls) 和紧随其后的 tool 消息合成一个不可拆分的组。"""
    groups: list[list[dict]] = []
    index = 0
    while index < len(messages):
        message = messages[index]
        if message["role"] == "assistant" and message.get("tool_calls"):
            group = [message]
            index += 1
            while index < len(messages) and messages[index]["role"] == "tool":
                group.append(messages[index])
                index += 1
            groups.append(group)
        else:
            groups.append([message])
            index += 1
    return groups


def build_context(messages: list[dict], max_messages: int = 6) -> list[dict]:
    """保留 system、user 和最近若干完整消息组，不超过 max_messages。"""
    if len(messages) < 2:
        raise ValueError("messages 至少需要包含 system 和 user 两条消息")
    if messages[0]["role"] != "system" or messages[1]["role"] != "user":
        raise ValueError("messages 的前两条必须是 system 和 user")
    if max_messages < 2:
        raise ValueError("max_messages 至少为 2")

    head = messages[:2]
    groups = _group_messages(messages[2:])
    remaining = max_messages - len(head)

    selected: list[list[dict]] = []
    for group in reversed(groups):
        if len(group) > remaining:
            break
        selected.append(group)
        remaining -= len(group)

    selected.reverse()
    return [*head, *(message for group in selected for message in group)]


def inject_memory(context: list[dict], memory_text: str) -> list[dict]:
    """把长期记忆追加到 system 消息，不修改传入的消息对象。"""
    if not memory_text:
        return context
    if not context or context[0]["role"] != "system":
        raise ValueError("上下文的第一条必须是 system 消息")

    system = dict(context[0])
    system["content"] = f"{system.get('content', '')}\n\n{memory_text}".strip()
    print(f"已注入{memory_text}")
    return [system, *context[1:]]
