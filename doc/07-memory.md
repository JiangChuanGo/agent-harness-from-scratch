# 第 7 步：用 Memory 保存状态与断点恢复

前 6 课里，`count` 和 `messages` 只存在于当前 Python 进程的内存中。程序一旦退出或中途异常，进度就全部丢失；即使进程没退出，`max_steps` 用完后也只能重新从 `count=0` 开始。

第 6 课的上下文工程解决的是“每次发给模型多少历史”，而这一课的 **Memory** 解决的是“如何把 Agent 状态保存到磁盘，下次接着跑”：

- 把 `target`、`count`、`messages` 写入一个 JSON 状态文件；
- 启动时如果状态文件存在，就加载状态并继续执行；
- 每完成一轮工具调用后保存检查点，保证状态始终落在完整消息组边界上；
- 支持 `reset=True` 重新开始，以及目标不一致时拒绝恢复。

本课完整示例在 [`src/lessons/lesson_07_memory/`](../src/lessons/lesson_07_memory/)。

## 1. 配置模型

沿用前面的环境变量：

```bash
export LLM_BASE_URL="https://api.deepseek.com/v1"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-chat"
```

在项目根目录运行：

```bash
python3 -m src.lessons.lesson_07_memory.loop
```

演示使用临时目录里的状态文件，先只允许运行 2 轮，再从中断处恢复。输出类似：

```text
第一次运行（最多 2 轮）：
第 1 轮：上下文 2/2 条，count=0 → add_one({'amount': 1})
第 2 轮：上下文 4/4 条，count=1 → add_one({'amount': 1})
运行中断：已用完 2 轮，尚未收到最终回复（count=2）

从状态文件恢复：
第 1 轮：上下文 6/6 条，count=2 → add_one({'amount': 1})
第 2 轮：上下文 6/8 条，count=3 → add_one({'amount': 1})
第 3 轮：上下文 6/10 条，count=4 → add_one({'amount': 1})
第 4 轮：上下文 6/12 条，count=5 → 最终回复：完成，计数是 5。
最终结果：5
完整消息历史：13 条
状态文件记录：target=5，count=5，messages=13 条
```

注意第二次 `run()` 的轮次从 1 重新计数：`max_steps` 限制的是**单次 `run()` 调用**的轮数，恢复运行时会使用新的步数预算。

## 2. 状态文件里存什么

状态是一个普通 JSON 对象：

```json
{
  "target": 5,
  "count": 2,
  "messages": [
    {"role": "system", "content": "你是一个计数器 Agent。..."},
    {"role": "user", "content": "目标：5"},
    {"role": "assistant", "content": null, "tool_calls": [...]},
    {"role": "tool", "tool_call_id": "call_001", "content": "1"}
  ]
}
```

三个字段各有用途：

- `target`：记录这次任务的目标，恢复时用来检查调用方传入的目标是否一致；
- `count`：Agent 当前状态，恢复后从这里继续累加；
- `messages`：完整消息历史，恢复后继续追加，并由 `build_context()` 裁剪后发给模型。

## 3. `memory.py`：加载与保存

`load_state(path)` 的规则：

1. 文件不存在时返回 `None`，表示这是一次全新运行；
2. 文件存在但不是合法 JSON，抛出 `ValueError`；
3. 顶层必须是 JSON 对象；
4. `target` 和 `count` 必须是整数，且排除 `bool`（Python 里 `bool` 是 `int` 的子类）；
5. `messages` 必须是列表，且每个元素都是对象；
6. 返回只包含这三个字段的规范化字典。

`save_state(path, state)` 的规则：

1. 自动创建父目录；
2. 使用 UTF-8 和 `ensure_ascii=False`，保证中文消息可读；
3. 先写 `state.json.tmp`，再用 `replace()` 原子替换正式文件，避免写到一半时崩溃留下损坏文件。

## 4. `loop.py`：恢复与检查点

`run()` 新增两个参数：

```python
def run(
    target: int,
    max_steps: int = 10,
    max_context_messages: int = 6,
    memory_path: str | Path | None = None,
    reset: bool = False,
) -> tuple[int, list[dict]]:
```

启动逻辑：

- `memory_path is None` 或 `reset=True`：忽略已有文件，初始化 `count=0` 和新的 `messages`，并立刻保存一次初始状态；
- 状态文件不存在：同样初始化全新状态；
- 状态文件存在：校验 `state["target"] == target`，不一致直接抛出 `ValueError`，避免把两个不同目标的消息混在一起；一致则恢复 `count` 和 `messages`。

检查点只在**完整消息组边界**保存：

- 初始化完成后保存一次；
- 每轮所有 `tool_calls` 都执行完、所有 `tool` 结果都追加完后保存；
- 收到最终回复并追加 assistant 消息后保存。

不要在 `assistant(tool_calls)` 刚追加、`tool` 结果还没写入时保存。否则如果此时进程崩溃，恢复出来的历史会缺少对应 `tool` 消息，下一轮发送给模型时违反 Tool Calling 协议。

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
    Note over A,L: 第 1-3 课：mock_model 代替 LLM<br/>第 4 课：接入真实 LLM<br/>第 5 课：使用原生 Tool Calling<br/>第 6 课：按预算裁剪上下文<br/>第 7 课：保存状态，支持断点恢复
```

> 本课对应图中的第 7 课版本：在每轮完整消息组追加完成后，把 `target`、`count`、`messages` 写入状态文件；恢复运行时从状态文件加载，再继续进入循环。

## 6. 练习：实现 `load_state` 和 `save_state`

练习起点已经接好了 `loop.py`，只需要补全 `starter/memory.py` 中的两个函数：

1. `load_state(path)`
   - 文件不存在返回 `None`；
   - JSON 解析失败、顶层不是对象、缺少字段或字段类型不对，抛出 `ValueError`；
   - 返回 `{"target": ..., "count": ..., "messages": ...}`。
2. `save_state(path, state)`
   - 自动创建父目录；
   - 用 UTF-8 写入 JSON，保留中文可读；
   - 建议先写临时文件再替换正式文件。

- 练习起点：[`src/exercises/lesson_07_memory/starter/`](../src/exercises/lesson_07_memory/starter/)
- 参考答案：[`src/exercises/lesson_07_memory/solution/`](../src/exercises/lesson_07_memory/solution/)
- 运行参考答案：`python3 -m src.exercises.lesson_07_memory.solution.loop`
- 运行测试：`python3 -m unittest src.exercises.lesson_07_memory.test_solution`

测试完全离线：通过替换 `call_model` 并配合临时状态文件，验证缺失文件、保存与加载、非法状态校验、断点恢复、目标不一致和 `reset=True`，不需要真实 API Key。

下一步：第 8 课（待补充）。
