"""第 13 课：把流式分片归一化并合并成完整模型回复。"""


def assemble(chunks, on_delta):
    """合并 text/tool/end 分片；只有收到 end 才返回完整 assistant 消息。"""
    text, slots = [], {}
    for part in chunks:
        if not isinstance(part, dict):
            raise ValueError("未知分片")
        kind = part.get("kind")
        if kind == "end":
            if sorted(slots) != list(range(len(slots))):
                raise ValueError("工具序号不连续")
            reply = {"role": "assistant", "content": "".join(text) or None}
            if slots:
                reply["tool_calls"] = [slots[i] for i in sorted(slots)]
            return reply
        if kind == "text":
            value = part.get("text")
            if not isinstance(value, str):
                raise ValueError("文本分片必须是字符串")
            text.append(value)
        elif kind == "tool":
            i = part.get("index")
            if type(i) is not int or i < 0:
                raise ValueError("工具序号无效")
            call = slots.setdefault(i, {
                "id": "", "type": "function",
                "function": {"name": "", "arguments": ""},
            })
            call["id"] += part.get("id", "")
            for field in ("name", "arguments"):
                value = part.get(field, "")
                if not isinstance(value, str):
                    raise ValueError("工具分片必须是字符串")
                call["function"][field] += value
        else:
            raise ValueError("未知分片")
        if on_delta is not None:
            on_delta(part)
    raise RuntimeError("响应提前中断")


def _split(text, parts=2):
    """把字符串拆成最多 parts 个非空片段，便于离线模拟流式输出。"""
    if not text:
        return []
    parts = max(1, min(parts, len(text)))
    size, extra = divmod(len(text), parts)
    chunks, start = [], 0
    for index in range(parts):
        width = size + (1 if index < extra else 0)
        chunks.append(text[start:start + width])
        start += width
    return [chunk for chunk in chunks if chunk]


def reply_chunks(reply, *, parts=2):
    """把一条完整 assistant 回复拆成归一化分片，最后发出 end。"""
    if not isinstance(reply, dict):
        raise ValueError("模型回复必须是对象")
    content = reply.get("content")
    if isinstance(content, str):
        for piece in _split(content, parts):
            yield {"kind": "text", "text": piece}
    calls = reply.get("tool_calls") or []
    if not isinstance(calls, list):
        raise ValueError("tool_calls 应为列表")
    for index, call in enumerate(calls):
        if not isinstance(call, dict) or not isinstance(call.get("function"), dict):
            raise ValueError("工具调用格式无效")
        fn = call["function"]
        arguments = fn.get("arguments", "")
        if not isinstance(arguments, str):
            raise ValueError("arguments 应为字符串")
        pieces = _split(arguments, parts) or [""]
        yield {
            "kind": "tool", "index": index,
            "id": call.get("id", ""), "name": fn.get("name", ""),
            "arguments": pieces[0],
        }
        for piece in pieces[1:]:
            yield {"kind": "tool", "index": index, "arguments": piece}
    yield {"kind": "end"}


def stream_model(model, messages, tools=None):
    """调用一次非流式模型，再把完整回复拆成分片序列。"""
    reply = model(messages, tools=tools)
    yield from reply_chunks(reply)
