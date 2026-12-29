# 第 5 课：用 Planning 完成复杂的多步骤任务

单轮工具调用适合简单任务，但多步骤任务需要 Agent 知道“现在做到哪一步、下一步是什么”。本课给 harness 增加一个**显式计划**：

- 模型先用 `set_plan` 把任务拆成步骤；
- 每完成一步，用 `complete_step` 标记；
- harness 每轮把当前计划注入 `system` 消息，即使历史消息被上下文裁剪，计划也不会丢；
- 计划状态由 `Plan` 类维护，模型只能通过工具修改。

本课完整示例在 [`src/lessons/lesson_05_planning/`](../src/lessons/lesson_05_planning/)。

## 1. 配置模型

沿用前面的环境变量：

```bash
export LLM_BASE_URL="https://api.deepseek.com"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-flash"
```

在项目根目录运行：

```bash
python3 -m src.lessons.lesson_05_planning.loop
```

演示把计数从 0 加到 3。输出类似（模型具体步骤划分可能不同）：

```text
第 1 轮：上下文 2/2 条，count=0 → set_plan({"steps": ["把计数加到 1", "把计数加到 2", "把计数加到 3"]})
  -> 计划已更新：3 步
第 2 轮：上下文 4/4 条，count=0 → add_one({})
  -> 1
第 2 轮：上下文 4/4 条，count=1 → complete_step({"index": 1})
  -> 步骤 1 已完成
第 3 轮：上下文 5/7 条，count=1 → add_one({})
  -> 2
第 3 轮：上下文 5/7 条，count=2 → complete_step({"index": 2})
  -> 步骤 2 已完成
第 4 轮：上下文 5/10 条，count=2 → add_one({})
  -> 3
第 4 轮：上下文 5/10 条，count=3 → complete_step({"index": 3})
  -> 步骤 3 已完成
第 5 轮：上下文 5/13 条，count=3 → 最终回复：完成，计数是 3。
最终结果：3
```

模型在最后一轮看到的 `system` 消息末尾会包含：

```text
当前计划：
1. [x] 把计数加到 1
2. [x] 把计数加到 2
3. [x] 把计数加到 3
```

## 2. `plan.py`：显式计划状态

`Plan` 只保存步骤文本和完成标记：

```python
class Plan:
    def __init__(self) -> None:
        self.steps: list[dict] = []
```

三个核心方法：

- `set_steps(steps)`：校验 `steps` 是非空列表且每项是非空字符串，去除首尾空白后覆盖计划，所有步骤初始为未完成；
- `complete_step(index)`：`index` 从 1 开始，校验整数范围（排除 `bool`），把对应步骤标记为完成；
- `render()`：没有计划返回空字符串，否则生成 `当前计划：\n1. [ ] ...\n2. [x] ...`；
- `completed` 属性：计划非空且所有步骤都完成时返回 `True`。

## 3. `tools.py`：计划工具

在原有 `add_one` 之外新增两个工具 schema：

- `set_plan(steps: string[])`：制定或覆盖计划；
- `complete_step(index: integer)`：把第 `index` 步标记为完成。

模型只能通过这些工具修改计划，harness 负责校验参数和更新 `Plan`。

## 4. `context.py`：把计划注入上下文

`build_context()` 继续负责短期消息裁剪。新增 `inject_plan(context, plan_text)`：

```python
def inject_plan(context: list[dict], plan_text: str) -> list[dict]:
    if not plan_text:
        return context
    if not context or context[0]["role"] != "system":
        raise ValueError("上下文的第一条必须是 system 消息")

    system = dict(context[0])
    system["content"] = f"{system.get('content', '')}\n\n{plan_text}".strip()
    return [system, *context[1:]]
```

计划只注入发给模型的 `context`，不写回 `messages`，所以不会在消息历史里重复堆积。

## 5. `loop.py`：带计划的循环

每一轮：

1. `build_context(messages, max_context_messages)` 裁剪短期上下文；
2. `inject_plan(context, plan.render())` 把当前计划追加到 system 消息；
3. 调用模型并追加 assistant 消息；
4. 执行工具调用：
   - `add_one`：更新 `count`，返回新计数；
   - `set_plan`：校验并更新计划，返回 `计划已更新：N 步`；
   - `complete_step`：标记步骤完成，返回 `步骤 N 已完成`；
   - 参数错误或未知工具不会崩溃，而是把 `错误：...` 作为工具结果回传；
5. 没有 `tool_calls` 时返回最终计数和消息历史。

`run()` 的签名：

```python
def run(
    target: int,
    max_steps: int = 12,
    max_context_messages: int = 6,
) -> tuple[int, list[dict]]:
```

## 6. Agent 与 LLM 的交互时序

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

> 本课对应图中的第 5 课版本：`A->>L` 之前，harness 把 `Plan.render()` 注入 system 消息；当模型调用 `set_plan` 或 `complete_step` 时，`A->>T` 实际更新的是 harness 持有的计划状态。

下一步：[第 6 课：SubAgent](06-subagent.md)。
