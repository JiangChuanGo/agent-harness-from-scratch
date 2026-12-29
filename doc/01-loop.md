# 第 1 天：从硬编码循环到原生 Tool Calling

我们将实现最简单的 Agent Loop，解决一个简单的任务：从 0 数到 5，完全由 LLM 驱动。

示例代码 [`src/days/day_01_loop/`](https://github.com/JiangChuanGo/agent-harness-from-scratch/tree/main/src/days/day_01_loop)。

示例无需 LLM API key 也可以运行，默认使用一个函数模拟模型。在项目根目录运行：

```bash
python3 -m src.days.day_01_loop.loop
```

如果你有 OpenAI 标准的 LLM API，在项目根目录准备配置文件 `config.json` 并填写 API Key 后，加上 `--live` 可以让真实大模型完成同一个任务：

```bash
cp config.example.json config.json
# 编辑 config.json，填写 llm.api_key
python3 -m src.days.day_01_loop.loop --live
```

## 1. 从硬编码循环开始

先看一个最简单的任务：从 0 数到 5。直接写代码就能解决：

```python
count = 0
while count < 5:
    count += 1
```

代码一目了然，不过我们的目标是解决通用问题，依靠这样的硬编码显然是不行的。换个角度看这个循环：

- `count`：当前状态，记录已经数到多少；
- `count < 5`：判断什么时候结束；
- `count += 1`：执行动作，计数加 1。

让我们先把 `count < 5` 的判定工作交给 LLM，不再直接依赖代码判定。

## 2. 加入模型决策

用一个函数模拟模型的决策：

```python
def mock_model(count: int, target: int) -> str:
    return "add_one" if count < target else "done"
```

如果 count 达到 target，就返回 "done"，否则就返回一个函数名 “add_one”，要求 harness 将 count 加 1。

把任务包装进 `run()`：

```python
def run(target: int, max_steps: int = 10) -> int:
    count = 0
    for step in range(1, max_steps + 1):
        action = mock_model(count, target)

        if action == "done":
            return count
        # assert(action == "add_one")
        # 由 harness 执行动作，下一轮模型会看到新的 count。
        count += 1

    raise RuntimeError(f"已用完 {max_steps} 轮，尚未收到 done（count={count}）")
```

这个 `run()` 已经是最小的 harness：

1. 持有状态 `count`，初始值为 0；
2. 每轮调用模型做决策，模型只会返回 `add_one` 或 `done`；
3. 返回 `done` 就结束循环并返回当前计数；返回 `add_one` 就给 `count` 加 1；遇到未知动作时，实际代码会抛出 `ValueError`；

注意到循环受到 `max_steps` 限制，即使模型一直不说 `done`，也不会变成死循环，前面提到 LLM 的输出存在一定的随机性，特别是复杂的条件判定可能出现幻觉，harness 需要为这种情况兜底。

```mermaid
flowchart TD
    A["初始化 count = 0"] --> B{"还有可用轮次吗？"}
    B -->|否| E["抛出 RuntimeError"]
    B -->|是| C["模型读取 count 和 target"]
    C -->|add_one| D["Harness 将 count 加 1"]
    D --> B
    C -->|done| F["返回当前 count"]
    C -->|未知动作| G["抛出 ValueError"]
    style C fill:#e8edff,stroke:#526ac2,color:#203675
    style D fill:#d5f5eb,stroke:#16816c,color:#104c42
    style F fill:#d5f5eb,stroke:#16816c,color:#104c42
```

## 3. 第一个 Tool

虽然 LLM 能返回 `add_one` 的指示，但是目前代码还是硬编码的 `count += 1`，严格来说不算执行 LLM 的动作。现在将这个操作移到 Loop 外，定义成一个函数，功能是让 count 加 1，当 LLM 提示调用 `add_one` 时调用它。另外再实现一个函数，功能是让 count 加 2，当 LLM 提示调用 `add_two` 时调用它。

```python
def add_one(count: int) -> int:
    return count + 1


def add_two(count: int) -> int:
    return count + 2


TOOLS = {
    "add_one": add_one,
    "add_two": add_two,
}
```

`TOOLS` 是当前 harness 提供的 tools 字典。很容易看到，如果 LLM 要求调用一个不存在的工具 `add_three`，harness 是无法执行的。

修改 `mock_model`，它可能返回以下 3 种结果：

```python
{"tool": "add_one", "arguments": {}}
{"tool": "add_two", "arguments": {}}
{"tool": "done", "arguments": {}}
```

Harness 可以通过 LLM 返回的 tool 名称，从 `TOOLS` 中尝试找到对应的函数，然后执行。

```python
def execute_tool(name: str, count: int, arguments: dict[str, int]) -> int:
    tool = TOOLS.get(name)
    return tool(count, **arguments)
```

此时 harness loop 看起来是这样：

```python
def run(target: int, max_steps: int = 10) -> int:
    count = 0
    for step in range(1, max_steps + 1):
        assistant = mock_model(count, target)
        # assistant 结构类似 {"tool": "add_one", "arguments": {}}
        name = assistant["tool"]
        arguments = assistant["arguments"]

        if name == "done":
            return count

        # name == "add_one" or name == "add_two"
        # 由 harness 执行动作，下一轮模型会看到新的 count。
        count = execute_tool(name, count, arguments)

    raise RuntimeError(f"已用完 {max_steps} 轮，尚未收到 done（count={count}）")
```

循环里不再出现具体的动作，只剩下“决策 → 执行 → 更新状态”。模型提议，harness 执行：工具是否合法、如何执行、状态怎么更新，都由 harness 决定。后续加入 `read_file`、`run_shell`、`search`，harness 的这个核心循环也不会有太大变化。

## 4. 记录历史消息

真实的 LLM 决策，需要根据对话记录了解当前到底在做什么。Harness 需要将每一轮交互记录下来，就像聊天软件中的记录一样。对话中存在以下 4 种角色：

| 角色 | 含义 |
| --- | --- |
| `system` | 给模型的规则和任务说明 |
| `user` | 用户提出的目标 |
| `assistant` | 模型作出的决定 |
| `tool` | 工具执行后的观察结果 |

发送给 LLM 的交互记录中，第一条总是 "system" 约束 LLM，第二条总是 "user" 提出用户需求。

```python
messages = [
    {"role": "system", "content": "用工具把计数增加到目标值。"},
    {"role": "user", "content": "5"},
]
```

每一轮：

1. 模型根据完整消息历史，决定下一步动作；
2. harness 将模型的决定追加到 messages 记录中，消息类型为 `assistant` ；
3. 如果模型给出最终回复，循环结束并返回完整历史；
4. 如果 LLM 的决策中指示调用工具，就把结果追加为一条 `tool` 消息，注意，LLM 可能在一次决策中指示调用多个工具；
5. 下一轮模型看到的是追加上述记录的完整历史。

消息历史就是 harness 维护的状态。

工具执行出错时，不必让 harness 抛出异常。harness 可以捕获 `ValueError` 后，把 `错误：...` 作为工具结果写回历史，模型下一轮就能看到错误并尝试修正：

```python
try:
    count = execute_tool(name, count, arguments)
except ValueError as exc:
    messages.append({
        "role": "tool",
        "tool_call_id": tool_call_id,
        "content": f"错误：{exc}",
    })
    continue
```

## 5. 接入大模型

接入真实模型时，harness 的结构不变，只是把 `mock_model()` 换成 HTTP 请求。[`client.py`](../src/days/day_01_loop/client.py) 只使用 Python 标准库请求 OpenAI 兼容的 Chat Completions API：

1. 从项目根目录的 `config.json` 读取 `llm.base_url`、`llm.api_key` 和 `llm.model`（环境变量 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL` 优先）；
2. 向 `{base_url}/chat/completions` 发送 POST 请求，请求体包含 `model`、`messages` 和 `temperature: 0`；
3. 返回 `choices[0].message`；
4. 对缺少密钥、HTTP 错误、网络错误和异常响应格式给出可读的 `RuntimeError`。

如何请求 LLM API 不是目前的目标，这里不再赘述。

如果模型只返回纯文本动作，就需要提示词约定加解析校验：

```python
def parse_action(text: str) -> str:
    action = text.strip().strip("`").strip().lower()
    if action not in {"add_one", "add_two", "done"}:
        raise ValueError(f"模型返回了无法识别的动作：{text!r}")
    return action
```

真实模型不一定每次都严格遵循格式，可能回复 `"maybe"` 或一整段解释。更稳妥的做法是捕获解析错误，把模型原始回复追加为 `assistant` 消息，再追加一条纠正消息要求它重试。

## 6. 支持 Tool Calling 协议

前文其实简化了 LLM 调用工具的过程，现代 LLM API 对工具调用有一套事实协议，主要包括 3 部分：
1. 必须先以 Json 格式通知 LLM 所有可用工具信息，如 名称、功能、参数等；
2. LLM 输出的调用指示也采用 Json 格式，以数组形式列出所有调用工具的 调用id、名称、参数等；
3. Harness 执行完工具调用后，再以 Json 格式在消息记录中追加工具调用结果，包含 调用id、输出。

### 工具 schema

[`tools.py`](../src/days/day_01_loop/tools.py) 中的 `TOOL_SCHEMAS` 告诉模型有哪些工具、参数是什么：

```python
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "add_one",
            "description": "把当前计数加 1，并返回新的计数。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_two",
            "description": "把当前计数加 2，并返回新的计数。",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]
