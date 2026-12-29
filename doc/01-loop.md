# 第 1 课：从硬编码循环到原生 Tool Calling

这一课把 Agent harness 最核心的一段路一次走完：从最简单的硬编码循环开始，把决策交给大模型，再用消息记录每一轮，最后引入原生 Tool Calling，让模型自主选择 `add_one` 或 `add_two` 完成计数任务。

完整示例在 [`src/lessons/lesson_01_loop/`](../src/lessons/lesson_01_loop/)。在项目根目录运行：

```bash
python3 -m src.lessons.lesson_01_loop.loop
```

离线演示默认使用模拟模型，不需要 API Key，输出：

```text
第 1 轮：count=0 → add_two({})
第 2 轮：count=2 → add_two({})
第 3 轮：count=4 → add_one({})
第 4 轮：count=5 → 最终回复：完成，计数是 5。
最终结果：5

消息历史：
system: 你是一个计数器 Agent。使用 add_one 或 add_two 工具把计数从 0 增加到用户给出的目标值。工具会返回新的计数。达到目标后不要继续调用工具，直接用一句话回复最终结果。
user: 目标：5
assistant: tool_calls=[add_two({})]
tool (call_001): 2
assistant: tool_calls=[add_two({})]
tool (call_002): 4
assistant: tool_calls=[add_one({})]
tool (call_003): 5
assistant: 完成，计数是 5。
```

配置好模型环境变量后，加上 `--live` 可以让真实大模型完成同一个任务：

```bash
export LLM_BASE_URL="https://api.deepseek.com"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-flash"
python3 -m src.lessons.lesson_01_loop.loop --live
```

## 1. 从硬编码循环开始

先看一个最简单的任务：从 0 数到 3。直接写代码就能解决：

```python
count = 0
while count < 3:
    count += 1
```

代码一目了然，但判断条件和执行动作都写死在程序里。如果任务是“报错清掉就停”“文件改完就停”，难道要为每个任务写一个 `while` 循环吗？

换个角度看这个循环：

- `count`：当前状态，记录已经数到多少；
- `count < 3`：判断什么时候结束；
- `count += 1`：执行动作，计数加 1。

Harness 的起点就是**决策和执行分开**：把“下一步做什么”的判断交给模型，循环本身只负责调用模型、执行动作和更新状态。

## 2. 加入模型决策

用一个函数模拟模型的决策：

```python
def mock_model(count: int, target: int) -> str:
    return "add_one" if count < target else "done"
```

把任务包装进 `run()`：

```python
def run(target: int, max_steps: int = 10) -> int:
    count = 0
    for step in range(1, max_steps + 1):
        action = mock_model(count, target)
        print(f"第 {step} 轮：count={count} → {action}")

        if action == "done":
            return count
        if action != "add_one":
            raise ValueError(f"未知动作：{action}")

        # 由 harness 执行动作，下一轮模型会看到新的 count。
        count += 1

    raise RuntimeError(f"已用完 {max_steps} 轮，尚未收到 done（count={count}）")
```

这个 `run()` 已经是最小的 harness：

1. 持有状态 `count`，初始值为 0；
2. 每轮调用模型做决策，模型只会返回 `add_one` 或 `done`；
3. 返回 `done` 就结束循环并返回当前计数；返回 `add_one` 就给 `count` 加 1；未知动作抛出 `ValueError`；
4. 用 `max_steps` 限制循环次数，即使模型一直不说 `done`，程序也能停下来。

这里也埋着一个重要区别：**模型说完成，不等于目标真的达成**。如果把 `mock_model` 改成计数达到 2 就提前返回 `done`，当 `target=3` 时程序会返回 2。模型可能误判，所以后续需要工具结果、校验和权限等机制约束它，而不能只听模型的口头汇报。

## 3. 把动作变成工具

硬编码的 `count += 1` 只能做一件事。把动作移出循环，定义成工具，并登记到注册表：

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

模型不再直接改状态，而是返回工具名和参数：

```python
{"tool": "add_one", "arguments": {}}
{"tool": "add_two", "arguments": {}}
{"tool": "done", "arguments": {}}
```

Harness 按名字查找并执行：

