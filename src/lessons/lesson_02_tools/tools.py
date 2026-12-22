"""第 2 步：把可执行动作定义成工具，并登记到注册表。"""

from collections.abc import Callable


def add_one(count: int, amount: int = 1) -> int:
    """返回计数增加 amount 后的值。"""
    return count + amount


TOOLS: dict[str, Callable[..., int]] = {
    "add_one": add_one,
}
