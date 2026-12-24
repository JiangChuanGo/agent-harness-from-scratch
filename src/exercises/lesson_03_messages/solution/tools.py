"""第 3 课练习参考答案：计数器工具。"""

from collections.abc import Callable


def add_one(count: int, amount: int = 1) -> int:
    """返回计数增加 amount 后的值。"""
    return count + amount


TOOLS: dict[str, Callable[..., int]] = {
    "add_one": add_one,
}
