"""第 9 课练习参考答案：用显式计划完成多步骤任务。"""

import json

from .client import call_model
from .context import build_context, inject_plan
from .plan import Plan
from .tools import TOOL_SCHEMAS, TOOLS

SYSTEM_PROMPT = (
    "你是一个会制定计划的计数器 Agent。处理任务时，先用 set_plan 制定步骤计划；"
    "每完成一步，用 complete_step 标记该步骤；用 add_one 把计数从 0 增加到目标值。"
    "全部步骤完成且达到目标后，直接回复最终结果。"
)


def parse_arguments(raw: str) -> dict:
    """解析 tool_call.function.arguments 中的 JSON 字符串。"""
    try:
        arguments = json.loads(raw or "{}")
    except json.JSONDecodeError as exc:
        raise ValueError(f"工具参数不是合法 JSON：{raw!r}") from exc
    if not isinstance(arguments, dict):
        raise ValueError(f"工具参数必须是 JSON 对象：{raw!r}")
    return arguments


def execute_tool(
    name: str,
    count: int,
    plan: Plan,
    arguments: dict,
) -> tuple[int, str]:
    """执行工具，返回新的计数和工具观察文本。"""
    if name == "add_one":
        tool = TOOLS.get(name)
        try:
            count = tool(count, **arguments)
        except TypeError as exc:
            raise ValueError(f"工具 {name} 的参数不合法：{arguments}") from exc
        return count, str(count)

    if name == "set_plan":
        steps = arguments.get("steps")
        if not isinstance(steps, list) or not all(isinstance(step, str) for step in steps):
            raise ValueError("set_plan 需要字符串列表 steps")
        plan.set_steps(steps)
        return count, f"计划已更新：{len(plan.steps)} 步"

    if name == "complete_step":
        index = arguments.get("index")
        plan.complete_step(index)
        return count, f"步骤 {index} 已完成"

    raise ValueError(f"未知工具：{name}")


def run(
    target: int,
    max_steps: int = 12,
    max_context_messages: int = 6,
) -> tuple[int, list[dict]]:
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"目标：{target}"},
    ]
    count = 0
    plan = Plan()

    for step in range(1, max_steps + 1):
        history_size = len(messages)
        context = build_context(messages, max_context_messages)
        context = inject_plan(context, plan.render())
        assistant = call_model(context, tools=TOOL_SCHEMAS)
        messages.append(assistant)
        tool_calls = assistant.get("tool_calls") or []

        if not tool_calls:
            print(
                f"第 {step} 轮：上下文 {len(context)}/{history_size} 条，"
                f"count={count} → 最终回复：{assistant.get('content')}"
            )
            return count, messages

        for tool_call in tool_calls:
            function = tool_call["function"]
            name = function["name"]
            raw_arguments = function.get("arguments", "{}")
            print(
                f"第 {step} 轮：上下文 {len(context)}/{history_size} 条，"
                f"count={count} → {name}({raw_arguments})"
            )
            try:
                arguments = parse_arguments(raw_arguments)
                count, observation = execute_tool(name, count, plan, arguments)
            except ValueError as exc:
                observation = f"错误：{exc}"
            print(f"  -> {observation}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": observation,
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
    print("\n完整消息历史：")
    print_history(history)
