"""第 9 课：显式计划状态。"""


class Plan:
    """保存步骤列表及完成状态，并渲染成可注入提示的文本。"""

    def __init__(self) -> None:
        self.steps: list[dict] = []

    def set_steps(self, steps: list[str]) -> None:
        if not isinstance(steps, list) or not steps:
            raise ValueError("计划至少需要包含一个步骤")
        cleaned = []
        for step in steps:
            if not isinstance(step, str) or not step.strip():
                raise ValueError("计划步骤必须是非空字符串")
            cleaned.append(step.strip())
        self.steps = [{"text": step, "done": False} for step in cleaned]

    def complete_step(self, index: int) -> None:
        if (
            not isinstance(index, int)
            or isinstance(index, bool)
            or not 1 <= index <= len(self.steps)
        ):
            raise ValueError(f"步骤编号超出范围：{index}")
        self.steps[index - 1]["done"] = True

    def render(self) -> str:
        if not self.steps:
            return ""
        lines = ["当前计划："]
        for number, step in enumerate(self.steps, 1):
            mark = "x" if step["done"] else " "
            lines.append(f"{number}. [{mark}] {step['text']}")
        return "\n".join(lines)

    @property
    def completed(self) -> bool:
        return bool(self.steps) and all(step["done"] for step in self.steps)
