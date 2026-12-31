"""第 4 日：工作区文件工具及其 OpenAI schema。"""

from pathlib import Path


def list_files(workspace: Path) -> str:
    names = sorted(path.name for path in workspace.iterdir() if path.is_file())
    return "\n".join(names) if names else "(空)"


def read_file(path: Path) -> str:
    if not path.exists():
        raise ValueError(f"文件不存在：{path.name}")
    return path.read_text(encoding="utf-8")


def write_file(path: Path, content: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return f"已写入 {path.name}（{len(content)} 字符）"


def delete_file(path: Path) -> str:
    if not path.exists():
        raise ValueError(f"文件不存在：{path.name}")
    path.unlink()
    return f"已删除 {path.name}"


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "列出工作区根目录下的文件名。",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "读取工作区内的文本文件。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "工作区内的文件路径，支持相对路径和绝对路径。"}
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": "在工作区内创建或覆盖文本文件。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "工作区内的文件路径，支持相对路径和绝对路径。"},
                    "content": {"type": "string", "description": "要写入的文本内容。"},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_file",
            "description": "删除工作区内的文件。",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "工作区内的文件路径，支持相对路径和绝对路径。"}
                },
                "required": ["path"],
            },
        },
    },
]
