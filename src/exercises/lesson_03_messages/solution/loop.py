"""第 3 课练习参考答案：把工具错误记录进消息历史。"""

from .tools import TOOLS

Message = dict[str, str]


def _current_count(messages: list[Message]) -> int:
    for message in reversed(messages):
        if message["role"] == "tool" and message["content"].isdigit():
            return int(message["content"])
    return 0


def mock_model(messages: list[Message]) -> str:
    """模拟模型：从消息历史中读取目标和最近一次有效的工具结果。"""
    target = int(messages[1]["content"])
    count = _current_count(messages)
    return "done" if count >= target else "add_one"


def execute_tool(name: str, count: int, arguments: dict[str, int]) -> int:
    """按名字查找工具，校验并执行，返回新的计数。"""
    tool = TOOLS.get(name)
    if tool is None:
        raise ValueError(f"未知工具：{name}")
    try:
        return tool(count, **arguments)
    except TypeError as exc:
        raise ValueError(f"工具 {name} 的参数不合法：{arguments}") from exc


def run(target: int, max_steps: int = 10) -> tuple[int, list[Message]]:
    messages: list[Message] = [
        {
            "role": "system",
            "content": "用 add_one 工具把计数增加到目标值，达到后返回 done。",
        },
        {"role": "user", "content": str(target)},
    ]
    count = 0
    for step in range(1, max_steps + 1):
        action = mock_model(messages)
        messages.append({"role": "assistant", "content": action})
        print(f"第 {step} 轮：count={count} → {action}")

        if action == "done":
            return count, messages

        try:
            count = execute_tool(action, count, {"amount": 1})
        except ValueError as exc:
            messages.append({"role": "tool", "content": f"错误：{exc}"})
            continue

        messages.append({"role": "tool", "content": str(count)})

    raise RuntimeError(f"已用完 {max_steps} 轮，尚未收到 done（count={count}）")


if __name__ == "__main__":
    result, history = run(target=3)
    print(f"最终结果：{result}")
    print("\n消息历史：")
    for message in history:
        print(f"{message['role']}: {message['content']}")
