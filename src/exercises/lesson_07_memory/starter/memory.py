"""第 7 课练习起点：把 Agent 状态保存到 JSON 文件。"""

import json
from pathlib import Path


def load_state(path: str | Path) -> dict | None:
    """读取状态文件；文件不存在时返回 None。"""
    # TODO: 文件不存在返回 None；校验 JSON 对象以及 target/count/messages 字段。
    return None


def save_state(path: str | Path, state: dict) -> None:
    """把状态写入 JSON 文件。"""
    # TODO: 创建父目录，并以 UTF-8 写入 JSON。
    pass
