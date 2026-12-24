# 第 6 步：上下文工程

第 5 课把完整消息历史每轮都发给模型。短对话没问题，但工具调用会让历史迅速膨胀：每次调用至少多出一条 `assistant(tool_calls)` 和一条 `tool` 结果。如果每一轮都原样发送，token 成本、延迟和无关信息都会持续增加。

这一课引入**上下文工程**：

- harness 仍然在内存里保留完整消息历史；
- 每轮调用模型前，用 `build_context()` 从完整历史中挑选预算内的上下文；
- `system` 和最初的 `user` 目标始终保留；
- 只保留最近若干**完整消息组**，并且绝不拆开 `assistant(tool_calls)` 和对应的 `tool` 消息。

本课完整示例在 [`src/lessons/lesson_06_context/`](../src/lessons/lesson_06_context/)。

## 1. 配置模型

沿用第 4、5 课的环境变量：

```bash
export LLM_BASE_URL="https://api.deepseek.com/v1"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-chat"
```

在项目根目录运行：

```bash
python3 -m src.lessons.lesson_06_context.loop
```

输出类似（`call_...` ID 和最终回复由模型生成）：

```text
第 1 轮：上下文 2/2 条，count=0 → add_one({'amount': 1})
第 2 轮：上下文 4/4 条，count=1 → add_one({'amount': 1})
第 3 轮：上下文 6/6 条，count=2 → add_one({'amount': 1})
第 4 轮：上下文 6/8 条，count=3 → add_one({'amount': 1})
第 5 轮：上下文 6/10 条，count=4 → add_one({'amount': 1})
第 6 轮：上下文 6/12 条，count=5 → 最终回复：完成，计数是 5。
最终结果：5

完整消息历史：
system: 你是一个计数器 Agent。...
user: 目标：5
assistant: tool_calls=[add_one({"amount": 1})]
tool (call_001): 1
assistant: tool_calls=[add_one({"amount": 1})]
tool (call_002): 2
...
```

注意 `上下文 6/12 条` 的含义：完整历史已经有 12 条消息，但这一轮只把其中 6 条发给模型。完整历史没有被丢弃，只是**发送给模型的窗口**受到了预算限制。

## 2. `context.py`：把消息切成不可拆分的组

`build_context(messages, max_messages=6)` 的规则：

1. 校验 `messages` 至少有两条，且前两条角色必须是 `system`、`user`。
2. 校验 `max_messages >= 2`。
3. 固定保留前两条 `system` 和 `user`。
4. 把剩余消息分组：
   - 一条带 `tool_calls` 的 `assistant` 消息，和紧随其后的所有 `tool` 消息，合成一个组；
   - 其他消息各自成组。
5. 从最新的组开始向前选，只要不超过剩余预算就整组加入；一旦最新的一组都放不下，就停止。
6. 按原顺序返回“头部两条 + 选中的组”。

核心分组逻辑：

```python
def _group_messages(messages: list[dict]) -> list[list[dict]]:
    """把 assistant(tool_calls) 和紧随其后的 tool 消息合成一个不可拆分的组。"""
    groups: list[list[dict]] = []
    index = 0
    while index < len(messages):
        message = messages[index]
        if message["role"] == "assistant" and message.get("tool_calls"):
            group = [message]
            index += 1
            while index < len(messages) and messages[index]["role"] == "tool":
                group.append(messages[index])
                index += 1
            groups.append(group)
        else:
            groups.append([message])
            index += 1
    return groups
```

预算为 6 时，`system` 和 `user` 占 2 条，剩下 4 条。一个普通的“一次调用 + 一次结果”组占 2 条，所以最多保留最近两组；如果某条 `assistant` 一次发起了多个 `tool_calls`，它和全部对应 `tool` 结果会一起占 3 条或更多，但仍然要么整组保留，要么整组丢弃。

如果剩余预算连最新的一组都放不下，就直接停止，不会跳过最新组去保留更早的消息。

## 3. `loop.py`：完整历史与发送上下文分离

每一轮只改两处：

