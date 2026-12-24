"""第 10 课：隔离上下文的子 Agent。"""

from .client import call_model
from .context import build_context
from .tools import CHILD_TOOL_SCHEMAS, add, parse_arguments

SUBAGENT_SYSTEM_PROMPT = (
    "你是一个子 Agent，只负责完成委派给你的子任务。"
    "你可以使用 add 工具计算两个整数的和。完成后直接回复结果，不要调用 delegate。"
)


def execute_child_tool(name: str, arguments: dict) -> str:
    if name != "add":
        raise ValueError(f"子 Agent 不支持工具：{name}")
    try:
        result = add(**arguments)
    except TypeError as exc:
        raise ValueError(f"工具 add 的参数不合法：{arguments}") from exc
    return str(result)


def run_subagent(task: str, max_steps: int = 5, max_context_messages: int = 4) -> str:
    """用全新的消息上下文运行子 Agent，只返回最终文本结果。"""
    messages: list[dict] = [
        {"role": "system", "content": SUBAGENT_SYSTEM_PROMPT},
        {"role": "user", "content": task},
    ]

    for step in range(1, max_steps + 1):
        context = build_context(messages, max_context_messages)
        assistant = call_model(context, tools=CHILD_TOOL_SCHEMAS)
        messages.append(assistant)
        tool_calls = assistant.get("tool_calls") or []

        if not tool_calls:
            content = assistant.get("content") or ""
            print(f"  [子 Agent 第 {step} 轮] 最终回复：{content}")
            return content

        for tool_call in tool_calls:
            function = tool_call["function"]
            name = function["name"]
            raw_arguments = function.get("arguments", "{}")
            print(f"  [子 Agent 第 {step} 轮] {name}({raw_arguments})")
            try:
                arguments = parse_arguments(raw_arguments)
                observation = execute_child_tool(name, arguments)
            except ValueError as exc:
                observation = f"错误：{exc}"
            print(f"    -> {observation}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": observation,
                }
            )

    raise RuntimeError(f"子 Agent 已用完 {max_steps} 轮，尚未完成任务：{task}")
