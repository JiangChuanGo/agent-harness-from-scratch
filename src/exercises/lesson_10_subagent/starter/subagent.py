"""第 10 课练习起点：实现隔离上下文的子 Agent。"""

from .client import call_model
from .context import build_context
from .tools import CHILD_TOOL_SCHEMAS, add, parse_arguments

SUBAGENT_SYSTEM_PROMPT = (
    "你是一个子 Agent，只负责完成委派给你的子任务。"
    "你可以使用 add 工具计算两个整数的和。完成后直接回复结果，不要调用 delegate。"
)


def run_subagent(task: str, max_steps: int = 5, max_context_messages: int = 4) -> str:
    """用全新的消息上下文运行子 Agent，只返回最终文本结果。"""
    # TODO:
    # 1. 创建独立 messages = [system, user(task)]，不要复用父 Agent 的历史；
    # 2. 每轮调用 call_model(context, tools=CHILD_TOOL_SCHEMAS)；
    # 3. 只支持 add 工具，参数或工具错误以 “错误：...” 作为 tool 消息回传；
    # 4. 没有 tool_calls 时返回 assistant 的 content；
    # 5. 用完 max_steps 仍无最终回复时抛出 RuntimeError。
    raise NotImplementedError
