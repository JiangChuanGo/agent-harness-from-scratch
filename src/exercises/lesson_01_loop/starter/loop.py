"""第 1 课练习起点：让模型在计数为 2 时提前返回 done。"""


def mock_model(count: int, target: int) -> str:
    # TODO: 当 count >= 2 时返回 "done"，否则返回 "add_one"。
    return "add_one" if count < target else "done"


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
