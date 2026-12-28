"""第 18 课练习参考答案：最小评分器与按 run_id 分类的统计。"""


def evaluate(answer, events, expected, required_delegations):
    """检查答案、委派次数、正常结束，并按 run_id 区分主子任务统计。"""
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
