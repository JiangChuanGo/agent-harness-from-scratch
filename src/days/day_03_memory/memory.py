"""第 3 日：长期记忆存储，把记忆保存到 JSON 文件。"""

import json
from pathlib import Path

MEMORY_KEYS = ("user_name", "answer_style")


class MemoryStore:
    """键值形式的长期记忆；path 为 None 时只保存在内存中。"""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else None
        self.entries: dict[str, str] = {}
        self.load()

    def load(self) -> None:
        """从文件加载记忆；文件不存在时保持空字典。"""
        if self.path is None or not self.path.exists():
            self.entries = {}
            return

        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"记忆文件不是合法 JSON：{self.path}") from exc

        if not isinstance(data, dict) or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in data.items()
        ):
            raise ValueError("记忆文件必须是键和值都为字符串的 JSON 对象")

        if any(key not in MEMORY_KEYS for key in data):
            raise ValueError(f"记忆文件只支持以下键：{', '.join(MEMORY_KEYS)}")
        self.entries = data

    def save(self) -> None:
        """把记忆写入 JSON 文件；先写临时文件再替换，避免写到一半损坏。"""
        if self.path is None:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = self.path.with_name(self.path.name + ".tmp")
        temp_path.write_text(
            json.dumps(self.entries, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temp_path.replace(self.path)

    def remember(self, key: str, value: str) -> None:
        """保存或更新一条记忆，并立即持久化。"""
        if key not in MEMORY_KEYS:
            raise ValueError(f"记忆键必须是以下之一：{', '.join(MEMORY_KEYS)}")
        value = value.strip()
        if not value:
            raise ValueError("value 不能为空")
        self.entries[key] = value
        self.save()

    def get(self, key: str) -> str | None:
        return self.entries.get(key)

    def render(self) -> str:
        """把全部长期记忆格式化成可注入 system prompt 的文本。"""
        if not self.entries:
            return ""
        lines = [f"- {key}：{value}" for key, value in self.entries.items()]
        return "长期记忆：\n" + "\n".join(lines)

    def __len__(self) -> int:
        return len(self.entries)
