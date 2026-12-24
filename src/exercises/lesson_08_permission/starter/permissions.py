"""第 8 课练习起点：实现工作区路径沙箱与工具执行权限。"""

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
        # TODO: 拒绝空路径、绝对路径，以及 resolve 后不在 workspace 内的路径。
        raise NotImplementedError

    def authorize(self, tool_name: str, arguments: dict) -> Path | None:
        """返回 None 表示允许；返回 Path 表示允许并给出解析后的路径；否则抛 PermissionDenied。"""
        # TODO: 读工具自动允许；写工具调用 approver，没有 approver 或返回 False 时拒绝；
        # 记录 events；对文件工具校验路径并返回解析结果。
        raise NotImplementedError
