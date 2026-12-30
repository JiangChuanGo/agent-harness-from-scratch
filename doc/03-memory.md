# 第 3 天：Memory 长期记忆

用户对工作的评价是个性化的，harness 需要将用户的个性化要求长期记忆，而不是每次都由用户不断重申。比如用户说：“请记住：我叫小明，回答尽量简短。” 结束对话以后，用户重新开启对话，harness 也应当知道用户的姓名=“小明”，回答偏好=“简短”。

能不能直接使用 harness 的 history 数组呢？history 保存在内存中，harness 进程重启以后就会丢失。当然，我们也可以将 history 保存到文件中，下次启动时重新加载。但是，history 记录的是某一次任务的完整执行过程，其中包含大量与其他任务无关的信息。例如，用户上一次让 harness 从 0 数到 5，这些加法操作对下一次任务可能毫无意义。

而用户的姓名、兴趣、回答风格偏好等信息，在不同任务之间依然有效。因此，我们可以将这些值得长期保留的信息单独提取出来，持久化到文件中，在每次新任务开始时提供给 LLM。这就是长期记忆（Memory）。

我们给 Harness 加一个 JSON 文件。第一段对话里，模型通过工具请求保存名字和偏好。新对话开始时，Harness 从文件里读回这两条信息，发送给 LLM 的 `system` 信息中就带上它们，LLM 就知道用户的信息了。

## 第一次对话：更新记忆

前面的 harness 只能完成 “数数” 功能，看起来不太像一个有 “智能” 的工具。现在我们将用户的自然语言作为参数，入口从 `run(target=5)` 变成了 `run(user_message, memory_path=...)`，用户的原话直接作为 `user` 消息，用户可以真正的与 harness “对话”，而非局限于特定的任务。

既然长期记忆需要 harness 读写文件，我们就增加一个工具 `remember`，接受 2 个参数：
- key：信息类型
- value：信息内容

和之前的 `add_one` 工具类似，只需要在 `system` 消息中告知 LLM `remember` 工具的用法和参数。在编写系统提示时，告诉 LLM：”遇到值得长期保留的名字或偏好时，可以调用 `remember` 工具”。

见 [tools.py](../src/days/day_03_memory/tools.py)。

例如，LLM 可以为用户名建议这样一次调用：

```text
remember(key="user_name", value="小明")
```

Harness 收到调用后，解析参数、检查类型，再执行 `memory.remember(key, value)`。等保存成功，Harness 才向当前对话追加带有相同 `tool_call_id` 的工具结果：`已记住：user_name=小明`的 history。

我们用一个 Python 字典保存长期记忆，每次调用 `remember` 时更新字典，然后将整个字典写入 JSON 文件。

```python
def remember(self, key: str, value: str) -> None:
    self.entries[key] = value
    self.save()
```

Python 字典天然支持同名覆盖。例如，用户之前要求回答简短，后来又要求详细回答：

```python
memory.remember("answer_style", "简短")
memory.remember("answer_style", "详细")
```

最终 `answer_style` 的值为 `"详细"`。这样就实现了长期记忆的新增和更新。

完成对话以后，打开记忆文件，其中包含用户姓名和偏好两条信息：

```json
{
  "user_name": "小明",
  "answer_style": "简短"
}
```

> 这里有一个潜在的问题，如果简单的由 LLM 自行决定 `key` 可能出现这样的问题：记忆中会出现多个同义词 key，例如 “回答偏好”、“回答风格”，这会让 LLM 不知道该采用哪一个。我们可以让 harness 将所有已有 `key` 都提供给 LLM，让其自行避免冲突；或者可以采用更简单的方案，使用确定的 key。示例中采用简化的固定 `key`，harness 只记录 `user_name` 和 `answer_style`。

## 第二次对话：回忆

第二次调用 `run()` 时，Harness 用同一路径创建新的 `MemoryStore`，尝试从磁盘上的文件 “回忆” 信息，并将这些记忆注入到 context，告知 LLM。

```python
context = build_context(messages, max_context_messages)
context = inject_memory(context, memory.render())
assistant = call_model(context, tools=TOOL_SCHEMAS)
```