```python
history_size = len(messages)
context = build_context(messages, max_context_messages)
assistant = call_model(context, tools=TOOL_SCHEMAS)
messages.append(assistant)
```

- `messages` 始终保存完整历史；
- `call_model()` 收到的是裁剪后的 `context`；
- 模型返回的 assistant 消息和工具结果仍然追加到完整历史 `messages`。

因此日志里的 `上下文 x/y 条` 会呈现“分子封顶、分母继续增长”的效果：`2/2 → 4/4 → 6/6 → 6/8 → 6/10 → 6/12`。

## 4. 为什么不能拆开 `tool_calls` 和 `tool` 消息

第 5 课已经看到原生 Tool Calling 的协议约束：

- `tool` 消息必须带 `tool_call_id`；
- 它前面必须有一条带对应 `tool_calls` 的 `assistant` 消息，且 `id` 一致。

如果按单条消息随意截断，可能出现两种非法上下文：

- 保留了 `tool` 结果，却把前面的 `assistant(tool_calls)` 裁掉了；
- 保留了 `assistant(tool_calls)`，却把它后面的部分或全部 `tool` 结果裁掉了。

真实 Chat Completions API 会直接拒绝这类消息序列。因此上下文裁剪的最小单位不是“一条消息”，而是“一个完整的工具调用组”。

## 5. Agent 与 LLM 的交互时序

把本课放回完整流程中，Agent（harness）与 LLM 的交互可以概括为下面的时序：

```mermaid
sequenceDiagram
    autonumber
    participant U as 用户
    participant A as Agent / Harness
    participant L as LLM
    participant T as 工具

    U->>A: 提交目标 target
    A->>A: 初始化 messages（system + user）
    loop 每一轮，直到 done 或达到 max_steps
        A->>L: 发送消息历史 messages
        L-->>A: 返回下一步动作（工具调用或 done）
        A->>A: 解析动作并追加 assistant 消息
        alt 动作是 done
            A-->>U: 返回最终结果和消息历史
        else 动作是调用工具
            A->>T: 按名字和参数执行工具
            T-->>A: 返回工具结果
            A->>A: 追加工具观察消息
        end
    end
    Note over A,L: 第 1-3 课：mock_model 代替 LLM<br/>第 4 课：接入真实 LLM<br/>第 5 课：使用原生 Tool Calling<br/>第 6 课：按预算裁剪上下文<br/>第 7 课：长期记忆与记忆注入<br/>第 8 课：执行权限控制<br/>第 9 课：计划与任务跟踪<br/>第 10 课：子 Agent 任务委派
```

> 本课对应图中的第 6 课版本：`A->>L` 之前多了一步 `build_context(messages, max_context_messages)`，只发送预算内的上下文；`A->>A` 追加 assistant 消息和工具结果时仍然写入完整历史。

## 6. 练习：实现 `build_context`

练习起点已经接好了 `loop.py`，只需要补全 `starter/context.py` 中的 `build_context()`：

1. 校验 `messages` 至少包含 `system` 和 `user` 两条，且顺序正确。
2. 校验 `max_messages >= 2`，否则抛出 `ValueError`。
3. 固定保留前两条消息。
4. 把 `assistant(tool_calls)` 与紧随其后的 `tool` 消息视为一个不可拆分的组。
5. 从最新组向前选，整组放进预算，不超过 `max_messages`。
6. 不要修改传入的 `messages` 列表。

- 练习起点：[`src/exercises/lesson_06_context/starter/`](../src/exercises/lesson_06_context/starter/)
- 参考答案：[`src/exercises/lesson_06_context/solution/`](../src/exercises/lesson_06_context/solution/)
- 运行参考答案：`python3 -m src.exercises.lesson_06_context.solution.loop`
- 运行测试：`python3 -m unittest src.exercises.lesson_06_context.test_solution`

测试完全离线：通过替换 `call_model` 来验证预算内不裁剪、裁剪最旧完整组、多个 `tool_calls` 的组保持完整、参数校验，以及 `run()` 每轮发送的上下文长度和 `tool_call_id` 配对，不需要真实 API Key。

下一步：[第 7 课：Memory](07-memory.md)。
