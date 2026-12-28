# agent harness from scratch 第 13–18 课编写大纲

> 状态：第 13–18 课已按本大纲完成，对应文档为 `doc/13-streaming.md` 至 `doc/18-evaluation.md`，实现、练习与集成测试均已落地。本文件保留为设计与验收约定。

这份文档交给续写课程的作者。第 1–12 课是已有基线，以下六课是拟议设计。代码块给出可独立验证的核心算法，完整的协议适配、界面和教学练习由各课补齐。不要把大纲中的接口描述成仓库已有功能。

## 一、贯穿六课的实验

第 7 课起用户可以提自然语言任务，第 11 课已提供笔记和算术两个离线场景。续写时用 `python3 -m src.agent_harness_from_scratch --notes --html replay-notes.html` 并行观察日常任务：第 13 课逐片显示笔记答复，第 14 课改变笔记长度，第 15 课在保存偏好后恢复，第 16 课按需读取笔记整理指南，第 17 课通过受控的外部工具读取样例笔记，第 18 课替换笔记首行并检查答案随之变化。

算术场景用于比较不同实现的行为。沿用 [demo.py](../src/agent_harness_from_scratch/demo.py) 的任务“记住简洁偏好，列计划，委派计算 2 + 3，再加 9”。先运行以下基线。

```bash
python3 -m unittest discover
python3 -m src.agent_harness_from_scratch --html replay.html
python3 -m src.agent_harness_from_scratch --budget 5 --html replay-small.html
```

默认答案为 14。最后一条命令预期失败，主任务最后一次请求看得见计划完成，看不见 `sum` 的结果。读完[第 11 课](11-harness.md)和[第 12 课](12-replay.md)，再按下表推进。

