"""第 1 步：用一个计数器观察 Agent 循环。"""


def mock_model(count: int, target: int) -> str:
    """用一条规则模拟模型：只决定下一步，不修改状态。"""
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

        # 由 harness 执行动作，下一轮模型会看到新的 count。
        count += 1

    raise RuntimeError(f"已用完 {max_steps} 轮，尚未收到 done（count={count}）")


if __name__ == "__main__":
    result = run(target=3)
    print(f"最终结果：{result}")
