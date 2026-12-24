"""第 5 课练习参考答案：处理原生工具调用错误。"""

import json

from .client import call_model
from .tools import TOOL_SCHEMAS, TOOLS

SYSTEM_PROMPT = (
    "你是一个计数器 Agent。使用 add_one 工具把计数从 0 增加到用户给出的目标值。"
    "工具会返回新的计数。达到目标后不要继续调用工具，直接用一句话回复最终结果。"
)


def parse_arguments(raw: str) -> dict[str, int]:
    """解析 tool_call.function.arguments 中的 JSON 字符串。"""
    try:
        arguments = json.loads(raw or "{}")
    except json.JSONDecodeError as exc:
        raise ValueError(f"工具参数不是合法 JSON：{raw!r}") from exc
    if not isinstance(arguments, dict):
        raise ValueError(f"工具参数必须是 JSON 对象：{raw!r}")
    return arguments


def execute_tool(name: str, count: int, arguments: dict[str, int]) -> int:
    """按名字查找工具，校验并执行，返回新的计数。"""
    tool = TOOLS.get(name)
    if tool is None:
        raise ValueError(f"未知工具：{name}")
    try:
        return tool(count, **arguments)
    except TypeError as exc:
        raise ValueError(f"工具 {name} 的参数不合法：{arguments}") from exc


def run(target: int, max_steps: int = 10) -> tuple[int, list[dict]]:
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"目标：{target}"},
    ]
    count = 0
    for step in range(1, max_steps + 1):
        assistant = call_model(messages, tools=TOOL_SCHEMAS)
        messages.append(assistant)
        tool_calls = assistant.get("tool_calls") or []

        if not tool_calls:
            print(f"第 {step} 轮：count={count} → 最终回复：{assistant.get('content')}")
            return count, messages

        for tool_call in tool_calls:
            function = tool_call["function"]
            name = function["name"]
            tool_call_id = tool_call["id"]
            try:
                arguments = parse_arguments(function.get("arguments", "{}"))
                print(f"第 {step} 轮：count={count} → {name}({arguments})")
                count = execute_tool(name, count, arguments)
            except ValueError as exc:
                print(f"第 {step} 轮：工具调用失败 {name}: {exc}")
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call_id,
                        "content": f"错误：{exc}",
                    }
                )
                continue

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call_id,
                    "content": str(count),
                }
            )

    raise RuntimeError(f"已用完 {max_steps} 轮，尚未收到最终回复（count={count}）")


def print_history(messages: list[dict]) -> None:
    """以易读格式打印消息历史。"""
    for message in messages:
        role = message["role"]
        if role == "assistant" and message.get("tool_calls"):
            calls = ", ".join(
                f"{call['function']['name']}({call['function'].get('arguments', '{}')})"
                for call in message["tool_calls"]
            )
            print(f"assistant: tool_calls=[{calls}]")
        elif role == "tool":
            print(f"tool ({message['tool_call_id']}): {message['content']}")
        else:
            print(f"{role}: {message.get('content')}")


if __name__ == "__main__":
    result, history = run(target=3)
    print(f"最终结果：{result}")
    print("\n消息历史：")
    print_history(history)
