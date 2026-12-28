from copy import deepcopy


def fit(head, groups, tools, measure, limit, reserve):
    """保留固定头和最近的完整调用组，使输入加预留不超过 limit。"""
    if not 0 <= reserve < limit:
        raise ValueError("预留量无效")
    window = deepcopy(head)

    def cost(messages):
        return measure({"messages": messages, "tools": tools})

    if cost(window) + reserve > limit:
        raise ValueError("固定输入超限")
    tail = []
    for group in reversed(groups):
        if cost(window + group + tail) + reserve > limit:
            if not tail:
                raise ValueError("最新调用组超限")
            break
        tail = group + tail
    return deepcopy(window + tail), cost(window + tail)
