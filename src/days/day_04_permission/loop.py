"""第 4 日：在执行工具前做权限检查。"""

import argparse
import json
from collections.abc import Callable
from pathlib import Path

from .client import call_model
from .context import build_context
from .permissions import PermissionDenied, PermissionManager
from .tools import TOOL_SCHEMAS, delete_file, list_files, read_file, write_file

SYSTEM_PROMPT = (
    "你是一个操作工作区文件的助手。可用工具：list_files、read_file、write_file、delete_file。"
    "如果工具返回权限不足或路径错误，请如实告诉用户，不要反复尝试。"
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
    workspace: Path,
    permission: PermissionManager,
    arguments: dict,
) -> str:
    """先做权限检查，再执行工具。"""
    resolved = permission.authorize(name, arguments)

    if name == "list_files":
        return list_files(workspace)
    if name == "read_file" and resolved is not None:
        return read_file(resolved)
    if name == "write_file" and resolved is not None:
        content = arguments.get("content")
        if not isinstance(content, str):
            raise ValueError("write_file 需要字符串类型的 content")
        return write_file(resolved, content)
    if name == "delete_file" and resolved is not None:
        return delete_file(resolved)
    raise ValueError(f"未知工具：{name}")


def run(
    user_message: str,
    workspace: str | Path,
    approver: Callable[[str, dict], bool] | None = None,
    max_steps: int = 5,
    max_context_messages: int = 6,
) -> tuple[str, list[dict]]:
    permission = PermissionManager(workspace, approver=approver)
    messages: list[dict] = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    for step in range(1, max_steps + 1):
        history_size = len(messages)
        context = build_context(messages, max_context_messages)
        assistant = call_model(context, tools=TOOL_SCHEMAS)
        messages.append(assistant)
        tool_calls = assistant.get("tool_calls") or []

        if not tool_calls:
            print(
                f"第 {step} 轮：上下文 {len(context)}/{history_size} 条 → "
                f"最终回复：{assistant.get('content')}"
            )
            return assistant.get("content") or "", messages

        for tool_call in tool_calls:
            function = tool_call["function"]
            name = function["name"]
            raw_arguments = function.get("arguments", "{}")
            print(
                f"第 {step} 轮：上下文 {len(context)}/{history_size} 条 → "
                f"{name}({raw_arguments})"
            )
            try:
                arguments = parse_arguments(raw_arguments)
                observation = execute_tool(
                    name,
                    permission.workspace,
                    permission,
                    arguments,
                )
            except (PermissionDenied, ValueError, OSError) as exc:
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


def approver(tool_name: str, arguments: dict) -> bool:
    print(f"[审批请求] {tool_name} {arguments}")
    try:
        answer = input("是否允许执行？[yes/no，默认 no] ")
    except EOFError:
        return False
    return answer.strip().lower() == "yes"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="演示工作区文件操作与权限审批")
    parser.add_argument(
        "-d", "--workspace", type=Path, default=Path.cwd(), help="工作区目录，默认为当前目录"
    )
    args = parser.parse_args()
    workspace = args.workspace.expanduser().resolve()
    if workspace.exists() and not workspace.is_dir():
        parser.error(f"工作区路径不是目录：{workspace}")
    print(f"工作区：{workspace}")

    print("第一次对话：创建并读取文件")
    answer, first_history = run(
        "请在 workspace 里创建 notes.txt，内容为 hello，然后读取它。",
        workspace,
        approver=approver,
    )
    print(f"回答：{answer}")
    print("工作区文件：", sorted(path.name for path in workspace.iterdir()))
    print("\n完整消息历史：")
    print_history(first_history)

    print("\n第二次对话：尝试删除文件")
    answer, history = run(
        "请删除 notes.txt。",
        workspace,
        approver=approver,
    )
    print(f"回答：{answer}")
    print("工作区文件：", sorted(path.name for path in workspace.iterdir()))
    print("\n完整消息历史：")
    print_history(history)
