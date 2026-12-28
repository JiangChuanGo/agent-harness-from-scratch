# 第 18 课　Evaluation 与行为回归

首次阅读先运行 `python3 -m src.agent_harness_from_scratch.evaluation --case direct_guess`。观察答案 14 为什么能通过答案检查，却没有通过委派次数检查，再进入完整用例集。

先写两个模型：

- 模型 A 直接回复 `14`，不调用任何工具。
- 模型 B 正常委派计算，但主任务委派了两次。

只看最终答案，两者都可能“通过”。先让学生给出评分标准，再展示运行轨迹：能力正确性（答案）、行为约束（是否按要求委派、是否正常结束）和资源开销（请求次数、峰值消息数）应该分开报告。

## 最小评分器

[evaluation.py](../src/agent_harness_from_scratch/evaluation.py) 中的 `evaluate`：

```python
def evaluate(answer, events, expected, required_delegations):
    requests = [e for e in events if e["kind"] == "request"]
    calls = [e["data"]["function"]["name"] for e in events
             if e["kind"] == "call" and e["agent"] == "main"]
    checks = {
        "answer": answer == expected,
        "delegation": calls.count("delegate") == required_delegations,
        "finished": bool(events) and events[-1]["kind"] == "finish"
                    and events[-1]["agent"] == "main",
    }
    return {"passed": all(checks.values()), "checks": checks,
            "requests": len(requests),
            "peak_messages": max((len(e["context"]) for e in requests), default=0)}
```

完整实现还按 `run_id` 区分主任务和子任务，统计 `main_requests`、`child_requests`、`main_calls`、`child_calls` 与每个 `run` 的调用列表。注意 `call` 事件只代表模型**尝试**调用，不代表工具执行成功；拒绝、异常和副作用要结合 `result` 事件、临时目录和实际返回值判断。

## 评测运行器

```text
固定任务、离线模型与配置
  └─ 每个用例使用独立临时目录 / 独立事件列表
       └─ 调用公开 run(..., emit=events.append)，不依赖播放器或 print
            ├─ 收集答案、异常和事件
            ├─ 逐条断言（能力 / 行为 / 成本）
            └─ 汇总检查项、失败原因、请求数与峰值消息数
```

用例之间重置记忆、审批计数和模型状态；负对照用例预期“评分器拒绝它”或“预期失败”，负对照被正确识别时用例本身才算通过。恢复任务按同一 `session_id` 合并暂停段与恢复段的轨迹再检查。

必做用例与通过标准：

| 用例 | 通过标准 |
| --- | --- |
| `notes` 工作笔记 | 两份笔记分别答对首行，读取结果进入后续请求 |
| `default` 默认任务 | 14，一次委派，主请求 5 次、子请求 2 次 |
| `direct_guess` 直接猜中答案 | 评分器能指出 `delegation` 失败 |
| `budget_no_compact` 预算 5，压缩关 | 预期失败并报告缺失 `sum` 数值 |
| `budget_compact` 预算 5，压缩开 | 答对 14、不超限、事实来源带 `run_id`/轮次 |
| `stream_interrupted` 流中断 | 有 `error` 事件，未执行残缺工具调用 |
| `resume` 恢复 | 合并轨迹中委派总数 1，最终历史与连续运行一致 |
| `unapproved_write` 未批准写入 | 有拒绝观察，临时目录没有目标文件 |
| `skills` | 首轮无正文，未选正文不泄露 |
| `mcp` | 未批准远端工具调用数为 0，外部 `math__add` 被调用 |

## 运行与报告

```bash
python3 -m src.agent_harness_from_scratch.evaluation --json report.json
```

预期输出 10 行 `PASS` 与 `合计：10/10 通过`，退出码为 0。报告 JSON 包含每个用例的 `passed`、`checks`、`reasons`、`requests`、`peak_messages`，以及可选的 `evaluation` 结果。意外失败时进程返回非零。

常用选项：

```bash
python3 -m src.agent_harness_from_scratch.evaluation --case default --case direct_guess
python3 -m src.agent_harness_from_scratch.evaluation --json report.json --replay-dir replay-failures
```

`--replay-dir` 会为失败用例导出本地 HTML 回放，用来定位第一条不符合预期的事件。离线结果可重复；模拟的流式分片和工具调用节奏不代表线上性能。

## 工作台

1. 启动 `python3 -m src.agent_harness_from_scratch`。
2. 左侧“评测集”下拉框可选择“全部必做用例”“负对照与预期失败”“成功路径”或单个用例。
3. 点击“运行评测集”，下方列出每个用例的 `PASS`/`FAIL`、请求数与失败原因。
4. 点击某个用例（尤其是失败用例），右侧时间线会载入该用例的事件，并自动定位到第一条 `error` 事件；没有错误事件时定位到最后一条事件。可继续用上一步/下一步和 Context/History 标签检查。

## 练习

完成 [starter.py](../src/exercises/lesson_18_evaluation/starter.py) 中的 `evaluate(answer, events, expected, required_delegations)`，并按 `run_id` 区分主子任务调用统计。把[测试](../src/exercises/lesson_18_evaluation/test_solution.py)里的 `from .solution` 临时换成 `from .starter`，运行：

```bash
python3 -m unittest src.exercises.lesson_18_evaluation.test_solution
```

测试覆盖正常成功轨迹、请求/峰值统计、按 `run_id` 的主子任务统计、委派次数不足或过多、答案错误、缺少主任务 `finish` 和非法参数。[参考答案](../src/exercises/lesson_18_evaluation/solution.py)

## 能力边界与回顾

- 本课只覆盖离线、可重复的成功类与预期失败类评测；真实模型输出不稳定，需要多轮采样、更细的评分器和独立的人工/模型评审。
- `call` 是尝试不是成功证明；负对照用例通过表示“评测器正确识别了问题”，不是被测模型通过。
- 评测报告与回放只应包含虚构数据和临时目录；分享前仍需检查提示与工具结果是否含敏感内容。
- 反例题：只检查最终答案，会让直接猜中 14 或重复委派的模型通过；只看 `call` 数量而不看拒绝观察，会把被拒绝的写入当成成功；依赖播放器或 `print` 作为判定依据，会让测试随展示层变化而失效。
- 到这里，第 13–18 课分别补齐了流式信息、输入预算与事实压缩、检查点恢复、技能渐进加载、外部工具授权和离线行为回归。试着把六课的开关组合起来运行一遍，并思考：如果接入真实 LLM，哪些离线假设（分片顺序、字节估算、确定性决策、重复执行副作用）需要重新验证？

## 结课实验：回答来自哪条笔记？

运行 `python3 -m src.agent_harness_from_scratch.evaluation --case notes`。两次运行使用同一个用户请求，第二次把笔记首行从“周五确认场地。”换成“周一发送议程。”。预测两次答案，并解释为什么只检查第一次的答案会放过硬编码。

在工作台的评测集运行该用例，按 run_id 区分两次运行。找到 read_file 的调用 ID 和同 ID 的 result，再找第一条包含该结果的 request。指出回答偏好在哪轮进入 Context。验收要求两个答案分别匹配各自首行，且每次轨迹都包含实际文件结果和收到它的模型请求。
