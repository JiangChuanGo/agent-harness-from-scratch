"""第 9 课练习起点：实现显式计划状态 Plan。"""


class Plan:
    """保存步骤列表及完成状态，并渲染成可注入提示的文本。"""

    def __init__(self) -> None:
        self.steps: list[dict] = []

    def set_steps(self, steps: list[str]) -> None:
        """用非空字符串列表覆盖当前计划，所有步骤初始为未完成。"""
        # TODO: 校验 steps 是非空列表且每项是非空字符串；
        # 去除首尾空白后保存为 {"text": ..., "done": False}。
        raise NotImplementedError

    def complete_step(self, index: int) -> None:
        """把从 1 开始的第 index 步标记为完成。"""
        # TODO: 校验 index 是整数、不是 bool，且在 1..len(steps) 范围内。
        raise NotImplementedError

    def render(self) -> str:
        """返回可注入 system prompt 的计划文本。"""
        # TODO: 没有计划返回空字符串；
        # 否则返回 “当前计划：\n1. [ ] 步骤\n2. [x] 已完成步骤”。
        return ""

    @property
    def completed(self) -> bool:
        return bool(self.steps) and all(step["done"] for step in self.steps)
