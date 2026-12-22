"""第 2 课练习参考答案：增加 add_two，并按剩余距离选择工具。"""

from collections.abc import Callable


def add_one(count: int, amount: int = 1) -> int:
    """返回计数增加 amount 后的值。"""
    return count + amount


def add_two(count: int) -> int:
    """返回计数增加 2 后的值。"""
    return add_one(count, 2)


TOOLS: dict[str, Callable[..., int]] = {
    "add_one": add_one,
    "add_two": add_two,
}