| 课 | 先让学生预测 | 本课交付的能力 | 与下一课的关系 |
| --- | --- | --- | --- |
| [13](#lesson13) | 收到半个参数时能否执行工具 | 合并流式消息，实时展示事件 | 可以逐轮检查实际发送的输入 |
| [14](#lesson14) | 同样 5 条消息，何时仍会超限 | 输入预算与可追溯的事实压缩 | 明确哪些状态需要保存 |
| [15](#lesson15) | 中断后会不会再次执行委派 | 安全边界保存与恢复 | 把任务状态和外部资源分开 |
| [16](#lesson16) | 十份操作指南都要放进首轮吗 | 目录发现与按需读取 | 形成外部能力的加载边界 |
| [17](#lesson17) | 外部服务声明了工具，谁允许调用 | MCP 工具适配与本地授权 | 有多条可比较的执行路径 |
| [18](#lesson18) | 两个系统都答对 14，哪个违反了约束 | 离线任务集与行为回归评测 | 用证据评价前五课的改变 |

### 第 11 课起共用 Web 工作台

每课默认运行 `python3 -m src.agent_harness_from_scratch`。在 [web.py](../src/agent_harness_from_scratch/web.py) 接入实验参数，在 [workbench.html](../src/agent_harness_from_scratch/workbench.html) 左侧提供任务操作，Context 上限和后续配置统一放入右上角“设置”弹窗，右侧沿用时序图和上下文检查器。每课成稿先写浏览器操作和观察点，再给单次命令行复现方式。

| 课 | 左侧操作 | 右侧观察 |
| --- | --- | --- |
| 13 | 开启流式模式 | 展开一条回复的分片和草稿 |
| 14 | 调整预算与压缩策略 | 查看输入成本、裁剪组和事实来源 |
| 15 | 暂停与恢复任务 | 对照保存轮次和恢复后的第一次请求 |
| 16 | 选择技能目录 | 追踪正文首次进入 Context 的轮次 |
| 17 | 选择获准的本地服务 | 展开工具请求与协议返回值 |
| 18 | 选择并运行评测集 | 点击失败用例定位到对应事件 |

### 代码边界

- 阅读顺序为 [循环](../src/agent_harness_from_scratch/loop.py) → [离线模型](../src/agent_harness_from_scratch/demo.py) → [命令行](../src/agent_harness_from_scratch/__main__.py) → [回放模板](../src/agent_harness_from_scratch/replay.html) → [基线测试](../src/agent_harness_from_scratch/test_harness.py)。第 1–10 课快照继续冻结。
- 保留 `run(task, model, *, ...) -> (answer, history)`、`model(context, tools=schemas)`、`emit(event)`。普通调用继续走原路径。每课只在具体接入点新增一个可选分支，先写纯函数，再接循环。不要提前搭建插件框架。
- 已有顺序为 `start → (request → response → [call → result] × N) × M → finish/error`。委派时，子任务的全部事件夹在父任务的 call 和 result 之间。保留 `kind/source/target/data/agent/step/history/context`。新事件只在开启功能后产生。事件编号仅用于演示，测试按角色、轮次、调用 ID 和事件类型定位。
- 第 13 课起给每个循环分配 `run_id`，另记 `parent_run_id` 和触发委派的 `parent_call_id`。主子共享一个顺序编号生成器。多次委派即使子任务步数相同也能区分。快照不能引用随后会变动的列表。
- 统一术语。History 是当前任务已提交的完整消息，Context 是最近实际发给模型的消息，工具定义单列。草稿、预算报告和保存状态放在事件 data。若请求尚未发出，不得把候选窗口显示成已发送。
- 默认 Python 3.10+、标准库、无密钥、无网络即可完成必做实验。在线模型、精确分词器及外部 SDK 另列选修。所有演示使用虚构数据和临时目录。

### 每课成稿模板

1. 用一个失败案例开场，给出命令、预测题和可核对的输出。
2. 画出本课新增的一条数据流，标清数据由谁生成、谁可见、何时丢弃。
3. 展示上一版循环的接入位置，逐段解释核心代码，给出完整可运行实现。
4. 并排运行基线和新方案，指出回放中应暂停的事件和消息字段。
5. 留一个只需改动一个函数的练习，提供独立起点、参考答案、正常与异常测试。
6. 以能力边界、一道反例题和下一课的问题结束。

每课创建 `doc/NN-topic.md`、`src/agent_harness_from_scratch/<模块>.py`、`src/exercises/lesson_NN_topic/{__init__,starter,solution,test_solution}.py`。练习测试沿用第 11–12 课的导入方式。集成测试放在 `src/agent_harness_from_scratch/test_<模块>.py`。下文的命令是成稿后应支持的接口。作者完成一课后再更新中英文课程导航。

<a id="lesson13"></a>
## 第 13 课　Streaming 与实时信息流

**文件**　`13-streaming.md` · `streaming.py` · `lesson_13_streaming`

**失败实验**　把 `{"a":2,"b":3}` 拆成两段，再交错传入第二个调用的参数。逐片运行 JSON 解析会失败。只保存最后一片又会丢失名称或 ID。

**讲解顺序**　先拆普通文本，再拆工具参数，最后模拟连接中断。数据流为 LLM → 分片适配器 → 草稿 → 完整响应校验 → History → 工具。保留原有非流式客户端。

**核心代码**　适配器先把上游分片归一化为 `text`、`tool`、`end` 三类。每个 tool 片带非负整数 index，id、name、arguments 均为增量字符串。只在明确的正常结束信号后产生 end。

```python
def assemble(chunks, on_delta):
    text, slots = [], {}
    for part in chunks:
        kind = part["kind"]
        if kind == "end":
            if sorted(slots) != list(range(len(slots))):
                raise ValueError("工具序号不连续")
            reply = {"role": "assistant", "content": "".join(text) or None}
            if slots:
                reply["tool_calls"] = [slots[i] for i in sorted(slots)]
            return reply
        if kind == "text":
            text.append(part["text"])
        elif kind == "tool":
            i = part["index"]
            if type(i) is not int or i < 0:
                raise ValueError("工具序号无效")
            call = slots.setdefault(i, {"id": "", "type": "function",
                                         "function": {"name": "", "arguments": ""}})
            call["id"] += part.get("id", "")
            for field in ("name", "arguments"):
                call["function"][field] += part.get(field, "")
        else:
            raise ValueError("未知分片")
        on_delta(part)
    raise RuntimeError("响应提前中断")
```

**接入**　在 `record("request", ...)` 后，启用流式时用 `assemble(stream_model(context, tools=schemas), lambda p: record("delta", "LLM", "Harness", p))` 取得 reply。继续走原有 response、validate_reply、追加历史和执行工具的路径。子循环透传流式设置。离线适配器每轮只调用一次 demo_model，然后拆分其返回值。不要对每个分片重新调用模型。

**可视化**　沿用第 11 课 POST /run 的 NDJSON 事件流。将新增 delta 合并显示在对应模型回复下，浏览历史事件时只读取浏览器已收到的数据。草稿区按 run_id、step、index 合并，response 到达后清空。保留独立 HTML 导出。标签明确区分离线模拟分片与真实网络流。

**练习与验收**　实现 assemble。运行 `python3 -m src.agent_harness_from_scratch --stream --html replay-stream.html`，在工作台勾选流式模式完成同一实验。验证首个 delta 早于 response、交错两次调用可正确配对、断流无工具执行、普通与流式最终 History 一致。演示暂停后继续播放，工具计数不变。

<a id="lesson14"></a>
## 第 14 课　Token 预算与上下文压缩

**文件**　`14-context-budget.md` · `context_budget.py` · `lesson_14_context_budget`

**失败实验**　用短文本和一万字文本替换同一条工具结果。两者都能通过消息条数限制。再复现第 12 课预算 5 的失败，区分“输入太长”和“关键信息丢失”。

**讲解顺序**　先统计完整请求，再预留输出空间，按完整调用组裁剪，最后用结构化事实补回被裁掉的计算结果。将估算器作为参数传入。离线可用 JSON 的 UTF-8 字节数，界面标注 bytes。只有匹配具体模型的计数器才标 token，所有限额和预留量使用同一单位。

```python
from copy import deepcopy

def fit(head, groups, tools, measure, limit, reserve):
    if not 0 <= reserve < limit:
        raise ValueError("预留量无效")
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
```

**接入**　先复制 system、user 并注入记忆、计划。复用第 10 课 context.py 的分组逻辑，先用原 budget 限制条数，再对候选组应用 fit。每个组包含一条 assistant 和其所有 tool 结果。工具 schema 也计费。对比原历史定位被裁掉的组。

**压缩的关键一步**　仅从主任务成功的 add 结果提取 `{"call_id":"sum","value":14}`，用 run_id、轮次和调用 ID 标识来源。把最近一条被裁掉的数值作为参考数据附在 user 副本上，再对保留组重新计费。若事实导致最新组放不下，显式报告冲突。不要把任意工具文本提升到 system。现有 demo_model 最后一轮只搜索 tool 消息，新增实验模型须在找不到 sum 时读取约定的结构化事实，并验证数值类型。禁止硬编码 14。

**可视化与验收**　request.data 增加单位、限额、预留、实际输入、丢弃组和事实来源。练习实现 fit。运行 `python3 -m src.agent_harness_from_scratch --budget 5 --compact --html replay-compact.html` 应恢复 14，关闭 compact 仍复现失败。把 9 换成 10 应返回 15。测试刚好装下、增加一个单位、工具定义过大、固定头超限、无孤立结果和原历史不变。

<a id="lesson15"></a>
## 第 15 课　Session、Checkpoint 与中断恢复

**文件**　`15-checkpoint.md` · `checkpoint.py` · `lesson_15_checkpoint`

**失败实验**　主任务收到 part=5 后模拟退出。直接从头运行会再次委派。只保存 history 则丢失计划勾选和剩余步数。让学生列出恢复第 3 轮必须知道的状态。

**讲解顺序**　Session 标识一次任务，Checkpoint 保存下一轮要用的状态，Trace 用于观察。只在主循环一整批工具结果写入后自动创建可恢复点。子任务先完整运行，主任务只保存其返回值。

```python
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

def save(path, state):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(json.dumps(state, ensure_ascii=False).encode("utf-8"))
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def next_step(state, max_steps):
    if state["version"] != 1 or state["phase"] != "ready":
        raise ValueError("检查点不能自动恢复")
    step = state["completed_steps"]
    if type(step) is not int or not 0 <= step < max_steps:
        raise ValueError("轮次错误或预算耗尽")
    return step + 1
```

**接入**　将初始化和恢复合并到 for 之前。文件字段至少包括 version、session_id、phase、completed_steps、max_steps、history、plan_steps、memory_entries、预算配置。保存任务开始时的初始 ready。调用任何工具前先将整个批次标为 executing，全部完成后写 ready。收到最终文本写 finished。只支持单进程、单写者。原子替换防止读到半份 JSON，无法保证外部副作用只发生一次。

读取时检查版本、配置、头两条消息和每组调用结果 ID 是否完整。用保存的 max_steps 调用 next_step，恢复 Plan.steps 和内存记忆，重建窗口，生成新的 run_id，保留 session_id。外部持久记忆发生变化时停止并说明冲突。模型、密钥、文件权限和回调由当前进程重新提供，禁止从文件恢复授权。executing 状态要求人工核对，不能静默重试。教学版不恢复半个流或正在运行的子任务。

**可视化与验收**　展示 checkpoint、resume 及上一轮完成编号。练习实现 next_step 和加载校验。用 `python3 -m src.agent_harness_from_scratch --checkpoint state.json --stop-after 2` 和 `python3 -m src.agent_harness_from_scratch --resume state.json` 演示。恢复后首次主请求为第 3 轮，合并两段轨迹只出现一次 delegate，最终 History 与连续运行一致。拒绝损坏文件、未知版本、半批结果、耗尽轮次及 finished 重跑。检查点含明文，用临时目录并忽略本地状态文件。

<a id="lesson16"></a>
## 第 16 课　Skills 与渐进式加载

**文件**　`16-skills.md` · `skills.py` · `lesson_16_skills`

**失败实验**　准备一份“算术复核”指南和九份无关指南。对比首轮加载所有正文和仅加载十条名称、说明的输入成本，再观察完成整道题的总成本。多一次模型调用可能抵消首轮节省。

**讲解顺序**　先建立本地目录，再让模型选择，最后用普通工具结果返回正文。教学格式用 `catalog.json` 映射名称到 description 和 file，例如 `{"verify":{"description":"复核算术结果","file":"verify.md"}}`。这是一项课程约定。指南只能提供说明，不能新增执行权限。

```python
from pathlib import Path

def read_skill(root, catalog, name, max_bytes=4096):
    if not isinstance(name, str) or name not in catalog:
        raise ValueError("未知技能")
    root = Path(root).resolve(strict=True)
    relative = Path(catalog[name]["file"])
    if relative.is_absolute():
        raise ValueError("必须使用相对路径")
    path = (root / relative).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file() or path.suffix != ".md":
        raise ValueError("技能路径无效")
    with path.open("rb") as stream:
        data = stream.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise ValueError("技能正文过长")
    return data.decode("utf-8")
```

**接入**　仅主任务显式传入目录时，向 schemas 增加 read_skill(name)，在构造 allowed 之前完成。目录描述计入第 14 课预算。execute 按名称查表，拒绝模型传入路径。仅在成功调用后把正文作为 tool 结果返回。窗口裁剪后允许再次读取，缓存文件内容不等于模型仍看得到它。恢复时重新验证目录，不能从检查点获得新的读取权限。

**练习与验收**　编写 verify.md，要求把两个加数交换后再算一次。用独立离线场景先读指南，执行 add(5,9) 和 add(9,5)，校验相等。运行 `python3 -m src.agent_harness_from_scratch --scenario skills --html replay-skills.html`。展示目录、选中项、正文首次出现的请求和输入成本。测试首轮无正文、无关指南从未进入请求、子任务不可见、未知名称、越界软链接和超长文件均被拒绝。注明演示假设目录由本地作者维护。

<a id="lesson17"></a>
## 第 17 课　通过 MCP 接入外部工具

**文件**　`17-mcp.md` · `mcp_tools.py` · `lesson_17_mcp`

**失败实验**　外部服务也发布名为 add 的工具。直接拼接 schema 会产生同名冲突。让学生预测当服务同时声明 delete_file 时，模型能否获得删除权限。

**范围**　固定使用 MCP 2025-11-25 的[生命周期](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle)和[工具接口](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)。第一步用内存假服务验证适配函数。第二步用受控的本地 Python 子进程完成一次 stdio 往返。只示范文本结果，资源、提示模板、远程认证和通用客户端留作选修。

```python
def expose(items, approved):
    routes, schemas = {}, []
    for item in items:
        remote = item["name"]
        if remote not in approved:
            continue
        local = "math__" + remote
        if local in routes:
            raise ValueError("外部工具重名")
        routes[local] = remote
        schemas.append({"type": "function", "function": {
            "name": local, "description": item.get("description", ""),
            "parameters": item["inputSchema"]}})
    return routes, schemas

def invoke(rpc, routes, name, args):
    if name not in routes:
        raise ValueError("未批准的外部工具")
    result = rpc("tools/call", {"name": routes[name], "arguments": args})
    blocks = result["content"]
    if not blocks or any(b["type"] != "text" for b in blocks):
        raise ValueError("示例仅支持文本结果")
    text = "\n".join(b["text"] for b in blocks)
    if result.get("isError"):
        raise ValueError(text)
    return text
```

**接入**　rpc 返回 JSON-RPC 的 result，传输错误和协议错误统一转为 RuntimeError。先 initialize 并核对版本与 tools 能力，再发送 notifications/initialized，随后 tools/list，处理 nextCursor，最后调用 tools/call。每行一条 JSON 消息，stdout 只走协议，诊断写 stderr。限定超时、响应长度、请求 ID 匹配和退出清理。启动命令固定为仓库示例程序，禁止模型选择命令。

本地策略只批准 math 服务的 add。验证名称、输入 schema 和整数参数，与内置名称检查冲突后再构造 allowed。外部路由放在 file_tool 兜底分支之前。批准表来自本地配置，子任务默认不继承。将工具失败映射为原 tool_call_id 的错误观察，超时不自动重试。协议请求 ID 与模型调用 ID 分别保存。

**可视化与验收**　运行 `python3 -m src.agent_harness_from_scratch --scenario mcp --html replay-mcp.html`。将主任务最后的 add 改为 math__add，子任务仍用内置 add。在 Tools 详情展示服务名、远端名、请求 ID 和返回文本。练习实现 expose。测试同名隔离、未批准工具不暴露也不能直接调用、错误结果可见、超时后无残留子进程、离线答案仍为 14。

<a id="lesson18"></a>
## 第 18 课　Evaluation 与行为回归

**文件**　`18-evaluation.md` · `evaluation.py` · `lesson_18_evaluation`

**失败实验**　写一个直接回复 14 的模型。它通过答案检查，但没有执行用户要求的委派。再写一个委派两次的模型。先让学生给出评分标准，再展示运行轨迹。

**讲解顺序**　固定任务、离线模型与配置 → 每例使用独立临时目录 → 收集答案、异常和事件 → 逐条断言 → 汇总失败原因。将能力正确性、行为约束和资源开销分开报告。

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

**接入**　这是成功类用例的最小评分器。运行器调用公开 run 并注入 events.append，不依赖播放器或 print。对拒绝和预期失败单独提供断言，检查异常类型、发生位置和实际副作用。call 只代表尝试，不能证明执行成功。用例间重置记忆、审批计数和模型状态。对恢复任务按 session 合并轨迹。

| 必做用例 | 通过标准 |
| --- | --- |
| 默认任务 | 14，一次委派，主请求 5 次、子请求 2 次 |
| 直接猜中答案 | 评分器能指出 delegation 失败 |
| 预算 5，压缩关与开 | 前者报告缺失数值，后者答对且不超限 |
| 流中断 | 有错误事件，未执行残缺工具调用 |
| 恢复 | 委派总数 1，最终历史一致 |
| 未批准的写入 | 有拒绝观察，临时目录没有目标文件 |
| Skills 与 MCP | 未选正文不泄露，未批准远端工具调用数为 0 |

**练习与验收**　实现 evaluate，并增加按 run_id 区分主子调用的统计。运行 `python3 -m src.agent_harness_from_scratch.evaluation --json report.json`。按用例输出检查项、失败原因和成本，意外失败时进程返回非零。负对照被正确识别时测试应通过。为失败用例导出本地回放，定位第一条不符合预期的事件。离线结果可重复，禁止将模拟延迟当作线上性能。

## 二、交给续写模型的任务卡

复制以下内容，替换课号即可。推荐一次完成一课，先检查前序接口是否落地。

> 请在 agent harness from scratch 仓库完成第 NN 课。阅读 README、doc/11-harness.md、doc/12-replay.md、doc/13-18-outline.md 中的共用约定与本课小节，并检查当前源码和测试。先运行基线，再复现本课失败案例。沿用已有循环，完成中文教程、最小可运行实现、离线演示、观察事件、练习起点、参考答案、单元与集成测试。核心片段只说明算法，请补齐输入校验、接线、异常处理和界面。前序依赖未实现时明确说明，提供可替换的最小离线样例，避免虚构已有接口。不要提前实现后续章节。保留原有默认行为，仅更新已完成章节的导航。运行 python3 -m unittest discover 和本课实验，报告变更文件、验证结果、预期失败、实际限制以及下一课可调用的接口。

### 交付自检

- 新读者能否只靠本课命令复现失败、修复与回放？离线演示是否真的执行工具？
- 同一个变量在源代码、图示、回放与测验中是否含义一致？新增事件是否有可读标签和不会破坏旧轨迹的默认显示？
- 是否包含一个正常样例、一个反例、一个边界测试？参考答案能否独立运行？旧测试和默认演示是否仍通过？
- 分享的轨迹、状态和报告是否只含虚构数据？是否列出未实测的在线路径和简化假设？
