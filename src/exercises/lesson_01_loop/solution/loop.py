"""第 1 课练习参考答案：模型在计数为 2 时提前返回 done。"""


def mock_model(count: int, target: int) -> str:
    """在计数达到 2 时宣布完成，用来观察模型判断与目标是否一致。"""
    return "done" if count >= 2 else "add_one"


def run(target: int, max_steps: int = 10) -> int:
    count = 0
    for step in range(1, max_steps + 1):
        action = mock_model(count, target)
        print(f"第 {step} 轮：count={count} → {action}")

        if action == "done":
            return count
        if action != "add_one":
            raise ValueError(f"未知动作：{action}")

        count += 1

    raise RuntimeError(f"已用完 {max_steps} 轮，尚未收到 done（count={count}）")


if __name__ == "__main__":
    result = run(target=3)
    print(f"最终结果：{result}")
