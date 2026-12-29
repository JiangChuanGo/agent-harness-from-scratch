# 第 3 课：用 Memory 让 Agent 拥有长期记忆

从本课开始，调用者把自然语言任务交给 Harness。对照第 2 课的 `run(target: int)` 与本课的 `run(user_message: str, ...)`：原先程序将整数包装为计数目标，现在用户原话进入 user 消息。试着先说“请记住我喜欢简洁回答”，再开启一次新对话问“我喜欢怎样的回答？”。两次运行共用记忆文件，第二次无需提供目标数字。

第 2 课的上下文工程解决的是“每次发给模型多少历史”：完整消息历史还在，但超出预算的部分不会发给模型。消息历史仍然是**短期记忆**，进程结束后就消失了。

这一课的 **Memory** 解决的是“如何让 Agent 拥有长期记忆”：

- 把用户的名字、偏好等值得长期保留的信息保存到 JSON 记忆文件；
- 模型通过 `remember` 工具主动写入记忆；
- harness 在每轮调用模型前，把长期记忆注入 system prompt；
- 下次启动时自动加载记忆，即使是一次全新的对话也能用上之前记住的信息。

本课完整示例在 [`src/lessons/lesson_03_memory/`](../src/lessons/lesson_03_memory/)。

## 1. 配置模型

沿用前面的环境变量：

```bash
export LLM_BASE_URL="https://api.deepseek.com"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-flash"
```

在项目根目录运行：

```bash
python3 -m src.lessons.lesson_03_memory.loop
```

演示使用临时目录里的记忆文件，先进行一轮对话写入记忆，再开始一次全新对话读取记忆。输出类似（模型具体调用次数和回复内容可能不同）：

```text
第一次对话：写入长期记忆
第 1 轮：上下文 2/2 条，长期记忆 0 条 → remember({"key": "用户名字", "value": "小明"})
  -> 已记住：用户名字=小明
第 1 轮：上下文 2/2 条，长期记忆 1 条 → remember({"key": "回答偏好", "value": "简洁"})
  -> 已记住：回答偏好=简洁
第 2 轮：上下文 5/5 条，长期记忆 2 条 → 最终回复：好的，我记住了。
回答：好的，我记住了。

第二次对话：从长期记忆读取
第 1 轮：上下文 2/2 条，长期记忆 2 条 → 最终回复：你叫小明，回答偏好是简洁。
回答：你叫小明，回答偏好是简洁。

当前长期记忆：
长期记忆：
- 用户名字：小明
- 回答偏好：简洁
```

第二次对话的 `messages` 是全新的，只有 `system` 和新的 `user` 消息；但 harness 在调用模型前把长期记忆拼进了 `system` 消息，所以模型仍然知道用户叫小明、偏好简洁。

## 2. 短期记忆与长期记忆

- **短期记忆**：当前对话的 `messages`。它参与上下文裁剪，受 `max_context_messages` 预算限制。
- **长期记忆**：独立于对话消息之外的键值存储，保存在 `memory.json` 中。它不占用消息历史预算，而是在每轮调用模型前被格式化并注入 `system` 消息。

两者配合：

1. 对话过程中，模型发现值得记住的信息，调用 `remember` 工具；
2. harness 执行工具，把 `key: value` 写入 `MemoryStore` 并立即保存到文件；
3. 下一轮调用模型前，`memory.render()` 生成“长期记忆”文本，追加到 `system` 消息；
4. 下次运行程序时，`MemoryStore` 从文件加载记忆，新的对话也能使用这些信息。

## 3. `tools.py`：给模型一个 `remember` 工具

`TOOL_SCHEMAS` 只暴露一个工具：

```json
{
  "type": "function",
  "function": {
    "name": "remember",
    "description": "把用户的名字、偏好等值得长期记住的信息保存到长期记忆。",
    "parameters": {
      "type": "object",
      "properties": {
        "key": {"type": "string", "description": "记忆的键，例如：用户名字、回答偏好。"},
        "value": {"type": "string", "description": "要记住的内容。"}
      },
      "required": ["key", "value"]
    }
  }
}
```

模型只负责决定“记什么”，真正写入哪里、如何持久化由 harness 控制。

## 4. `memory.py`：`MemoryStore`

`MemoryStore` 管理一个 `dict[str, str]`：

- `__init__(path=None)`：记录文件路径并调用 `load()`；`path=None` 时只保存在内存中；
- `load()`：文件不存在时保持空字典；否则读取 JSON，并校验顶层是对象、键和值都是字符串；
- `save()`：自动创建父目录，以 UTF-8 和 `ensure_ascii=False` 写入，先写 `.tmp` 再原子替换；
- `remember(key, value)`：去除首尾空白，拒绝空 key 或空 value，更新后立即 `save()`；
- `render()`：没有记忆返回空字符串，否则生成：

```text
长期记忆：
- 用户名字：小明
- 回答偏好：简洁
```

## 5. `context.py`：注入长期记忆

`build_context()` 仍然负责短期上下文的预算裁剪。新增的 `inject_memory()` 只做一件事：把长期记忆追加到 `system` 消息末尾，并且不修改原来的消息对象：

```python
def inject_memory(context: list[dict], memory_text: str) -> list[dict]:
    if not memory_text:
        return context
    if not context or context[0]["role"] != "system":
        raise ValueError("上下文的第一条必须是 system 消息")

    system = dict(context[0])
    system["content"] = f"{system.get('content', '')}\n\n{memory_text}".strip()
    return [system, *context[1:]]
```

注意：长期记忆只注入**发给模型的 `context`**，不会写回 `messages`。这样消息历史里不会反复堆积同一份记忆。

## 6. `loop.py`：带记忆的循环

每一轮：

1. `build_context(messages, max_context_messages)` 裁剪短期上下文；
2. `inject_memory(context, memory.render())` 把长期记忆拼到 system 消息；
3. 调用模型并追加 assistant 消息；
4. 如果模型返回 `remember` 工具调用：
   - 解析参数，调用 `memory.remember(key, value)`；
   - 追加带 `tool_call_id` 的 `tool` 消息，内容为 `已记住：key=value`；
   - 工具参数错误或未知工具不会让程序崩溃，而是把 `错误：...` 作为工具结果回传给模型；
5. 没有 `tool_calls` 时返回最终回复和消息历史。

`run()` 的签名：

```python
def run(
    user_message: str,
    max_steps: int = 5,
    max_context_messages: int = 6,
    memory_path: str | Path | None = None,
) -> tuple[str, list[dict]]:
```

每次 `run()` 都会重新创建 `MemoryStore(memory_path)`，因此会从磁盘加载之前保存的长期记忆，但 `messages` 是全新的对话。

## 7. Agent 与 LLM 的交互时序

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
    Note over A,L: 第 1 课：循环、消息与原生 Tool Calling<br/>第 2 课：按预算裁剪上下文<br/>第 3 课：长期记忆与记忆注入<br/>第 4 课：执行权限控制<br/>第 5 课：计划与任务跟踪<br/>第 6 课：子 Agent 任务委派<br/>第 7-8 课：组合 Harness 与交互回放<br/>第 9-14 课：流式、压缩、恢复、技能、MCP 与评测
```

> 本课对应图中的第 3 课版本：`A->>L` 之前，harness 先读取长期记忆并注入 system 消息；当模型调用 `remember` 工具时，`A->>T` 实际执行的是写入 `MemoryStore` 并持久化到 JSON 文件。

下一步：[第 4 课：Permission](04-permission.md)。
