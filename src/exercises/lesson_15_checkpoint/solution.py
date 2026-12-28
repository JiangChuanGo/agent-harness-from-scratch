def next_step(state, max_steps):
    """校验 ready 检查点并返回下一轮编号。"""
    if not isinstance(state, dict):
        raise ValueError("检查点格式无效")
    if state.get("version") != 1 or state.get("phase") != "ready":
        raise ValueError("检查点不能自动恢复")
    step = state.get("completed_steps")
    if type(step) is not int or not 0 <= step < max_steps:
        raise ValueError("轮次错误或预算耗尽")
    return step + 1


def validate_history(history):
    """检查工具调用与结果 ID 是否完整配对。"""
    if not isinstance(history, list) or len(history) < 2:
        raise ValueError("检查点历史格式无效")
    if history[0].get("role") != "system" or history[1].get("role") != "user":
        raise ValueError("检查点头两条消息必须是 system 和 user")
    index = 2
    while index < len(history):
        message = history[index]
        if message.get("role") == "tool":
            raise ValueError("检查点存在没有对应调用的工具结果")
        if message.get("role") == "assistant" and message.get("tool_calls"):
            ids = [call.get("id") for call in message["tool_calls"]]
            results = []
            index += 1
            while index < len(history) and history[index].get("role") == "tool":
                results.append(history[index].get("tool_call_id"))
                index += 1
            if results != ids:
                raise ValueError("检查点工具结果不完整")
            continue
        index += 1
