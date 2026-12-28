# 第 14 课　Token 预算与上下文压缩

先复现两个失败实验。第一个用消息条数看不出问题，第二个是第 12 课已经见过的“关键结果被裁掉”。

```bash
python3 -m src.agent_harness_from_scratch --budget 5 --html replay-small.html
python3 -m src.agent_harness_from_scratch --budget 5 --compact --html replay-compact.html
```

第一条命令预期以非零状态退出，报告 `加法结果已被裁剪，请将 budget 调至至少 7`；第二条输出 `14`。回放文件即使运行失败也会保存。

## 两种“太长”不是一回事

第 12 课的 `budget` 限制的是每次请求的消息**条数**。把某条工具结果从几个字换成上万字，消息条数完全不变，仍然能通过条数限制，但真实模型输入会显著变大。反过来，即使每条消息都很短，只要最近一组“assistant 工具调用 + 对应 tool 结果”放不进窗口，也会丢失关键数值。

本课把这两个问题分开：

- **输入太长**：需要按输入成本裁剪，并给模型输出预留空间。
- **关键信息丢失**：裁剪后不能只留下一个空窗口，需要用可追溯的结构化事实补回被裁掉的计算结果。

## 新增的数据流

```text
完整请求（固定头 + 历史调用组 + 工具定义）
  └─ measure 估算成本（离线用 JSON UTF-8 字节数，单位 bytes）
       ├─ 固定头 + 输出预留超限 → 报错
       └─ 从最新完整调用组向前保留，直到装不下
            └─ 被裁掉的组 → collect_facts 提取主任务成功 add 的结构化事实
                 └─ 把最近一条事实附在 user 副本上 → 重新计费 → 发送
```

只有真实模型对应的计数器才应该标成 `token`；本课离线估算器统计 JSON 的 UTF-8 字节数，所有限额、预留量和实际输入统一使用 `bytes`，避免单位混用。

## 核心算法：按完整调用组裁剪

[context_budget.py](../src/agent_harness_from_scratch/context_budget.py) 中的 `fit` 接收固定头、历史调用组、工具定义、估算器、限额和输出预留量：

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

要点：

- 工具定义也计费；`measure` 是参数，方便以后换成真实 tokenizer。
- 以第 10 课的 `_group_messages` 为分组依据，一条 `assistant(tool_calls)` 和它的全部 `tool` 结果永远同进同退，不会留下孤立结果。
- 固定头（system + user，加上记忆、计划、技能目录等状态）和最新一组必须能放下，否则显式报错。
- 原历史不被修改。

## 压缩的关键一步：结构化事实

裁剪只能解决“装不下”，不能把被裁掉的 `sum=14` 变回来。`collect_facts(history, dropped_groups, run_id, step)` 只从**被裁掉的主任务成功 `add` 结果**中提取事实：

```json
{"call_id": "sum", "step": 5, "value": 14, "run_id": 1}
```

它用 `call_id` 找到对应工具名，确认是 `add`，再解析整数结果；不会把任意工具文本提升到 system。循环把最近一条事实以 JSON 行形式附在 user 副本的参考数据区，然后重新计费；如果这条事实导致最新组也放不下，会明确报告冲突而不是悄悄丢弃。

离线实验模型 `compact_model` 在常规路径找不到 `sum` 结果时，调用 `extract_fact(messages, "sum")` 读取结构化事实，并检查 `value` 必须是 `int`，不会硬编码 `14`。把 `demo_model` 中的 `b=9` 改成 `b=10`，压缩模式应返回 `15`。

## 接回循环

在 [loop.py](../src/agent_harness_from_scratch/loop.py) 中，启用 `compact` 时：

1. 复制固定头，把记忆、计划、技能目录等状态注入 user 副本。
2. 先用原消息条数 `budget` 得到候选窗口，再对候选组应用 `fit`。
3. 对比完整历史定位被裁掉的组，提取事实并附到 user 副本，重新计费。
4. 请求事件 `data` 增加 `unit`、`limit`、`reserve`、`input`、`dropped_groups`、`facts`，可追溯裁剪了哪些组、事实来自哪个 `run_id`/轮次/调用 ID。

## 工作台与回放

1. 启动 `python3 -m src.agent_harness_from_scratch`，选择“算术委派 · 离线”。
2. 打开右上角“设置”，把“Context 消息上限”设为 `5`，勾选“结构化事实压缩”，保存后发送。
3. 点选最后一次主任务 `request`，在“事件详情”查看压缩报告：单位 `bytes`、限额、预留、实际输入、裁剪组数，以及事实来源 `{"call_id":"sum","value":14,...}`。
4. 取消勾选压缩再运行，观察模型报错且最后一次请求中找不到 `sum` 的工具结果。
5. 调整“压缩输入上限（bytes）”和“压缩输出预留（bytes）”可观察固定输入超限或最新调用组超限的边界。

命令行复现：

```bash
python3 -m src.agent_harness_from_scratch --budget 5 --compact --html replay-compact.html
python3 -m src.agent_harness_from_scratch --budget 5 --html replay-small.html
```

在 `replay-compact.html` 中找到最后一次主请求，消息检查器上方的提示会显示压缩输入/限额/裁剪组数；右侧 Context 里可以看到附在 user 副本上的事实行。`replay-small.html` 以非零状态退出，最后一次主请求里计划已完成，但 `sum` 的结果不在 Context 中。

## 练习

完成 [starter.py](../src/exercises/lesson_14_context_budget/starter.py) 中的 `fit(head, groups, tools, measure, limit, reserve)`。把[测试](../src/exercises/lesson_14_context_budget/test_solution.py)里的 `from .solution` 临时换成 `from .starter`，运行：

```bash
python3 -m unittest src.exercises.lesson_14_context_budget.test_solution
```

测试覆盖刚好装下、减少一个单位后裁掉旧组、工具定义过大、固定头超限、最新调用组超限、预留量非法、原历史不变。集成测试 [test_context_budget.py](../src/agent_harness_from_scratch/test_context_budget.py) 还验证了压缩恢复 `14`、事实来源字段和 `compact_model` 的类型检查。[参考答案](../src/exercises/lesson_14_context_budget/solution.py)

多轮会话先保留 system、本轮用户指令和本轮最近的完整工具组。若还有空间，再按从近到远的顺序补回完整的旧轮次，并按时间顺序发送。委派任务沿用父任务的成本限额、预留量和计量方式，独立计算自己的请求成本。

## 能力边界与下一课

- 字节数只是离线可重复的估算，不等价于真实 token；真实模型需要匹配的 tokenizer 或服务返回的用量。
- 结构化事实只覆盖主任务成功的 `add`；子任务结果已经作为主任务工具结果存在，不重复提取。不要把任意工具文本直接塞进 system 提示。
- 反例题：如果为了“省事”保留最近 N 条消息，可能把 assistant 工具调用和 tool 结果拆开，模型会看到孤立结果；如果把所有历史都塞进提示，输入会无限增长。两种做法都绕过了 `fit` 的完整组约束。
- 现在上下文窗口、计划、记忆和压缩事实都清楚了。下一课的问题是：**任务执行到一半被打断，恢复第 3 轮需要保存哪些状态？** 见[第 15 课](15-checkpoint.md)。

