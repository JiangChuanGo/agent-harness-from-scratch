# 第 2 天：Context 压缩

Harness 管理的历史记录，实际上是任务的状态，根据对话记录 LLM 可以知道任务的来龙去脉。随着任务的执行，历史记录可能膨胀到超过 harness context，此时由 harness 压缩历史记录。对于那些永久有效的信息，harness 会将其保存下来，确保 harness 重启以后不会失忆，比如现有产品大多会记住用户的基本信息、兴趣偏好等，过几天它依然记得。

从 0 数到 5，模型依次请求调用 `add_two`、`add_two`、`add_one`，工具返回的当前计数依次是 2、4、5。最后 LLM 根据目标值和最新计数，判定任务完成，结束。

前一版 harness 每轮都将完整历史记录发给 LLM，总有一天历史记录对于 LLM 会太长（通常以 token 计算），这里简化一下，设定 LLM 最多能接受 6 条记录。

## 简单的压缩策略

到最后一轮，历史记录一共 8 条消息，超过了我们设定的 context 预算 6。

![预算为 6 时，略过第一次加二的调用与结果，发送其余六条消息](images/context-six.svg)

根据协议，前两条记录必须是 `system` 和 `user`，实际可用的预算只剩 4 条额度。当前最 “新鲜” 的状态更有价值，越早的消息反而不那么重要，很自然的，我们从最后一条消息倒序找 4 条记录，作为 LLM 的 context。如图所示，当 LLM 看到压缩后的 context，依然可以得出 “任务完成” 的结论。

## 工具调用及其结果分组

如果把把预算降到 5 条会怎样？先看一种有问题的做法：保留开头 `system` 和 `user`，但无脑从末尾取三条。

![按单条截取的反例：返回 4 的工具消息被保留，对应的调用却被略过](images/context-five.svg)

LLM 查看 context，会发现一个工具结果为 4，但工具结果的 `tool_call_id` 在记录里找不到对应的调用。实际场景中，复杂任务的 `assistant` 消息通常会发起多次调用，对应多条工具结果，这种 “截断” 会更常见。看来在压缩历史记录时，除了考虑预算额度，还有其他约束。

在压缩历史记录时，必须保证一条 `assistant` 与其对应的多条 `tool` 成组（group）保留，不能出现切割，否则会出现游离的 `tool_call_id`。

如下的例子，LLM 在一次回复中，要求调用 2 次工具，他们即不可分割的一组：

```
assistant: add_one, add_one
tool: 4, 5
```

`build_context()` 会确保头部的 `system` 和 `user` 2 条始终保留，剩余的工具调用及其结果，按 group 倒序尽可能在预算内保留。

```python
# head = [`system`, `user`] 两条记录
selected = []

# 倒序保留
for group in reversed(groups):
    if len(group) > remaining:
        break
    selected.append(group)
    remaining -= len(group)

selected.reverse()

# 结果 [`system`, `user`, `assistant`, `tool`, ...]
return [*head, *(message for group in selected for message in group)]
```

当总预算为 5 时，工具调用的预算只剩 3，只能采用最后 2 条记录，其他工具调用记录都被忽略。实际只会发送 4 条：系统规则、用户目标、调用 `add_one` 和返回值 5。

## 在 Loop 构建 context

在 [loop.py](../src/days/day_02_context/loop.py) 中，改动发生在每轮请求之前：

```python
history_size = len(messages)
context = build_context(messages, max_context_messages)
assistant = call_model(context, tools=TOOL_SCHEMAS)
messages.append(assistant)
```

现在开始，将 harness 的历史和发送给 LLM 的 context 明确区别，当历史超出预算范围后，harness 会从中筛选出部分历史作为 LLM 的 context 发送。注意，harness 的原始历史记录总是不断累加的， `len(history) >= len(context)`。

```mermaid
flowchart LR
    H["完整历史 messages"] -->|按消息组选择| C["本轮上下文 context"]
    C -->|随工具定义发送| M["模型"]
    M -->|追加 assistant 消息| H
    M -->|请求工具调用时| T["Harness 执行工具"]
    T -->|追加 tool 结果| H
```

## 验证 context 压缩

示例的入口默认调用真实模型。请参考 Day 1 配置 LLM API key，在项目根目录运行：

```bash
python3 -m src.days.day_02_context.loop
```

一次可能的输出如下：

```text
第 1 轮：上下文 2/2 条，count=0 → add_two({})
第 2 轮：上下文 4/4 条，count=2 → add_two({})
第 3 轮：上下文 6/6 条，count=4 → add_one({})
第 4 轮：上下文 6/8 条，count=5 → 最终回复：计数已从 0 增加到 5，目标达成。
最终结果：5

完整消息历史：
system: 你是一个计数器 Agent。使用 add_one 或 add_two 工具把计数从 0 增加到用户给出的目标值。工具会返回新的计数。达到目标后不要继续调用工具，直接用一句话回复最终结果。
user: 目标：5
assistant: tool_calls=[add_two({})]
tool (call_00_ACh0zIBbQGmcQLH2Tnpb1705): 2
assistant: tool_calls=[add_two({})]
tool (call_00_PhD9HF2v1LavmdfXjfZC0499): 4
assistant: tool_calls=[add_one({})]
tool (call_00_szA7gqvCNi7P1yaB55KW1246): 5
assistant: 计数已从 0 增加到 5，目标达成。
```

模型采用三步加法，会发现 context 的消息数量最多到 6 就不会再随着历史记录增长。
