"""第 8 课：工作区路径沙箱与工具执行权限。"""

from collections.abc import Callable
from pathlib import Path

READ_TOOLS = {"list_files", "read_file"}
WRITE_TOOLS = {"write_file", "delete_file"}
PATH_TOOLS = {"read_file", "write_file", "delete_file"}


class PermissionDenied(Exception):
    """工具调用被权限策略拒绝。"""


class PermissionManager:
    """按工具风险级别审批，并把文件操作限制在工作区内。"""

    def __init__(
        self,
        workspace: str | Path,
        approver: Callable[[str, dict], bool] | None = None,
    ) -> None:
        self.workspace = Path(workspace).resolve()
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.approver = approver
        self.events: list[dict] = []

    def resolve_path(self, raw_path: str) -> Path:
        """把相对路径解析到工作区内；绝对路径和越界路径一律拒绝。"""
        if not isinstance(raw_path, str) or not raw_path.strip():
            raise PermissionDenied("路径不能为空")

        candidate = Path(raw_path)
        if candidate.is_absolute():
            raise PermissionDenied(f"不允许使用绝对路径：{raw_path}")

        resolved = (self.workspace / candidate).resolve()
        try:
            resolved.relative_to(self.workspace)
        except ValueError as exc:
            raise PermissionDenied(f"路径越出工作区：{raw_path}") from exc
        return resolved

    def authorize(self, tool_name: str, arguments: dict) -> Path | None:
        """返回 None 表示允许；返回 Path 表示允许并给出解析后的路径；否则抛 PermissionDenied。"""
        decision = "deny"
        if tool_name in READ_TOOLS:
            decision = "allow"
        elif tool_name in WRITE_TOOLS:
            if self.approver is not None and self.approver(tool_name, arguments):
                decision = "allow"

        resolved: Path | None = None
        if decision == "allow" and tool_name in PATH_TOOLS:
            try:
                resolved = self.resolve_path(arguments.get("path", ""))
            except PermissionDenied:
                self.events.append(
                    {"tool": tool_name, "arguments": arguments, "decision": "deny"}
                )
                raise

        self.events.append(
            {"tool": tool_name, "arguments": arguments, "decision": decision}
        )
        if decision != "allow":
            raise PermissionDenied(f"权限不足：{tool_name}({arguments})")
        return resolved
