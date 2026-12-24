"""第 7 课练习起点：实现长期记忆存储 MemoryStore。"""

import json
from pathlib import Path


class MemoryStore:
    """键值形式的长期记忆；path 为 None 时只保存在内存中。"""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path is not None else None
        self.entries: dict[str, str] = {}
        self.load()

    def load(self) -> None:
        """从文件加载记忆；文件不存在时保持空字典。"""
        # TODO: 文件不存在时保持空字典；
        # 否则读取 JSON 并校验它是“键和值都为字符串”的 JSON 对象。
        pass

    def save(self) -> None:
        """把记忆写入 JSON 文件。"""
        # TODO: path 为 None 时直接返回；自动创建父目录；
        # 以 UTF-8 写入 JSON，保留中文可读；建议临时文件 + replace。
        pass

    def remember(self, key: str, value: str) -> None:
        """保存或更新一条记忆，并立即持久化。"""
        # TODO: 去除 key/value 首尾空白，拒绝空值；
        # 更新 entries 后调用 save()。
        pass

    def get(self, key: str) -> str | None:
        return self.entries.get(key)

    def render(self) -> str:
        """把全部长期记忆格式化成可注入 system prompt 的文本。"""
        # TODO: 没有记忆返回空字符串；
        # 否则返回 “长期记忆：\n- key：value” 格式。
        return ""

    def __len__(self) -> int:
        return len(self.entries)
