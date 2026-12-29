"""第 10 课：按完整调用组裁剪输入，并用结构化事实补回被裁掉的关键结果。"""
import json
from copy import deepcopy

from ..lessons.lesson_06_subagent.context import _group_messages


def measure_bytes(payload):
    """离线估算器：统计请求 JSON 的 UTF-8 字节数，单位固定为 bytes。"""
    return len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))


def fit(head, groups, tools, measure, limit, reserve):
    """在 limit 内保留固定头和最近的完整调用组，并为输出预留 reserve。"""
    if type(limit) is not int or type(reserve) is not int:
        raise ValueError("限额和预留量必须是整数")
    if not 0 <= reserve < limit:
        raise ValueError("预留量无效")
    if not callable(measure):
        raise TypeError("measure 必须是可调用对象")
    window = deepcopy(head)

    def cost(messages):
        return measure({"messages": messages, "tools": tools})

    if cost(window) + reserve > limit:
        raise ValueError("固定输入超限")
    tail = []
    for group in reversed(groups):
        if cost(window + group + tail) + reserve > limit:
            if not tail:
                raise ValueError("最新调用组超限")
            break
        tail = group + tail
    return deepcopy(window + tail), cost(window + tail)


def collect_facts(history, dropped_groups, run_id, step):
    """只从被裁掉的主任务 add 成功结果中提取结构化事实。"""
    call_names = {}
    for message in history:
        for call in message.get("tool_calls") or []:
            fn = call.get("function") or {}
            call_names[call.get("id")] = fn.get("name")
    facts = []
    for group in dropped_groups:
        for message in group:
            if message.get("role") != "tool":
                continue
            call_id = message.get("tool_call_id")
            if call_names.get(call_id) != "add":
                continue
            content = message.get("content")
            if not isinstance(content, str):
                continue
            text = content.strip()
            if not text or not text.lstrip("-").isdigit():
                continue
            try:
                value = int(text)
            except ValueError:
                continue
            facts.append({
                "call_id": call_id,
                "value": value,
                "run_id": run_id,
                "step": step,
            })
    return facts


def fact_line(fact):
    return json.dumps(fact, ensure_ascii=False, sort_keys=True)


def extract_fact(messages, call_id="sum"):
    """从注入的参考数据行中读取指定 call_id 的结构化事实。"""
    for message in reversed(messages):
        content = message.get("content")
        if not isinstance(content, str):
            continue
        for line in reversed(content.splitlines()):
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            if (isinstance(item, dict) and item.get("call_id") == call_id
                    and "value" in item):
                return item
    return None
