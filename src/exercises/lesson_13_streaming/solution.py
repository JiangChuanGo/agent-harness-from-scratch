def assemble(chunks, on_delta):
    """合并 text/tool/end 分片；只有收到 end 才返回完整 assistant 消息。"""
    text, slots = [], {}
    for part in chunks:
        kind = part["kind"]
        if kind == "end":
            if sorted(slots) != list(range(len(slots))):
                raise ValueError("工具序号不连续")
            reply = {"role": "assistant", "content": "".join(text) or None}
            if slots:
                reply["tool_calls"] = [slots[i] for i in sorted(slots)]
            return reply
        if kind == "text":
            text.append(part["text"])
        elif kind == "tool":
            i = part["index"]
            if type(i) is not int or i < 0:
                raise ValueError("工具序号无效")
            call = slots.setdefault(i, {
                "id": "", "type": "function",
                "function": {"name": "", "arguments": ""},
            })
            call["id"] += part.get("id", "")
            for field in ("name", "arguments"):
                call["function"][field] += part.get(field, "")
        else:
            raise ValueError("未知分片")
        if on_delta is not None:
            on_delta(part)
    raise RuntimeError("响应提前中断")
