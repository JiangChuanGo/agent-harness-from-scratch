"""第 16 课练习参考答案：带边界校验的技能正文读取。"""
from pathlib import Path


def read_skill(root, catalog, name, max_bytes=4096):
    """按名称读取技能目录中的指南正文，拒绝未知名称、越界路径和超长文件。"""
    if not isinstance(name, str) or name not in catalog:
        raise ValueError("未知技能")
    item = catalog[name]
    if not isinstance(item, dict) or not isinstance(item.get("file"), str):
        raise ValueError("技能目录项无效")
    root = Path(root).resolve(strict=True)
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
