"""第 7 课：把 Agent 状态保存到 JSON 文件，支持断点恢复。"""

import json
from pathlib import Path


def load_state(path: str | Path) -> dict | None:
    """读取状态文件；文件不存在时返回 None。"""
    state_path = Path(path)
    if not state_path.exists():
        return None

    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"状态文件不是合法 JSON：{state_path}") from exc

    if not isinstance(data, dict):
        raise ValueError("状态文件必须是 JSON 对象")

    target = data.get("target")
    count = data.get("count")
    messages = data.get("messages")

    if not isinstance(target, int) or isinstance(target, bool):
        raise ValueError("状态文件缺少合法的 target")
    if not isinstance(count, int) or isinstance(count, bool):
        raise ValueError("状态文件缺少合法的 count")
    if not isinstance(messages, list) or not all(
        isinstance(message, dict) for message in messages
    ):
        raise ValueError("状态文件缺少合法的 messages")

    return {"target": target, "count": count, "messages": messages}


def save_state(path: str | Path, state: dict) -> None:
    """把状态写入 JSON 文件；先写临时文件再替换，避免写到一半损坏。"""
    state_path = Path(path)
    state_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = state_path.with_name(state_path.name + ".tmp")
    temp_path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temp_path.replace(state_path)
