"""第 15 课：Session 检查点的原子保存、校验与下一步计算。"""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

VERSION = 1


def save(path, state):
    """先写同目录临时文件再原子替换，避免留下半份 JSON。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as out:
            tmp = Path(out.name)
            out.write(json.dumps(state, ensure_ascii=False).encode("utf-8"))
            out.flush()
            os.fsync(out.fileno())
        tmp.replace(path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def load(path):
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"检查点不存在：{path}") from exc
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取检查点：{exc}") from exc
    return data


def next_step(state, max_steps):
    if not isinstance(state, dict):
        raise ValueError("检查点格式无效")
    if state.get("version") != VERSION or state.get("phase") != "ready":
        raise ValueError("检查点不能自动恢复")
    step = state.get("completed_steps")
    if type(step) is not int or not 0 <= step < max_steps:
        raise ValueError("轮次错误或预算耗尽")
    return step + 1


def validate_history(history):
    """检查头两条消息，以及每组工具调用与结果 ID 是否完整配对。"""
    if not isinstance(history, list) or len(history) < 2:
        raise ValueError("检查点历史格式无效")
    if not all(isinstance(message, dict) for message in history):
        raise ValueError("检查点历史格式无效")
    if history[0].get("role") != "system" or history[1].get("role") != "user":
        raise ValueError("检查点头两条消息必须是 system 和 user")
    index = 2
    while index < len(history):
        message = history[index]
        role = message.get("role")
        if role == "tool":
            raise ValueError("检查点存在没有对应调用的工具结果")
        if role == "assistant" and message.get("tool_calls"):
            calls = message["tool_calls"]
            if not isinstance(calls, list) or not calls:
                raise ValueError("检查点工具调用格式无效")
            ids = [call.get("id") if isinstance(call, dict) else None for call in calls]
            if (any(not isinstance(item, str) or not item for item in ids)
                    or len(set(ids)) != len(ids)):
                raise ValueError("检查点工具调用 ID 无效")
            results = []
            index += 1
            while index < len(history) and history[index].get("role") == "tool":
                results.append(history[index].get("tool_call_id"))
                index += 1
            if results != ids:
                raise ValueError("检查点工具结果不完整")
            continue
        index += 1


def validate_state(state, *, max_steps=None, budget=None, memory_entries=None):
    """校验检查点结构、配置和状态，返回下一轮编号。"""
    if not isinstance(state, dict):
        raise ValueError("检查点格式无效")
    if state.get("version") != VERSION:
        raise ValueError("检查点版本不支持")
    if state.get("phase") == "executing":
        raise ValueError("检查点处于 executing 状态，不能自动恢复，请人工核对")
    if state.get("phase") == "finished":
        raise ValueError("检查点已完成，不能自动恢复")
    session_id = state.get("session_id")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("检查点缺少 session_id")
    saved_max = state.get("max_steps")
    if type(saved_max) is not int or saved_max < 1:
        raise ValueError("检查点 max_steps 无效")
    if max_steps is not None and saved_max != max_steps:
        raise ValueError("检查点配置与当前运行不一致：max_steps")
    if budget is not None and state.get("budget") != budget:
        raise ValueError("检查点配置与当前运行不一致：budget")
    validate_history(state.get("history"))
    plan_steps = state.get("plan_steps")
    if not isinstance(plan_steps, list):
        raise ValueError("检查点计划格式无效")
    for item in plan_steps:
        if (not isinstance(item, dict) or not isinstance(item.get("text"), str)
                or type(item.get("done")) is not bool):
            raise ValueError("检查点计划格式无效")
    entries = state.get("memory_entries")
    if not isinstance(entries, dict) or not all(
            isinstance(key, str) and isinstance(value, str)
            for key, value in entries.items()):
        raise ValueError("检查点记忆格式无效")
    if memory_entries is not None and entries != memory_entries:
        raise ValueError("外部持久记忆与检查点不一致")
    return next_step(state, saved_max)
