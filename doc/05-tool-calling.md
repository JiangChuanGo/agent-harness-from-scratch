# 第 5 步：使用模型原生的 Tool Calling

第 4 课里，模型靠提示词只回复 `add_one` 或 `done`，harness 再把工具结果包装成普通 `user` 消息。这一课切换到 OpenAI 兼容的**原生 Tool Calling**：

- Harness 把工具定义通过 `tools` 参数发给模型；
- 模型返回结构化的 `tool_calls`；
- Harness 执行工具，并用带 `tool_call_id` 的 `tool` 消息把结果回传；
- 模型收到工具结果后继续决策，直到返回不带 `tool_calls` 的最终回复。

本课完整示例在 [`src/lessons/lesson_05_tool_calling/`](../src/lessons/lesson_05_tool_calling/)。

## 1. 配置模型

沿用第 4 课的环境变量：

```bash
export LLM_BASE_URL="https://api.deepseek.com/v1"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-chat"
```

在项目根目录运行：

```bash
python3 -m src.lessons.lesson_05_tool_calling.loop
```

模型正常调用工具时，输出类似（具体 `call_...` ID 和最终回复由模型生成）：

```text
第 1 轮：count=0 → add_one({'amount': 1})
第 2 轮：count=1 → add_one({'amount': 1})
第 3 轮：count=2 → add_one({'amount': 1})
第 4 轮：count=3 → 最终回复：完成，计数是 3。
最终结果：3

消息历史：
system: 你是一个计数器 Agent。使用 add_one 工具把计数从 0 增加到用户给出的目标值。工具会返回新的计数。达到目标后不要继续调用工具，直接用一句话回复最终结果。
user: 目标：3
assistant: tool_calls=[add_one({"amount": 1})]
tool (call_001): 1
assistant: tool_calls=[add_one({"amount": 1})]
tool (call_002): 2
assistant: tool_calls=[add_one({"amount": 1})]
tool (call_003): 3
assistant: 完成，计数是 3。
```

## 2. `tools.py`：给模型看的工具说明书

`TOOL_SCHEMAS` 是发给模型的 JSON Schema：

```python
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "add_one",
            "description": "把当前计数增加 amount，并返回新的计数。",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {"type": "integer", "description": "要增加的数量，默认 1。"}
                },
                "required": [],
            },
        },
    }
]
```

模型只能看到 schema，看不到 Python 函数本身。注意参数里只有 `amount`，没有 `count`：当前计数由 harness 持有，模型只需要告诉 harness 要增加多少。

## 3. `client.py`：保留完整的 assistant message

请求体新增了 `tools` 字段：

```python
request_body = {
    "model": model,
    "messages": messages,
    "temperature": 0,
    "tools": tools,
}
```

响应不再只取 `choices[0].message.content`，而是返回整个 `message` 对象：

```python
message = payload["choices"][0]["message"]
```

它可能是工具调用：

```json
{
  "role": "assistant",
  "content": null,
  "tool_calls": [
    {
      "id": "call_001",
      "type": "function",
      "function": {
        "name": "add_one",
        "arguments": "{\"amount\": 1}"
      }
    }
  ]
}
```

也可能是最终回复：

```json
{"role": "assistant", "content": "完成，计数是 3。"}
```

## 4. `loop.py`：执行 `tool_calls` 并回传结果

每一轮的核心流程：

1. 调用模型，把返回的 assistant message 原样追加到 `messages`。
2. 如果没有 `tool_calls`，说明模型给出了最终回复，循环结束。
3. 遍历每个 `tool_call`：
   - 从 `function.name` 取工具名；
   - 用 `json.loads()` 解析 `function.arguments` 字符串；
   - 调用 `execute_tool()` 执行工具；
   - 追加一条 `tool` 消息，带上同一个 `tool_call_id`。

回传的工具消息长这样：

```json
{"role": "tool", "tool_call_id": "call_001", "content": "1"}
```

这里有两个协议要求必须同时满足：

- 之前必须已经追加过带 `tool_calls` 的 `assistant` 消息；
- `tool` 消息的 `tool_call_id` 必须和对应 `tool_call` 的 `id` 一致。

一个 assistant message 里可能有多个 `tool_calls`，所以 `run()` 使用 `for` 循环逐个执行，并为每个调用各追加一条 `tool` 消息。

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

> 本课对应图中的原生 Tool Calling 版本：`A->>L` 发送消息历史和 `tools` schema；`L-->>A` 返回带 `tool_calls` 的 assistant message；工具结果以带 `tool_call_id` 的 `tool` 消息回传，而不是第 4 课的 `user` 观察消息。

## 6. 练习：处理工具调用错误

真实模型可能调用不存在的工具，或者给出无法解析的参数。练习要求 harness 不崩溃，而是把错误作为工具结果回传给模型：

1. 捕获 `parse_arguments()` 或 `execute_tool()` 抛出的 `ValueError`。
2. 用同一个 `tool_call_id` 追加一条 `tool` 消息，内容为 `错误：...`。
3. 不修改 `count`，继续处理后续工具调用或下一轮。
4. `max_steps` 仍然限制总轮数，防止模型反复出错。

- 练习起点：[`src/exercises/lesson_05_tool_calling/starter/`](../src/exercises/lesson_05_tool_calling/starter/)
- 参考答案：[`src/exercises/lesson_05_tool_calling/solution/`](../src/exercises/lesson_05_tool_calling/solution/)
- 运行参考答案：`python3 -m src.exercises.lesson_05_tool_calling.solution.loop`
- 运行测试：`python3 -m unittest src.exercises.lesson_05_tool_calling.test_solution`

测试完全离线：通过替换 `call_model` 和 `urlopen` 来验证工具调用、多个 `tool_calls`、未知工具、非法 JSON 参数、`tool_call_id` 配对和请求格式，不需要真实 API Key。

下一步：[第 6 课：上下文工程](06-context.md)。
