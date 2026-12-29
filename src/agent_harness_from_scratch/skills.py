"""第 12 课：本地技能目录与按需读取指南正文。"""
import json
from pathlib import Path

SKILL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "read_skill",
        "description": "按名称读取技能目录中的操作指南正文。",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "技能名称，例如 verify。"}
            },
            "required": ["name"],
        },
    },
}


def load_catalog(root):
    path = Path(root) / "catalog.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"技能目录不存在：{path}") from exc
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取技能目录：{exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("技能目录必须是 JSON 对象")
    for name, item in data.items():
        if (not isinstance(name, str) or not isinstance(item, dict)
                or not isinstance(item.get("description"), str)
                or not isinstance(item.get("file"), str)):
            raise ValueError(f"技能目录项无效：{name}")
    return data


def render_catalog(catalog):
    if not catalog:
        return ""
    lines = ["可用技能目录（仅名称与说明，正文需调用 read_skill）："]
    for name, item in catalog.items():
        lines.append(f"- {name}：{item['description']}")
    return "\n".join(lines)


def read_skill(root, catalog, name, max_bytes=4096):
    if not isinstance(name, str) or name not in catalog:
        raise ValueError("未知技能")
    item = catalog[name]
    if not isinstance(item, dict) or not isinstance(item.get("file"), str):
        raise ValueError("技能目录项无效")
    try:
        root = Path(root).resolve(strict=True)
    except OSError as exc:
        raise ValueError("技能目录不存在") from exc
    relative = Path(item["file"])
    if relative.is_absolute():
        raise ValueError("必须使用相对路径")
    try:
        path = (root / relative).resolve(strict=True)
    except OSError as exc:
        raise ValueError("技能路径无效") from exc
    if not path.is_relative_to(root) or not path.is_file() or path.suffix != ".md":
        raise ValueError("技能路径无效")
    with path.open("rb") as stream:
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("技能正文过长")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("技能正文不是合法 UTF-8") from exc
