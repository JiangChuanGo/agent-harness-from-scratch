# 第 10 步：用 SubAgent 实现任务委派与协作

当任务变复杂时，把所有中间过程都塞进主 Agent 的上下文会让历史迅速膨胀，也容易让模型混淆当前目标。第 10 课引入 **SubAgent（子 Agent）**：

- 主 Agent 通过 `delegate(task)` 工具把独立子任务委派出去；
- 每个子 Agent 使用**全新的消息上下文**，只看到自己的 `system` 和子任务描述；
- 子 Agent 有自己的工具集（只有 `add`，没有 `delegate`）和步数预算；
- 子 Agent 只把最终结果返回给主 Agent，内部消息不进入主 Agent 的历史；
- 子 Agent 失败或超过步数时，主 Agent 收到 `错误：...` 工具结果，可以继续决策。

本课完整示例在 [`src/lessons/lesson_10_subagent/`](../src/lessons/lesson_10_subagent/)。

## 1. 配置模型

沿用前面的环境变量：

```bash
export LLM_BASE_URL="https://api.deepseek.com"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-flash"
```

在项目根目录运行：

```bash
python3 -m src.lessons.lesson_10_subagent.loop
```

演示任务是“分别计算 2+3 和 4+5，然后相加”。输出类似（模型具体调用顺序可能不同）：

```text
第 1 轮：delegate({"task": "计算 2+3"})
[委派] 计算 2+3
  [子 Agent 第 1 轮] add({"a": 2, "b": 3})
    -> 5
  [子 Agent 第 2 轮] 最终回复：5
[子 Agent 返回] 5
  -> 子 Agent 结果：5
第 2 轮：delegate({"task": "计算 4+5"})
[委派] 计算 4+5
  [子 Agent 第 1 轮] add({"a": 4, "b": 5})
    -> 9
  [子 Agent 第 2 轮] 最终回复：9
[子 Agent 返回] 9
  -> 子 Agent 结果：9
第 3 轮：add({"a": 5, "b": 9})
  -> 14
第 4 轮：最终回复：14
最终结果：14
```

主 Agent 的完整消息历史里只有：

```text
system: 你是一个主 Agent...
user: 请分别计算 2+3 和 4+5，然后把两个结果相加。
assistant: tool_calls=[delegate({"task": "计算 2+3"})]
tool: 子 Agent 结果：5
assistant: tool_calls=[delegate({"task": "计算 4+5"})]
tool: 子 Agent 结果：9
assistant: tool_calls=[add({"a": 5, "b": 9})]
tool: 14
assistant: 14
```

子 Agent 内部的 `add` 调用和工具结果不会出现在主 Agent 历史里，这就是**上下文隔离**。

## 2. `tools.py`：加法与委派工具

- `add(a, b)`：计算两个整数之和，主 Agent 和子 Agent 都可以使用；
- `delegate(task)`：只出现在主 Agent 的 schema 中，子 Agent 的工具列表只有 `add`。

因此 `PARENT_TOOL_SCHEMAS = [ADD_SCHEMA, DELEGATE_SCHEMA]`，`CHILD_TOOL_SCHEMAS = [ADD_SCHEMA]`。子 Agent 看不到 `delegate`，避免无限递归委派。

## 3. `subagent.py`：隔离的子 Agent 循环

`run_subagent(task, max_steps=5, max_context_messages=4)`：

1. 创建全新的消息列表：`system`（子 Agent 专用提示）+ `user`（子任务描述）；
2. 每轮用 `build_context()` 裁剪上下文，并只发送 `CHILD_TOOL_SCHEMAS`；
3. 模型返回 `add` 调用时执行工具，把结果作为 `tool` 消息追加；
4. 工具名错误或参数错误不会崩溃，而是以 `错误：...` 作为工具结果回传；
5. 没有 `tool_calls` 时返回 assistant 的 `content`；
6. 用完 `max_steps` 仍无最终回复时抛出 `RuntimeError`。

子 Agent 的函数不接收父 Agent 的 `messages`，所以它无法看到父 Agent 的历史，也不返回自己的内部消息。

## 4. `loop.py`：主 Agent 的委派处理

主 Agent 的工具执行逻辑：

- `add`：直接执行并返回结果；
- `delegate`：校验 `task` 非空，打印委派日志，调用 `run_subagent(task)`，返回 `子 Agent 结果：{result}`；
- 如果子 Agent 抛出 `RuntimeError`（例如步数用尽），主 Agent 捕获后把 `错误：...` 作为工具结果回传，继续下一轮。

主 Agent 的 `messages` 只记录委派调用和返回结果，不会混入子 Agent 的内部消息。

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

> 本课对应图中的第 10 课版本：当主 Agent 调用 `delegate` 工具时，`A->>T` 实际启动一个拥有独立 `messages`、独立工具集和独立步数预算的子 Agent；子 Agent 完成后只把最终结果作为工具观察消息返回给主 Agent。

## 6. 练习：实现 `run_subagent`

练习起点已经接好了主 Agent 的 `loop.py`、工具和客户端，只需要补全 `starter/subagent.py` 中的 `run_subagent`：

1. 创建独立消息列表 `[system, user(task)]`；
2. 每轮调用 `call_model(context, tools=CHILD_TOOL_SCHEMAS)`；
3. 只支持 `add` 工具，参数错误或未知工具以 `错误：...` 作为 `tool` 消息回传；
4. 没有 `tool_calls` 时返回 assistant 的 `content`；
5. 用完 `max_steps` 仍无最终回复时抛出 `RuntimeError`。

- 练习起点：[`src/exercises/lesson_10_subagent/starter/`](../src/exercises/lesson_10_subagent/starter/)
- 参考答案：[`src/exercises/lesson_10_subagent/solution/`](../src/exercises/lesson_10_subagent/solution/)
- 运行参考答案：`python3 -m src.exercises.lesson_10_subagent.solution.loop`
- 运行测试：`python3 -m unittest src.exercises.lesson_10_subagent.test_solution`

测试完全离线：通过分别替换父 Agent 和子 Agent 的 `call_model`，验证子 Agent 上下文隔离、`add` 工具调用、错误回传、步数限制、父 Agent 委派聚合以及子 Agent 失败处理，不需要真实 API Key。

至此 10 个阶段完成：从最小循环一路构建到带工具、消息、真实 LLM、Tool Calling、上下文裁剪、长期记忆、权限控制、计划和子 Agent 的 harness。后续可以把这些能力整理进 `src/agent_harness_from_scratch/`，形成完整可复用的包。
