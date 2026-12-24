"""第 7 课练习参考答案：用 Memory 保存状态，支持中断后恢复运行。"""

import json
from pathlib import Path

from .client import call_model
from .context import build_context
from .memory import load_state, save_state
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


def _save_checkpoint(
    memory_path: str | Path | None,
    target: int,
    count: int,
    messages: list[dict],
) -> None:
    """在安全边界保存状态；没有配置 memory_path 时什么也不做。"""
    if memory_path is None:
        return
    save_state(
        memory_path,
        {"target": target, "count": count, "messages": messages},
    )


def run(
    target: int,
    max_steps: int = 10,
    max_context_messages: int = 6,
    memory_path: str | Path | None = None,
    reset: bool = False,
) -> tuple[int, list[dict]]:
    state = None if reset or memory_path is None else load_state(memory_path)

    if state is None:
        count = 0
        messages: list[dict] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"目标：{target}"},
        ]
        _save_checkpoint(memory_path, target, count, messages)
    else:
        if state["target"] != target:
            raise ValueError(
                f"状态文件中的目标是 {state['target']}，与当前目标 {target} 不一致"
            )
        count = state["count"]
        messages = state["messages"]

    for step in range(1, max_steps + 1):
        history_size = len(messages)
        context = build_context(messages, max_context_messages)
        assistant = call_model(context, tools=TOOL_SCHEMAS)
        messages.append(assistant)
        tool_calls = assistant.get("tool_calls") or []

        if not tool_calls:
            print(
                f"第 {step} 轮：上下文 {len(context)}/{history_size} 条，"
                f"count={count} → 最终回复：{assistant.get('content')}"
            )
            _save_checkpoint(memory_path, target, count, messages)
            return count, messages

        for tool_call in tool_calls:
            function = tool_call["function"]
            name = function["name"]
            arguments = parse_arguments(function.get("arguments", "{}"))
            print(
                f"第 {step} 轮：上下文 {len(context)}/{history_size} 条，"
                f"count={count} → {name}({arguments})"
            )
            count = execute_tool(name, count, arguments)
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": str(count),
                }
            )

        # 一轮内的 assistant 和全部 tool 结果都写完后，才保存检查点
        _save_checkpoint(memory_path, target, count, messages)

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
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        state_file = Path(tmp) / "agent_state.json"

        print("第一次运行（最多 2 轮）：")
        try:
            run(
                target=5,
                max_steps=2,
                max_context_messages=6,
                memory_path=state_file,
                reset=True,
            )
        except RuntimeError as exc:
            print(f"运行中断：{exc}")

        print("\n从状态文件恢复：")
        result, history = run(
            target=5,
            max_steps=10,
            max_context_messages=6,
            memory_path=state_file,
        )
        print(f"最终结果：{result}")
        print(f"完整消息历史：{len(history)} 条")

        state = load_state(state_file)
        print(
            f"状态文件记录：target={state['target']}，"
            f"count={state['count']}，messages={len(state['messages'])} 条"
        )