```python
def execute_tool(name: str, count: int, arguments: dict[str, int]) -> int:
    tool = TOOLS.get(name)
    if tool is None:
        raise ValueError(f"未知工具：{name}")
    try:
        return tool(count, **arguments)
    except TypeError as exc:
        raise ValueError(f"工具 {name} 的参数不合法：{arguments}") from exc
```

循环里不再出现加法，只剩下“决策 → 分发 → 执行 → 更新状态”。模型提议，harness 执行：工具是否合法、如何执行、状态怎么更新，都由 harness 决定。以后加入 `read_file`、`run_shell`、`search`，循环本身也不需要改动。

## 4. 用消息记录每一轮

前两步里，`run()` 直接把 `count` 传给模型，模型只知道“现在是几”，不知道之前做过什么。把每一轮交互记录成消息：

| 角色 | 含义 |
| --- | --- |
| `system` | 给模型的规则和任务说明 |
| `user` | 用户提出的目标 |
| `assistant` | 模型作出的决定 |
| `tool` | 工具执行后的观察结果 |

```python
messages = [
    {"role": "system", "content": "用工具把计数增加到目标值。"},
    {"role": "user", "content": "5"},
]
```

每一轮：

1. 模型读取完整消息历史，决定下一步动作；
2. harness 把模型的决定追加为一条 `assistant` 消息；
3. 如果模型给出最终回复，循环结束并返回完整历史；
4. 否则执行工具，把结果追加为一条 `tool` 消息；
5. 下一轮模型看到的是变长后的完整历史。

消息历史本身就是 harness 维护的状态。调试时可以完整回放一轮对话，后面的上下文管理、记忆和真实模型接入，也都会围绕消息列表展开。

工具执行出错时，不必让整个程序崩溃。捕获 `ValueError` 后，把 `错误：...` 作为工具结果写回历史，模型下一轮就能看到错误并尝试修正：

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

## 5. 接入真实大模型

接入真实模型时，harness 的结构不变，只是把 `mock_model()` 换成 HTTP 请求。[`client.py`](../src/lessons/lesson_01_loop/client.py) 只使用 Python 标准库请求 OpenAI 兼容的 Chat Completions API：

1. 从环境变量读取 `LLM_BASE_URL`、`LLM_API_KEY` 和 `LLM_MODEL`；
2. 向 `{LLM_BASE_URL}/chat/completions` 发送 POST 请求，请求体包含 `model`、`messages` 和 `temperature: 0`；
3. 返回 `choices[0].message`；
4. 对缺少密钥、HTTP 错误、网络错误和异常响应格式给出可读的 `RuntimeError`。

如果模型只返回纯文本动作，就需要提示词约定加解析校验：

```python
def parse_action(text: str) -> str:
    action = text.strip().strip("`").strip().lower()
    if action not in {"add_one", "done"}:
        raise ValueError(f"模型返回了无法识别的动作：{text!r}")
    return action
```

真实模型不一定每次都严格遵循格式，可能回复 `"maybe"` 或一整段解释。更稳妥的做法是捕获解析错误，把模型原始回复追加为 `assistant` 消息，再追加一条纠正消息要求它重试；非法回复同样消耗一轮，`max_steps` 仍然能防止死循环。

在还没引入原生 Tool Calling 时，工具观察结果只能包装成普通 `user` 消息，例如 `工具结果：count=1`。原因是真实 Chat Completions API 里的 `role: "tool"` 属于原生 Tool Calling 协议：它必须带 `tool_call_id`，并对应前一条 `assistant` 消息里的 `tool_calls`。只发 `{"role": "tool", "content": "1"}` 会被严格的服务端拒绝。协议里的角色名有严格语义，不能因为“这是工具产生的内容”就随意使用。

## 6. 引入原生 Tool Calling 协议

原生 Tool Calling 把上面的约定变成结构化协议：

- harness 通过 `tools` 参数把工具说明书发给模型；
- 模型返回结构化的 `tool_calls` 数组；
- harness 执行工具，并用带 `tool_call_id` 的 `tool` 消息回传结果；
- 模型收到工具结果后继续决策，直到返回不带 `tool_calls` 的最终回复。

### 工具 schema

[`tools.py`](../src/lessons/lesson_01_loop/tools.py) 中的 `TOOL_SCHEMAS` 告诉模型有哪些工具、参数是什么：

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

也可能返回最终回复：

```json
{"role": "assistant", "content": "完成，计数是 5。"}
```

### 执行并回传

每一轮的核心流程：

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

## 7. 改写 `add_one` 并增加 `add_two`

最早的 `add_one(count, amount=1)` 把“加多少”做成参数，模型只会在一个工具里传不同数字。这里把两个动作拆成两个明确的工具：

```python
def add_one(count: int) -> int:
    """返回计数加 1 后的值。"""
    return count + 1


