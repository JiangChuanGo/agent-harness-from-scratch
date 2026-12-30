"""离线模型只决定动作，计算与状态更新均由 harness 执行。"""
import json

from .context_budget import extract_fact

TASK = "请记住我喜欢简洁回答。先列计划，委派计算 2 + 3，再加 9。"


def action(call_id, name, **args):
    return {"id": call_id, "type": "function", "function": {
        "name": name, "arguments": json.dumps(args, ensure_ascii=False)}}


def demo_model(messages, tools):
    last = messages[-1]
    key = last.get("tool_call_id")
    if len(tools) == 1:
        if key:
            return {"role": "assistant", "content": last["content"]}
        calls = [action("sub", "add", a=2, b=3)]
    elif key is None:
        calls = [action("pref", "remember", key="answer_style", value="简洁"),
                 action("plan", "set_plan", steps=["委派计算", "加上 9"])]
    elif key == "plan":
        calls = [action("part", "delegate", task="计算 2 + 3")]
    elif key == "part":
        calls = [action("check", "complete_step", index=1),
                 action("sum", "add", a=int(last["content"]), b=9)]
    elif key == "sum":
        calls = [action("done", "complete_step", index=2)]
    else:
        total = next((m for m in messages if m.get("tool_call_id") == "sum"), None)
        if total is None:
            raise RuntimeError("加法结果已被裁剪，请将 budget 调至至少 7")
        return {"role": "assistant", "content": total["content"]}
    return {"role": "assistant", "content": None, "tool_calls": calls}


NOTES_TASK = "请记住我喜欢简洁回答，读 notes.txt，用第一行告诉我下一步做什么。"


def notes_model(messages, tools):
    """固定的读文件实验；最终答案来自工具实际返回的文本。"""
    last = messages[-1]
    if last["role"] == "user":
        calls = [action("pref", "remember", key="answer_style", value="简洁")]
    elif last.get("tool_call_id") == "pref":
        calls = [action("notes", "read_file", path="notes.txt")]
    else:
        lines = last["content"].splitlines()
        return {"role": "assistant", "content": lines[0] if lines else "笔记为空"}
    return {"role": "assistant", "tool_calls": calls}


def compact_model(messages, tools):
    """第 10 日实验模型：sum 结果被裁掉时读取参考数据中的结构化事实。"""
    try:
        return demo_model(messages, tools)
    except RuntimeError as exc:
        if "加法结果已被裁剪" not in str(exc):
            raise
        fact = extract_fact(messages, "sum")
        if fact is None:
            raise
        value = fact.get("value")
        if type(value) is not int:
            raise RuntimeError("结构化事实的 value 必须是整数") from exc
        return {"role": "assistant", "content": str(value)}


def mcp_model(messages, tools):
    """第 13 日离线模型：主任务最后一步改用外部 math__add，子任务仍用内置 add。"""
    last = messages[-1]
    key = last.get("tool_call_id")
    if len(tools) == 1:
        if key:
            return {"role": "assistant", "content": last["content"]}
        calls = [action("sub", "add", a=2, b=3)]
    elif key is None:
        calls = [action("pref", "remember", key="answer_style", value="简洁"),
                 action("plan", "set_plan", steps=["委派计算", "加上 9"])]
    elif key == "plan":
        calls = [action("part", "delegate", task="计算 2 + 3")]
    elif key == "part":
        calls = [action("check", "complete_step", index=1),
                 action("sum", "math__add", a=int(last["content"]), b=9)]
    elif key == "sum":
        calls = [action("done", "complete_step", index=2)]
    else:
        total = next((m for m in messages if m.get("tool_call_id") == "sum"), None)
        if total is None:
            raise RuntimeError("外部工具结果已被裁剪，请将 budget 调至至少 7")
        return {"role": "assistant", "content": total["content"]}
    return {"role": "assistant", "content": None, "tool_calls": calls}


def skills_model(messages, tools):
    """第 12 日离线模型：先按目录读取 verify 指南，再交换加数复核。"""
    last = messages[-1]
    if last.get("role") == "user":
        return {"role": "assistant", "tool_calls": [{
            "id": "guide", "type": "function",
            "function": {
                "name": "read_skill",
                "arguments": json.dumps({"name": "verify"}, ensure_ascii=False),
            },
        }]}
    key = last.get("tool_call_id")
    if key == "guide":
        return {"role": "assistant", "tool_calls": [
            action("left", "add", a=5, b=9),
            action("right", "add", a=9, b=5),
        ]}
    if key in ("left", "right"):
        results = {message.get("tool_call_id"): message.get("content")
                   for message in messages if message.get("role") == "tool"}
        left, right = results.get("left"), results.get("right")
        if left is None or right is None:
            raise RuntimeError("加法结果已被裁剪，请增大 budget")
        if left != right:
            raise RuntimeError(f"复核失败：{left} != {right}")
        return {"role": "assistant", "content": f"复核相等：{left}"}
    return {"role": "assistant", "content": "无法继续"}
