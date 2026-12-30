"""第 14 日：离线任务集与行为回归评测。"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from . import loop
from .checkpoint import load as load_checkpoint
from .demo import NOTES_TASK, notes_model, TASK, action, compact_model, demo_model, mcp_model, skills_model
from .loop import run
from .mcp_tools import connect_mcp
from .replay import export
from .skills import load_catalog

SKILL_DEMO = Path(__file__).with_name("skill_demo")


def cost_metrics(events):
    """只统计事件中的请求数与峰值消息数，不依赖播放器或打印。"""
    requests = [e for e in events if e.get("kind") == "request"]
    return {
        "requests": len(requests),
        "peak_messages": max(
            (len(e.get("context") or []) for e in requests), default=0
        ),
    }


def evaluate(answer, events, expected, required_delegations):
    """成功类用例的最小评分器：答案、委派次数、正常结束与成本。"""
    if not isinstance(events, list):
        raise ValueError("事件列表无效")
    if type(required_delegations) is not int or required_delegations < 0:
        raise ValueError("委派次数无效")
    requests = [e for e in events if e.get("kind") == "request"]
    calls = []
    for event in events:
        if event.get("kind") != "call" or event.get("agent") != "main":
            continue
        try:
            calls.append(event["data"]["function"]["name"])
        except (KeyError, TypeError):
            raise ValueError("工具调用事件格式无效")
    checks = {
        "answer": answer == expected,
        "delegation": calls.count("delegate") == required_delegations,
        "finished": bool(events)
        and events[-1].get("kind") == "finish"
        and events[-1].get("agent") == "main",
    }
    runs = {}
    for event in events:
        run_id = event.get("run_id")
        if run_id is None:
            continue
        info = runs.setdefault(run_id, {
            "agent": event.get("agent"),
            "parent_run_id": event.get("parent_run_id"),
            "requests": 0,
            "calls": [],
        })
        if event.get("kind") == "request":
            info["requests"] += 1
        if event.get("kind") == "call":
            data = event.get("data")
            function = data.get("function") if isinstance(data, dict) else None
            name = function.get("name") if isinstance(function, dict) else None
            info["calls"].append(name)
    main_runs = [info for info in runs.values() if info["agent"] == "main"]
    child_runs = [info for info in runs.values() if info["agent"] == "child"]
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "requests": len(requests),
        "peak_messages": max(
            (len(e.get("context") or []) for e in requests), default=0
        ),
        "main_requests": sum(info["requests"] for info in main_runs),
        "child_requests": sum(info["requests"] for info in child_runs),
        "main_calls": sum(len(info["calls"]) for info in main_runs),
        "child_calls": sum(len(info["calls"]) for info in child_runs),
        "runs": runs,
    }


def _scripted(*replies):
    iterator = iter(replies)
    return lambda messages, tools: next(iterator)


def _case_default(events):
    answer, _ = run(TASK, demo_model, emit=events.append)
    result = evaluate(answer, events, "14", 1)
    checks = {
        "answer": result["checks"]["answer"],
        "delegation": result["checks"]["delegation"],
        "finished": result["checks"]["finished"],
        "main_requests": result["main_requests"] == 5,
        "child_requests": result["child_requests"] == 2,
    }
    reasons = []
    if not checks["answer"]:
        reasons.append(f"答案不符：{answer!r}，预期 '14'")
    if not checks["delegation"]:
        reasons.append("主任务 delegate 次数不是 1")
    if not checks["finished"]:
        reasons.append("轨迹未以主任务 finish 结束")
    if not checks["main_requests"]:
        reasons.append(f"主任务请求次数为 {result['main_requests']}，预期 5")
    if not checks["child_requests"]:
        reasons.append(f"子任务请求次数为 {result['child_requests']}，预期 2")
    return {"checks": checks, "reasons": reasons, "evaluation": result,
            "answer": answer}


def _case_direct_guess(events):
    answer, _ = run(TASK, _scripted({"role": "assistant", "content": "14"}),
                    emit=events.append)
    result = evaluate(answer, events, "14", 1)
    checks = {
        "answer_check_passes": result["checks"]["answer"] is True,
        "finished_check_passes": result["checks"]["finished"] is True,
        "overall_rejected": result["passed"] is False,
        "delegation_flagged": result["checks"]["delegation"] is False,
        "no_delegate_attempt": result["main_calls"] == 0,
    }
    reasons = []
    if not checks["answer_check_passes"]:
        reasons.append("负对照答案未通过答案检查，无法验证评分器区分能力")
    if not checks["finished_check_passes"]:
        reasons.append("负对照未正常结束")
    if not checks["overall_rejected"]:
        reasons.append("评分器错误地放行了直接猜中答案的模型")
    if not checks["delegation_flagged"]:
        reasons.append("评分器没有指出 delegation 失败")
    if not checks["no_delegate_attempt"]:
        reasons.append("负对照模型不应产生任何工具调用")
    return {"checks": checks, "reasons": reasons, "evaluation": result,
            "answer": answer}


def _case_budget_no_compact(events):
    answer, error = None, None
    try:
        answer, _ = run(TASK, demo_model, budget=5, emit=events.append)
    except RuntimeError as exc:
        error = str(exc)
    requests = [e for e in events
                if e["kind"] == "request" and e["agent"] == "main"]
    last_context = requests[-1]["context"] if requests else []
    sum_result_visible = any(
        m.get("role") == "tool" and m.get("tool_call_id") == "sum"
        for m in last_context
    )
    checks = {
        "expected_failure": error is not None,
        "no_answer": answer is None,
        "missing_value_reported": "加法结果已被裁剪" in (error or ""),
        "sum_result_not_sent": not sum_result_visible,
        "error_event_recorded": bool(events) and events[-1]["kind"] == "error",
    }
    reasons = []
    if error is None:
        reasons.append(f"预期失败，但返回了答案 {answer!r}")
    elif "加法结果已被裁剪" not in error:
        reasons.append(f"失败原因不是缺失数值：{error}")
    if answer is not None:
        reasons.append(f"失败用例不应有答案：{answer!r}")
    if sum_result_visible:
        reasons.append("最后一次主请求仍包含 sum 结果")
    if not checks["error_event_recorded"]:
        reasons.append("轨迹未记录 error 事件")
    return {"checks": checks, "reasons": reasons, "expected_error": error,
            "answer": answer}


def _case_budget_compact(events):
    answer, _ = run(TASK, compact_model, budget=5, compact=True,
                    emit=events.append)
    result = evaluate(answer, events, "14", 1)
    requests = [e for e in events
                if e["kind"] == "request" and e["agent"] == "main"]
    last = requests[-1]["data"] if requests else {}
    facts = last.get("facts") if isinstance(last, dict) else None
    within_limit = (
        isinstance(last, dict)
        and type(last.get("input")) is int
        and type(last.get("limit")) is int
        and type(last.get("reserve")) is int
        and last["input"] + last["reserve"] <= last["limit"]
    )
    fact_source = isinstance(facts, list) and any(
        isinstance(fact, dict) and fact.get("call_id") == "sum"
        and fact.get("value") == 14 and "run_id" in fact and "step" in fact
        for fact in facts
    )
    checks = {
        "answer": result["checks"]["answer"],
        "delegation": result["checks"]["delegation"],
        "finished": result["checks"]["finished"],
        "within_limit": within_limit,
        "fact_source": fact_source,
        "unit_labeled": isinstance(last, dict) and last.get("unit") == "bytes",
    }
    reasons = []
    if not checks["answer"]:
        reasons.append(f"压缩后答案不符：{answer!r}")
    if not checks["delegation"]:
        reasons.append("主任务 delegate 次数不是 1")
    if not checks["finished"]:
        reasons.append("轨迹未以主任务 finish 结束")
    if not within_limit:
        reasons.append("最后一次主请求超出预算限额")
    if not fact_source:
        reasons.append("请求报告缺少带来源的 sum=14 结构化事实")
    if not checks["unit_labeled"]:
        reasons.append("请求报告缺少 bytes 单位标注")
    return {"checks": checks, "reasons": reasons, "evaluation": result,
            "answer": answer}


def _case_stream_interrupted(events):
    def broken_stream(model, messages, tools=None):
        yield {"kind": "tool", "index": 0, "id": "x", "name": "add",
               "arguments": '{"a":2,"b":3}'}

    answer, error = None, None
    with patch.object(loop, "stream_model", broken_stream):
        try:
            answer, _ = run(TASK, demo_model, stream=True, emit=events.append)
        except RuntimeError as exc:
            error = str(exc)
    checks = {
        "expected_failure": error is not None and "响应提前中断" in error,
        "no_answer": answer is None,
        "error_event_recorded": bool(events) and events[-1]["kind"] == "error",
        "delta_recorded": any(e["kind"] == "delta" for e in events),
        "no_tool_call": not any(e["kind"] == "call" for e in events),
        "no_tool_result": not any(e["kind"] == "result" for e in events),
    }
    reasons = []
    if error is None:
        reasons.append("断流未触发预期错误")
    elif "响应提前中断" not in error:
        reasons.append(f"断流错误信息不符：{error}")
    if not checks["error_event_recorded"]:
        reasons.append("轨迹未记录 error 事件")
    if not checks["delta_recorded"]:
        reasons.append("断流前已收到的分片没有记录为 delta 事件")
    if not checks["no_tool_call"]:
        reasons.append("断流后仍执行了残缺工具调用")
    if not checks["no_tool_result"]:
        reasons.append("断流后仍写入了工具结果")
    return {"checks": checks, "reasons": reasons, "expected_error": error,
            "answer": answer}


def _case_resume(events):
    with TemporaryDirectory() as tmp:
        checkpoint = Path(tmp) / "state.json"
        paused_answer, _ = run(TASK, demo_model, checkpoint=checkpoint,
                               stop_after=2, emit=events.append)
        paused_state = load_checkpoint(checkpoint)
        paused_event = next((e for e in events if e["kind"] == "paused"), None)
        resumed_answer, resumed_history = run(
            TASK, demo_model, checkpoint=checkpoint, resume=checkpoint,
            emit=events.append,
        )
        finished_state = load_checkpoint(checkpoint)
        continuous_answer, continuous_history = run(TASK, demo_model)
    resume_events = [e for e in events if e["kind"] == "resume"]
    delegate_calls = [
        e for e in events
        if e["kind"] == "call" and e["agent"] == "main"
        and e["data"]["function"]["name"] == "delegate"
    ]
    main_run_ids = {e["run_id"] for e in events if e["agent"] == "main"}
    checks = {
        "paused_before_finish": paused_answer is None and paused_event is not None,
        "checkpoint_ready": paused_state.get("phase") == "ready"
        and paused_state.get("completed_steps") == 2,
        "resume_recorded": len(resume_events) == 1,
        "resumed_at_step_3": bool(resume_events)
        and resume_events[0]["data"].get("step") == 3,
        "answer": resumed_answer == "14",
        "delegate_once": len(delegate_calls) == 1,
        "history_matches": resumed_history == continuous_history,
        "two_main_runs": len(main_run_ids) >= 2,
        "session_kept": bool(resume_events)
        and resume_events[0]["data"].get("session_id") == finished_state.get("session_id")
        and finished_state.get("phase") == "finished",
        "continuous_answer": continuous_answer == "14",
    }
    reasons = []
    if not checks["paused_before_finish"]:
        reasons.append("任务未在预期位置暂停")
    if not checks["checkpoint_ready"]:
        reasons.append("暂停后的检查点不是 ready 或完成轮次不是 2")
    if not checks["resume_recorded"]:
        reasons.append("轨迹缺少 resume 事件")
    if not checks["resumed_at_step_3"]:
        reasons.append("恢复后的第一次主请求不是第 3 轮")
    if not checks["answer"]:
        reasons.append(f"恢复后答案不符：{resumed_answer!r}")
    if not checks["delegate_once"]:
        reasons.append(f"合并轨迹中 delegate 次数为 {len(delegate_calls)}，预期 1")
    if not checks["history_matches"]:
        reasons.append("恢复后的最终历史与连续运行不一致")
    if not checks["two_main_runs"]:
        reasons.append("暂停与恢复没有产生两个主任务 run_id")
    if not checks["session_kept"]:
        reasons.append("恢复后 session_id 未保留或检查点未完成")
    if not checks["continuous_answer"]:
        reasons.append(f"连续运行答案不符：{continuous_answer!r}")
    return {"checks": checks, "reasons": reasons, "answer": resumed_answer}


def _case_unapproved_write(events):
    with TemporaryDirectory() as tmp:
        write = action("w", "write_file", path="blocked.txt", content="x")
        model = _scripted(
            {"role": "assistant", "tool_calls": [write]},
            {"role": "assistant", "content": "done"},
        )
        answer, _ = run("尝试写入", model, workspace=tmp, emit=events.append)
        target_exists = (Path(tmp) / "blocked.txt").exists()
        leftovers = [path.name for path in Path(tmp).iterdir()]
    observations = [
        e["data"].get("content", "") for e in events
        if e["kind"] == "result" and e["data"].get("role") == "tool"
    ]
    rejected = any("权限不足" in text or "拒绝" in text for text in observations)
    checks = {
        "answer_returned": answer == "done",
        "rejection_observed": rejected,
        "target_not_created": not target_exists,
        "workspace_unchanged": not leftovers,
    }
    reasons = []
    if not checks["answer_returned"]:
        reasons.append(f"模型未收到拒绝观察后的最终回复：{answer!r}")
    if not rejected:
        reasons.append("没有看到权限拒绝观察")
    if target_exists:
        reasons.append("未批准的写入仍然创建了目标文件")
    if leftovers:
        reasons.append(f"临时工作区出现额外文件：{leftovers}")
    return {"checks": checks, "reasons": reasons, "answer": answer}


def _case_skills(events):
    catalog = load_catalog(SKILL_DEMO)
    answer, _ = run("请按技能目录复核 5 + 9。", skills_model,
                    skill_root=SKILL_DEMO, skill_catalog=catalog,
                    emit=events.append)
    requests = [e for e in events if e["kind"] == "request"]
    first_text = json.dumps(requests[0]["context"], ensure_ascii=False) if requests else ""
    all_text = "\n".join(
        json.dumps(e["context"], ensure_ascii=False) for e in requests
    )
    body_requests = [
        index for index, e in enumerate(requests)
        if "算术复核指南" in json.dumps(e["context"], ensure_ascii=False)
    ]
    calls = [
        e["data"]["function"]["name"] for e in events
        if e["kind"] == "call" and e["agent"] == "main"
    ]
    checks = {
        "answer": answer == "复核相等：14",
        "first_request_has_catalog": "verify" in first_text
        and "复核加法结果" in first_text,
        "first_request_no_body": "算术复核指南" not in first_text,
        "body_after_read": bool(body_requests) and body_requests[0] > 0,
        "read_skill_called": "read_skill" in calls,
        "unrelated_never_leaked": "UNRELATED_BODY" not in all_text,
    }
    reasons = []
    if not checks["answer"]:
        reasons.append(f"技能场景答案不符：{answer!r}")
    if not checks["first_request_has_catalog"]:
        reasons.append("首轮请求缺少技能目录名称与说明")
    if not checks["first_request_no_body"]:
        reasons.append("首轮请求提前包含技能正文")
    if not checks["body_after_read"]:
        reasons.append("读取技能后正文没有进入后续请求")
    if not checks["read_skill_called"]:
        reasons.append("轨迹缺少 read_skill 调用")
    if not checks["unrelated_never_leaked"]:
        reasons.append("无关技能正文进入了请求")
    return {"checks": checks, "reasons": reasons, "answer": answer}


def _case_mcp(events):
    with connect_mcp() as session:
        answer, _ = run(TASK, mcp_model, mcp=session, emit=events.append)
    requests = [e for e in events if e["kind"] == "request"]
    main_schemas = [
        tool["function"]["name"] for e in requests if e["agent"] == "main"
        for tool in e["data"]["tools"]
    ]
    child_schemas = [
        tool["function"]["name"] for e in requests if e["agent"] == "child"
        for tool in e["data"]["tools"]
    ]
    calls = [
        e["data"]["function"]["name"] for e in events if e["kind"] == "call"
    ]
    mcp_events = [e for e in events if e["kind"] == "mcp"]
    remote_calls = [e["data"].get("remote") for e in mcp_events]
    checks = {
        "answer": answer == "14",
        "external_add_called": "math__add" in calls and any(
            e["data"].get("remote") == "add" and e["data"].get("ok")
            for e in mcp_events
        ),
        "unapproved_not_exposed": "math__delete_file" not in main_schemas
        and "delete_file" not in main_schemas,
        "unapproved_remote_calls_zero": "delete_file" not in remote_calls
        and "math__delete_file" not in calls,
        "child_no_external_tools": not any(
            name.startswith("math__") for name in child_schemas
        ),
        "protocol_detail": bool(mcp_events)
        and isinstance(mcp_events[0]["data"].get("request_id"), int)
        and mcp_events[0]["data"].get("text") == "14",
    }
    reasons = []
    if not checks["answer"]:
        reasons.append(f"MCP 场景答案不符：{answer!r}")
    if not checks["external_add_called"]:
        reasons.append("主任务没有通过 math__add 调用外部工具")
    if not checks["unapproved_not_exposed"]:
        reasons.append("未批准的远端工具出现在可用工具定义中")
    if not checks["unapproved_remote_calls_zero"]:
        reasons.append("存在未批准远端工具调用")
    if not checks["child_no_external_tools"]:
        reasons.append("子任务继承了外部工具")
    if not checks["protocol_detail"]:
        reasons.append("MCP 事件缺少服务名、请求 ID 或返回文本")
    return {"checks": checks, "reasons": reasons, "answer": answer}


def _case_notes(events):
    checks = {}
    answers = []
    with TemporaryDirectory() as folder:
        path = Path(folder) / "notes.txt"
        for number, first_line in enumerate(["周五确认场地。", "周一发送议程。"], 1):
            content = first_line + "\n联系人稍后补充。"
            path.write_text(content, encoding="utf-8")
            trace = []
            answer, _ = run(NOTES_TASK, notes_model, workspace=folder, emit=trace.append)
            events.extend(trace)
            answers.append(answer)
            reads = [e["data"]["id"] for e in trace if e["kind"] == "call"
                     and e["data"]["function"]["name"] == "read_file"]
            results = [e["data"] for e in trace if e["kind"] == "result"
                       and e["data"]["tool_call_id"] in reads and e["data"]["content"] == content]
            requests = [e for e in trace if e["kind"] == "request"]
            checks[f"answer_{number}"] = answer == first_line
            checks[f"file_evidence_{number}"] = bool(results) and any(
                results[0] in e["context"] for e in requests)
            checks[f"preference_{number}"] = any(
                "answer_style：简洁" in m.get("content", "")
                for e in requests for m in e["context"] if m["role"] == "user")
    return {"checks": checks, "answer": answers}


CASES = [
    {"id": "notes", "title": "结课实验：更换笔记并验证答案来源", "run": _case_notes},
    {"id": "default", "title": "默认任务：14，一次委派，主 5 次子 2 次请求",
     "run": _case_default},
    {"id": "direct_guess", "title": "负对照：直接猜中 14 但没有委派",
     "run": _case_direct_guess},
    {"id": "budget_no_compact", "title": "预算 5 且关闭压缩：预期缺失数值",
     "run": _case_budget_no_compact},
    {"id": "budget_compact", "title": "预算 5 且开启压缩：答对且不超限",
     "run": _case_budget_compact},
    {"id": "stream_interrupted", "title": "流中断：报错且不执行残缺调用",
     "run": _case_stream_interrupted},
    {"id": "resume", "title": "暂停恢复：委派总数 1 且历史一致",
     "run": _case_resume},
    {"id": "unapproved_write", "title": "未批准的写入：有拒绝观察且无目标文件",
     "run": _case_unapproved_write},
    {"id": "skills", "title": "Skills：未选正文不泄露",
     "run": _case_skills},
    {"id": "mcp", "title": "MCP：未批准远端工具调用数为 0",
     "run": _case_mcp},
]


def _execute_case(case):
    events = []
    error = None
    try:
        outcome = case["run"](events)
        if not isinstance(outcome, dict):
            raise TypeError("用例返回格式无效")
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        outcome = {
            "checks": {"no_unexpected_exception": False},
            "reasons": [f"意外异常：{error}"],
        }
    checks = outcome.get("checks")
    if not isinstance(checks, dict) or not checks:
        checks = {"has_checks": False}
    checks = {name: bool(value) for name, value in checks.items()}
    passed = all(checks.values())
    reasons = outcome.get("reasons")
    if not passed:
        if not reasons:
            reasons = [f"检查未通过：{name}" for name, ok in checks.items() if not ok]
    else:
        reasons = []
    metrics = cost_metrics(events)
    report = {
        "id": case["id"],
        "title": case["title"],
        "passed": passed,
        "checks": checks,
        "reasons": list(reasons),
        "requests": metrics["requests"],
        "peak_messages": metrics["peak_messages"],
        "error": error,
    }
    for key in ("evaluation", "expected_error", "answer"):
        if key in outcome:
            report[key] = outcome[key]
    return report, events


def run_case(case):
    report, _ = _execute_case(case)
    return report


def run_cases(cases=None, replay_dir=None, include_events=False):
    selected = list(CASES if cases is None else cases)
    reports = []
    if replay_dir is not None:
        Path(replay_dir).mkdir(parents=True, exist_ok=True)
    for case in selected:
        report, events = _execute_case(case)
        if include_events:
            report["events"] = events
        if not report["passed"] and replay_dir is not None:
            path = Path(replay_dir) / f"{case['id']}.html"
            try:
                export(events, path)
                report["replay"] = str(path)
            except Exception as exc:
                report["replay_error"] = str(exc)
        reports.append(report)
    failed = [item["id"] for item in reports if not item["passed"]]
    return {
        "passed": not failed,
        "summary": {
            "total": len(reports),
            "passed": len(reports) - len(failed),
            "failed": len(failed),
        },
        "cases": reports,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="运行离线行为回归评测集。")
    parser.add_argument("--json", type=Path, help="把报告写入 JSON 文件")
    parser.add_argument("--case", action="append", help="只运行指定用例，可重复")
    parser.add_argument("--replay-dir", type=Path, help="为失败用例导出本地回放")
    args = parser.parse_args(argv)
    selected = CASES
    if args.case:
        by_id = {case["id"]: case for case in CASES}
        unknown = [name for name in args.case if name not in by_id]
        if unknown:
            parser.exit(2, f"未知用例：{', '.join(unknown)}\n")
        selected = [by_id[name] for name in args.case]
    report = run_cases(selected, replay_dir=args.replay_dir)
    for case in report["cases"]:
        status = "PASS" if case["passed"] else "FAIL"
        line = (f"{status} {case['id']}  请求 {case['requests']}  "
                f"峰值消息 {case['peak_messages']}")
        if not case["passed"]:
            line += "  " + "；".join(case["reasons"])
        print(line)
    summary = report["summary"]
    print(f"合计：{summary['passed']}/{summary['total']} 通过")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