def add_two(count: int) -> int:
    """返回计数加 2 后的值。"""
    return count + 2
```

这样模型面对的不再是“一个工具加一个数字参数”，而是“从多个工具中选择更合适的那个”：

- 距离目标还差 2 或更多时，调用 `add_two`；
- 只差 1 时，调用 `add_one`；
- 达到目标后不再调用工具，直接回复最终结果。

离线演示里的 `mock_model()` 按这个规则返回原生 `tool_calls`；`--live` 则把同样的 `TOOL_SCHEMAS` 交给真实模型，由模型自己选择。无论哪种模型，harness 的主循环完全一样：

```python
for step in range(1, max_steps + 1):
    assistant = call_model(messages, tools=TOOL_SCHEMAS) if live else mock_model(messages)
    messages.append(assistant)
    tool_calls = assistant.get("tool_calls") or []

    if not tool_calls:
        return count, messages

    for tool_call in tool_calls:
        function = tool_call["function"]
        name = function["name"]
        tool_call_id = tool_call["id"]
        try:
            arguments = parse_arguments(function.get("arguments", "{}"))
            count = execute_tool(name, count, arguments)
        except ValueError as exc:
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call_id,
                "content": f"错误：{exc}",
            })
            continue
        messages.append({
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": str(count),
        })
```

对照输出可以看到，目标为 5 时模型做了三次加法、四次决策：

```text
第 1 轮：count=0 → add_two({})
第 2 轮：count=2 → add_two({})
第 3 轮：count=4 → add_one({})
第 4 轮：count=5 → 最终回复：完成，计数是 5。
```

日志打印的是**执行之前**的计数。模型并没有亲自执行加法，它只是每轮看一眼前面的工具结果，然后决定调用哪个工具或结束。`max_steps` 统计的是决策次数；目标为 3、`max_steps=2` 时会在收到最终回复前用完轮数并抛出 `RuntimeError`，而 `max_steps=3` 可以正常返回 3。

## 8. Agent 与 LLM 的交互时序

把本课放回完整课程中，Agent（harness）与 LLM 的交互可以概括为下面的时序：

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
    Note over A,L: 第 1 课：循环、消息与原生 Tool Calling<br/>第 2 课：按预算裁剪上下文<br/>第 3 课：长期记忆与记忆注入<br/>第 4 课：执行权限控制<br/>第 5 课：计划与任务跟踪<br/>第 6 课：子 Agent 任务委派<br/>第 7-8 课：组合 Harness 与交互回放<br/>第 9-14 课：流式、压缩、恢复、技能、MCP 与评测
```

> 本课对应图中的原生 Tool Calling 版本：`mock_model()` 与 `--live` 都返回带 `tool_calls` 的 assistant 消息；工具结果以带 `tool_call_id` 的 `tool` 消息回传。

## 9. 小结

这一课完成了 harness 的骨架：

- **循环**：模型负责决策，harness 负责执行和更新状态，`max_steps` 防止死循环；
- **工具**：动作从循环里拆出去，按名字查找执行，工具错误变成可回传的观察；
- **消息**：完整历史是 harness 的状态，模型每轮读取历史再决策；
- **真实模型**：把模拟函数换成 HTTP 请求，解析与校验模型输出；
- **Tool Calling**：用 schema 描述工具，用 `tool_calls` 和 `tool_call_id` 配对调用与结果；
- **`add_one` / `add_two`**：模型可以在多个工具之间自主选择。

至此，harness 已经具备调用外部工具的基本能力。下一步的问题是：工具调用会让历史迅速膨胀，输入装不下时怎么办？见[第 2 课：上下文工程](02-context.md)。