```

模型只能看到 schema，看不到 Python 函数本身。两个工具都不需要参数：当前计数由 harness 持有，模型只需要决定调用哪个工具。


### 模型返回的 assistant 消息

请求体新增 `tools` 字段后，模型可能返回工具调用：

```json
{
  "role": "assistant",
  "content": null,
  "tool_calls": [
    {
      "id": "call_001",
      "type": "function",
      "function": {"name": "add_two", "arguments": "{}"}
    }
  ]
}
```

注意，其中的 `id` 由 LLM API 给出，由于同名工具可能被多次调用，只是参数不一样，LLM 依赖这个 id 将工具调用与其输出一一对应。

也可能返回最终回复：

```json
{"role": "assistant", "content": "完成，计数是 5。"}
```

### 执行并回传

Loop 的每一轮的核心流程：

1. 调用模型，把返回的 assistant message 原样追加到 `messages`；
2. 如果没有 `tool_calls`，说明模型给出了最终回复，循环结束；
3. 遍历每个 `tool_call`：
   - 从 `function.name` 取工具名；
   - 用 `json.loads()` 解析 `function.arguments` 字符串；
   - 调用 `execute_tool()` 执行工具；
   - 追加一条 `tool` 消息，带上同一个 `tool_call_id`。

回传的工具消息长这样：

```json
{"role": "tool", "tool_call_id": "call_001", "content": "2"}
```

这里有两个协议要求必须同时满足：

- 之前必须已经追加过带 `tool_calls` 的 `assistant` 消息；
- `tool` 消息的 `tool_call_id` 必须和对应 `tool_call` 的 `id` 一致。

一个 assistant message 里可能有多个 `tool_calls`，所以 `run()` 使用 `for` 循环逐个执行，并为每个调用各追加一条 `tool` 消息。真实模型可能调用不存在的工具，或者给出无法解析的参数；harness 不崩溃，而是用同一个 `tool_call_id` 追加一条 `错误：...` 的 `tool` 消息，不修改 `count`，继续处理后续调用或下一轮。

例如，假设计数从 0 开始，模型在同一轮里请求调用两次 `add_two`。两次调用的名称和参数完全相同，靠调用 ID 就能分清哪次返回了 2，哪次返回了 4。

```mermaid
flowchart LR
    subgraph calls["一条 assistant 消息中的两次调用"]
        A["add_two() · id = call_001"]
        B["add_two() · id = call_002"]
    end
    subgraph results["依次追加的两条 tool 消息"]
        C["tool_call_id = call_001<br/>content = 2"]
        D["tool_call_id = call_002<br/>content = 4"]
    end
    A -->|"计数 0 → 2"| C
    B -->|"计数 2 → 4"| D
    classDef first fill:#e8edff,stroke:#526ac2,color:#203675
    classDef second fill:#d5f5eb,stroke:#16816c,color:#104c42
    class A,C first
    class B,D second
