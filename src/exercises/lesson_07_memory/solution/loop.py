"""第 7 课练习参考答案：带长期记忆的 Agent Loop。"""

import json
from pathlib import Path

from .client import call_model
from .context import build_context, inject_memory
from .memory import MemoryStore
from .tools import TOOL_SCHEMAS

SYSTEM_PROMPT = (
    "你是一个有长期记忆的助手。请直接回答用户的问题。"
    "如果用户告诉你名字、偏好等值得长期记住的信息，请调用 remember 工具保存。"
    "系统会自动把长期记忆注入到提示中。"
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


def execute_tool(name: str, memory: MemoryStore, arguments: dict) -> str:
    """执行工具并返回给模型的工具观察文本。"""
    if name != "remember":
        raise ValueError(f"未知工具：{name}")

    key = arguments.get("key")
    value = arguments.get("value")
    if not isinstance(key, str) or not isinstance(value, str):
        raise ValueError("remember 需要字符串类型的 key 和 value")

    memory.remember(key, value)
    return f"已记住：{key.strip()}={value.strip()}"


def run(
    user_message: str,
    max_steps: int = 5,
    max_context_messages: int = 6,
    memory_path: str | Path | None = None,
) -> tuple[str, list[dict]]:
    memory = MemoryStore(memory_path)
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    for step in range(1, max_steps + 1):
        history_size = len(messages)
        context = build_context(messages, max_context_messages)
        context = inject_memory(context, memory.render())
        assistant = call_model(context, tools=TOOL_SCHEMAS)
        messages.append(assistant)
        tool_calls = assistant.get("tool_calls") or []

        if not tool_calls:
            print(
                f"第 {step} 轮：上下文 {len(context)}/{history_size} 条，"
                f"长期记忆 {len(memory)} 条 → 最终回复：{assistant.get('content')}"
            )
            return assistant.get("content") or "", messages

        for tool_call in tool_calls:
            function = tool_call["function"]
            name = function["name"]
            raw_arguments = function.get("arguments", "{}")
            print(
                f"第 {step} 轮：上下文 {len(context)}/{history_size} 条，"
                f"长期记忆 {len(memory)} 条 → {name}({raw_arguments})"
            )
            try:
                arguments = parse_arguments(raw_arguments)
                observation = execute_tool(name, memory, arguments)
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

    raise RuntimeError(f"已用完 {max_steps} 轮，尚未收到最终回复")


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
        memory_path = Path(tmp) / "memory.json"

        print("第一次对话：写入长期记忆")
        answer, _ = run(
            "请记住：我叫小明，回答尽量简短。",
            memory_path=memory_path,
        )
        print(f"回答：{answer}")

        print("\n第二次对话：从长期记忆读取")
        answer, history = run(
            "我的名字和回答偏好是什么？",
            memory_path=memory_path,
        )
        print(f"回答：{answer}")

        print("\n当前长期记忆：")
        print(MemoryStore(memory_path).render())
        print("\n完整消息历史：")
        print_history(history)
