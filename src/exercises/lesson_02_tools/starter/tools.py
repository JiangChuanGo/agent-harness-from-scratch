"""第 2 课练习起点：在注册表中增加 add_two 工具。"""

from collections.abc import Callable


def add_one(count: int, amount: int = 1) -> int:
    """返回计数增加 amount 后的值。"""
    return count + amount


# TODO: 新增 add_two(count: int) -> int，并登记到 TOOLS。
TOOLS: dict[str, Callable[..., int]] = {
    "add_one": add_one,
}