```

## 7. 多个工具的示例

当我们通知 LLM 现在有 `add_one` 和 `add_two` 两个函数可用，LLM 需要从多个工具中选择更合适的那个，对于 `mock_model`：

- 距离目标还差 2 或更多时，调用 `add_two`；
- 只差 1 时，调用 `add_one`；
- 达到目标后不再调用工具，直接回复最终结果。

`--live` 模式下 harness 会将 `TOOL_SCHEMAS` 交给真实模型，由模型自己选择。

上述两种情况下，harness 的循环完全一样。

对照输出可以看到，目标为 5 时模型做了三次加法、四次决策：

```text
$ python3 -m src.days.day_01_loop.loop --live
第 1 轮：count=0 → add_two({})
第 2 轮：count=2 → add_two({})
第 3 轮：count=4 → add_one({})
第 4 轮：count=5 → 最终回复：计数已从 0 增加到目标值 5。
最终结果：5

消息历史：
system: 你是一个计数器 Agent。使用 add_one 或 add_two 工具把计数从 0 增加到用户给出的目标值。工具会返回新的计数。达到目标后不要继续调用工具，直接用一句话回复最终结果。
user: 目标：5
assistant: tool_calls=[add_two({})]
tool (call_00_FTF2vbDnvS1Q4NZ8yd9K3596): 2
assistant: tool_calls=[add_two({})]
tool (call_00_rMeggz3D2VsmrEtgSDs68208): 4
assistant: tool_calls=[add_one({})]
tool (call_00_VNMC2RAqE0eYJ8k1anFi8805): 5
assistant: 计数已从 0 增加到目标值 5。
```

这里也可以直观地看出，对话记录的结构：
- system
- user
- assistant
- tool
- ··· ···

## 8. Agent 与 LLM 的交互时序

```mermaid
sequenceDiagram
    autonumber
    participant U as 用户
    participant A as Agent / Harness
    participant L as LLM
    participant T as 工具

    U->>A: 提交目标 target
    A->>A: 初始化 messages（system + user）
    loop 每一轮，直到最终回复或达到 max_steps
        A->>L: 发送消息历史 messages 和 tools schema
        L-->>A: 返回 tool_calls 或最终回复
        A->>A: 追加 assistant 消息
        alt 没有 tool_calls
            A-->>U: 返回最终结果和消息历史
        else 有 tool_calls
            A->>T: 按名字和参数执行工具
            T-->>A: 返回工具结果
            A->>A: 追加带 tool_call_id 的 tool 消息
        end
    end
```


## 9. 小结

这一日完成了 harness 的骨架：

- **循环**：模型负责决策，harness 负责执行和更新状态，`max_steps` 防止死循环；
- **工具**：动作从循环里拆出去，按名字查找执行，工具错误变成可回传的观察；
- **消息**：完整历史是 harness 的状态，模型每轮读取历史再决策；
- **真实模型**：把模拟函数换成 HTTP 请求，解析与校验模型输出；
- **Tool Calling**：用 schema 描述工具，用 `tool_calls` 和 `tool_call_id` 配对调用与结果；
- **`add_one` / `add_two`**：模型可以在多个工具之间自主选择。

至此，harness 已经具备调用外部工具的基本能力，恭喜你，已经实现了一个简单的 harness。
