"""第 2 课练习参考答案：模型选择工具，harness 查找并执行。"""

from .tools import TOOLS


def mock_model(count: int, target: int) -> dict:
    """模拟模型：根据剩余距离选择 add_two、add_one 或 done。"""
    remaining = target - count
    if remaining >= 2:
        return {"tool": "add_two", "arguments": {}}
    if remaining == 1:
        return {"tool": "add_one", "arguments": {"amount": 1}}
    return {"tool": "done", "arguments": {}}


def execute_tool(name: str, count: int, arguments: dict[str, int]) -> int:
    """按名字查找工具，校验并执行，返回新的计数。"""
    tool = TOOLS.get(name)
    if tool is None:
        raise ValueError(f"未知工具：{name}")
    try:
        return tool(count, **arguments)
    except TypeError as exc:
        raise ValueError(f"工具 {name} 的参数不合法：{arguments}") from exc


def run(target: int, max_steps: int = 10) -> int:
    count = 0
    for step in range(1, max_steps + 1):
        action = mock_model(count, target)
        name = action["tool"]
        arguments = action["arguments"]
        print(f"第 {step} 轮：count={count} → {name}({arguments})")

        if name == "done":
            return count

        count = execute_tool(name, count, arguments)

    raise RuntimeError(f"已用完 {max_steps} 轮，尚未收到 done（count={count}）")


if __name__ == "__main__":
    result = run(target=3)
    print(f"最终结果：{result}")
