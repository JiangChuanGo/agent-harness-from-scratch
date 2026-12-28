def assemble(chunks, on_delta):
    """合并 text/tool/end 分片；只有收到 end 才返回完整 assistant 消息。"""
    raise NotImplementedError
