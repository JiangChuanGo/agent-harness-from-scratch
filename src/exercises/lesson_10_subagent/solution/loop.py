"""第 10 课练习参考答案：主 Agent 通过 delegate 委派子任务。"""

from .client import call_model
from .context import build_context
from .subagent import run_subagent
from .tools import PARENT_TOOL_SCHEMAS, add, parse_arguments

PARENT_SYSTEM_PROMPT = (
    "你是一个主 Agent。你可以用 add 工具计算两个整数之和，"
    "也可以用 delegate 工具把独立的子任务委派给子 Agent。"
    "复杂任务先拆分成独立子任务，调用 delegate 获取结果后再汇总。"
)


def execute_tool(name: str, arguments: dict) -> str:
    if name == "add":
        try:
            result = add(**arguments)
        except TypeError as exc:
            raise ValueError(f"工具 add 的参数不合法：{arguments}") from exc
        return str(result)

    if name == "delegate":
        task = arguments.get("task")
        if not isinstance(task, str) or not task.strip():
            raise ValueError("delegate 需要非空字符串 task")
        print(f"[委派] {task}")
        result = run_subagent(task)
        print(f"[子 Agent 返回] {result}")
        return f"子 Agent 结果：{result}"

    raise ValueError(f"未知工具：{name}")


def run(
    task: str,
    max_steps: int = 8,
    max_context_messages: int = 8,
) -> tuple[str, list[dict]]:
    messages: list[dict] = [
        {"role": "system", "content": PARENT_SYSTEM_PROMPT},
        {"role": "user", "content": task},
    ]

    for step in range(1, max_steps + 1):
        context = build_context(messages, max_context_messages)
        assistant = call_model(context, tools=PARENT_TOOL_SCHEMAS)
        messages.append(assistant)
        tool_calls = assistant.get("tool_calls") or []

        if not tool_calls:
            content = assistant.get("content") or ""
            print(f"第 {step} 轮：最终回复：{content}")
            return content, messages

        for tool_call in tool_calls:
            function = tool_call["function"]
            name = function["name"]
            raw_arguments = function.get("arguments", "{}")
            print(f"第 {step} 轮：{name}({raw_arguments})")
            try:
                arguments = parse_arguments(raw_arguments)
                observation = execute_tool(name, arguments)
            except (ValueError, RuntimeError) as exc:
                observation = f"错误：{exc}"
            print(f"  -> {observation}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": observation,
                }
            )

    raise RuntimeError(f"主 Agent 已用完 {max_steps} 轮，尚未完成任务")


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
    result, history = run("请分别计算 2+3 和 4+5，然后把两个结果相加。")
    print(f"最终结果：{result}")
    print("\n主 Agent 消息历史：")
    print_history(history)