![注入前后各有两条消息，system 追加 user_name 和 answer_style，user 问题保持原样](images/memory-injection.svg)

用户提问 “我的名字和回答偏好是什么？”，首轮输入只有两条消息，模型已经有足够的信息回答：


```mermaid
sequenceDiagram
    participant H as Harness
    participant L as 模型
    participant F as memory.json
    Note over H,F: 第一次对话 · 保存姓名和回答偏好
    H->>L: 第 1 轮，发送系统规则和用户原话
    L-->>H: 一条 assistant 消息，包含两次 remember 调用
    H->>H: 将 assistant 消息追加到历史
    H->>F: 写入 user_name = 小明
    H->>H: 追加第一条 tool 消息，确认姓名已保存
    H->>F: 写入 answer_style = 尽量简短
    H->>H: 追加第二条 tool 消息，确认偏好已保存
    H->>H: 将两条记忆注入本轮 system 消息
    H->>L: 第 2 轮，发送含两条工具结果的 5 条消息
    L-->>H: 好的，小明。
    Note over H,F: 第二次对话 · 用户询问姓名和回答偏好
    H->>F: 从同一路径读取记忆
    F-->>H: user_name = 小明，answer_style = 尽量简短
    H->>H: 将两条记忆注入新对话的 system 消息
    H->>L: 第 1 轮，发送 system 和 user 两条消息
    L-->>H: 你叫小明，回答风格是尽量简短。
```

## 完整示例

长期记忆保存在项目根目录的 `memory.json` 文件中。首次运行时，Harness 会自动创建该文件。再次运行时，Harness 会加载已有记忆，因此第一次对话开始前就可能看到记忆注入信息。

如果希望从空白记忆开始演示，可以删除 `memory.json` 文件。

在项目根目录沿用前两天的模型配置，运行完整演示：

```bash
$ python3 -m src.days.day_03_memory.loop
第一次对话：写入长期记忆
第 1 轮：上下文 2/2 条，长期记忆 0 条 → remember({"key": "user_name", "value": "小明"})
  -> 已记住：user_name=小明
第 1 轮：上下文 2/2 条，长期记忆 1 条 → remember({"key": "answer_style", "value": "尽量简短"})
  -> 已记住：answer_style=尽量简短
已注入长期记忆：
- user_name：小明
- answer_style：尽量简短
第 2 轮：上下文 5/5 条，长期记忆 2 条 → 最终回复：好的，小明。
回答：好的，小明。

完整消息历史：
system: 你是一个有长期记忆的助手。请直接回答用户的问题。用户提供姓名或回答风格时，分别用 user_name 或 answer_style 调用 remember 保存。
user: 请记住：我叫小明，回答尽量简短。
assistant: tool_calls=[remember({"key": "user_name", "value": "小明"}), remember({"key": "answer_style", "value": "尽量简短"})]
tool (call_00_U7HRJyolGABPcQ2w0LmH2671): 已记住：user_name=小明
tool (call_01_ik9Yw2iDY4enSYId42Q17873): 已记住：answer_style=尽量简短
assistant: 好的，小明。

第二次对话：从长期记忆读取
已注入长期记忆：
- user_name：小明
- answer_style：尽量简短
第 1 轮：上下文 2/2 条，长期记忆 2 条 → 最终回复：你叫小明，回答风格是尽量简短。
回答：你叫小明，回答风格是尽量简短。

当前长期记忆：
长期记忆：
- user_name：小明
- answer_style：尽量简短

完整消息历史：
system: 你是一个有长期记忆的助手。请直接回答用户的问题。用户提供姓名或回答风格时，分别用 user_name 或 answer_style 调用 remember 保存。
user: 我的名字和回答偏好是什么？
assistant: 你叫小明，回答风格是尽量简短。
```

至此，我们实现了一个非常简单的长期记忆机制。LLM 负责判断哪些信息值得记住，Harness 负责保存、加载，并在每轮调用 LLM 前将记忆注入 context。

当然，这个实现还有明显的局限性：

- 只能记住预先定义的几种信息。
- 每次都将全部记忆注入 context，随着记忆增多，会占用越来越多的 token。
- 缺少主动遗忘机制，用户无法通过对话删除已经保存的记忆。