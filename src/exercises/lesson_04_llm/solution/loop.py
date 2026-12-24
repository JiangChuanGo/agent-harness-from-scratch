"""第 4 课练习参考答案：处理模型的非法动作回复。"""

from .client import call_model
from .tools import TOOLS

Message = dict[str, str]

SYSTEM_PROMPT = (
    "你是一个计数器 Agent。阅读消息历史中的目标和最近一次工具结果。"
    "如果还没有达到目标，只回复 add_one；如果已经达到目标，只回复 done。"
    "不要输出解释、标点或代码块。"
)

ALLOWED_ACTIONS = {"add_one", "done"}


def parse_action(text: str) -> str:
    """把模型回复解析成 harness 认识的动作。"""
    action = text.strip().strip("`").strip().lower()
    if action not in ALLOWED_ACTIONS:
        raise ValueError(f"模型返回了无法识别的动作：{text!r}")
    return action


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
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": str(target)},
    ]
    count = 0
    for step in range(1, max_steps + 1):
        raw = call_model(messages)
        try:
            action = parse_action(raw)
        except ValueError:
            messages.append({"role": "assistant", "content": raw})
            messages.append(
                {
                    "role": "user",
                    "content": "无法识别的动作。请只回复 add_one 或 done，不要输出其他内容。",
                }
            )
            print(f"第 {step} 轮：无法识别的回复 {raw!r}，已要求模型重试")
            continue

        messages.append({"role": "assistant", "content": action})
        print(f"第 {step} 轮：count={count} → {action}")

        if action == "done":
            return count, messages

        count = execute_tool(action, count, {"amount": 1})
        messages.append({"role": "user", "content": f"工具结果：count={count}"})

    raise RuntimeError(f"已用完 {max_steps} 轮，尚未收到 done（count={count}）")


if __name__ == "__main__":
    result, history = run(target=3)
    print(f"最终结果：{result}")
    print("\n消息历史：")
    for message in history:
        print(f"{message['role']}: {message['content']}")
