# 第 3 步：用消息记录每一轮

前两课里，`run()` 直接把 `count` 传给 `mock_model()`。模型只知道「现在是几」，不知道之前做过什么。这一课把每一轮交互记录成消息，模型改为读取消息列表。

本课完整示例在 [`src/lessons/lesson_03_messages/`](../src/lessons/lesson_03_messages/)。在项目根目录运行：

```bash
python3 -m src.lessons.lesson_03_messages.loop
```

输出：

```text
第 1 轮：count=0 → add_one
第 2 轮：count=1 → add_one
第 3 轮：count=2 → add_one
第 4 轮：count=3 → done
最终结果：3

消息历史：
system: 用 add_one 工具把计数增加到目标值，达到后返回 done。
user: 3
assistant: add_one
tool: 1
assistant: add_one
tool: 2
assistant: add_one
tool: 3
assistant: done
```

## 1. 一条消息长什么样

消息是一个包含 `role` 和 `content` 的字典：

```python
{"role": "assistant", "content": "add_one"}
```

这一课用到了四种角色：

| 角色 | 含义 |
| --- | --- |
| `system` | 给模型的规则和任务说明 |
| `user` | 用户提出的目标 |
| `assistant` | 模型作出的决定 |
| `tool` | 工具执行后的观察结果 |

`run()` 一开始创建两条消息：

```python
messages = [
    {"role": "system", "content": "用 add_one 工具把计数增加到目标值，达到后返回 done。"},
    {"role": "user", "content": "3"},
]
```

## 2. 一轮会发生什么

1. `mock_model(messages)` 从 `user` 消息读取目标，从最近一条有效的 `tool` 消息读取当前计数。
2. Harness 把模型的决定追加为一条 `assistant` 消息。
3. 如果决定是 `done`，返回最终计数和完整历史。
4. 否则执行工具，把新的计数追加为一条 `tool` 消息。
5. 下一轮模型看到的是变长后的完整历史。

所以消息历史本身就是 harness 维护的状态。`count` 仍然存在，但它现在可以随时从历史中恢复。

## 3. 为什么这比只传 count 更有用

- 模型能看到自己之前做过什么，以及每次动作得到的结果。
- 调试时可以完整回放一轮对话，而不只是看最后一个数字。
- 后面的上下文管理、记忆和真实大模型接入，都会围绕消息列表展开。

这一课先用了简化格式：`assistant` 的内容是动作字符串，`tool` 的内容是计数字符串。接入真实大模型后，工具调用会升级为模型原生的结构化格式，但「追加消息、把历史交给下一轮」这个核心不变。

需要注意：真实 Chat Completions API 中的 `role: "tool"` 是原生 Tool Calling 的消息类型，必须携带 `tool_call_id`，并对应前一条 `assistant` 消息里的 `tool_calls`。因此第 4 课在还没引入原生 Tool Calling 前，会先用普通 `user` 消息记录工具观察结果，例如 `工具结果：count=1`；第 5 课再升级为正式的 `tool` 消息。

## 4. Agent 与 LLM 的交互时序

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

> 本课的 LLM 仍由 `mock_model()` 代替；本课实现的是图中 messages 的初始化、追加和回传。工具观察暂时用简化的 `tool` 角色表示。

## 5. 练习：让错误也进入历史

第 2 课里，遇到未知工具时 `execute_tool()` 会直接抛出异常，整个程序停下。现在有了消息列表，可以让工具错误也变成一条 `tool` 消息，交给模型在下一轮处理。

练习要求：

1. 在 `run()` 中捕获 `execute_tool()` 抛出的 `ValueError`。
2. 把错误追加为 `{"role": "tool", "content": "错误：..."}`，然后继续下一轮，而不是退出。
3. 让 `mock_model()` 查找当前计数时跳过错误消息，只看有效的数字结果。

- 练习起点：[`src/exercises/lesson_03_messages/starter/`](../src/exercises/lesson_03_messages/starter/)
- 参考答案：[`src/exercises/lesson_03_messages/solution/`](../src/exercises/lesson_03_messages/solution/)
- 运行参考答案：`python3 -m src.exercises.lesson_03_messages.solution.loop`
- 运行测试：`python3 -m unittest src.exercises.lesson_03_messages.test_solution`

第 3 课仍是模拟模型，可以继续用简化的 `role: "tool"` 理解概念；如果要把这条消息发给真实 Chat Completions API，需要按第 4 课的说明改用 `user` 观察消息，或等第 5 课使用带 `tool_call_id` 的原生工具消息。

参考答案的正常输出和演示一致；当模型第一次错误地选择未知工具时，历史中会出现：

```text
assistant: divide
tool: 错误：未知工具：divide
assistant: add_one
```

循环不会崩溃，而是根据历史继续完成任务。

下一步：[第 4 课：接入真实大模型](04-llm.md)。
