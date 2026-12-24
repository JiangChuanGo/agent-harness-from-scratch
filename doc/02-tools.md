# 第 2 步：把动作变成工具

第 1 课里，`run()` 自己写死了 `count += 1`。这一课把加法从循环里移出去：模型只给出**工具名和参数**，harness 负责查找并执行工具。

本课完整示例在 [`src/lessons/lesson_02_tools/`](../src/lessons/lesson_02_tools/)。在项目根目录运行：

```bash
python3 -m src.lessons.lesson_02_tools.loop
```

输出：

```text
第 1 轮：count=0 → add_one({'amount': 1})
第 2 轮：count=1 → add_one({'amount': 1})
第 3 轮：count=2 → add_one({'amount': 1})
第 4 轮：count=3 → done({})
最终结果：3
```

## 1. 工具定义在 `src/lessons/lesson_02_tools/tools.py`

```python
def add_one(count: int, amount: int = 1) -> int:
    return count + amount

TOOLS = {
    "add_one": add_one,
}
```

这里有三个角色：

- `add_one` 是真正会做事的函数。它接收旧计数和参数，返回新计数。
- `TOOLS` 是工具注册表。harness 通过字符串 `"add_one"` 找到对应的函数。
- 工具不负责决定什么时候调用自己，它只执行被要求的事。

## 2. 模型现在返回一个动作

`src/lessons/lesson_02_tools/loop.py` 中的 `mock_model()` 不再只返回 `"add_one"` 这样的字符串，而是返回：

```python
{"tool": "add_one", "arguments": {"amount": 1}}
```

计数达到目标时返回：

```python
{"tool": "done", "arguments": {}}
```

`done` 仍然是停止信号，不是注册表里的工具。模型可以提议停止，但真正结束循环的是 harness。

## 3. Harness 如何执行工具

`execute_tool()` 做三件事：

1. 用工具名在 `TOOLS` 中查找函数；找不到就抛出 `ValueError`。
2. 调用 `tool(count, **arguments)`，把当前状态和模型给出的参数传进去。
3. 如果参数不匹配，例如多传了不存在的参数，捕获 `TypeError` 并给出可读的错误信息。

然后 `run()` 把工具返回的新 `count` 保存下来，交给下一轮模型。循环里不再出现加法，它只认识「决策 → 分发 → 执行 → 更新状态」这套流程。

## 4. 为什么这比直接写加法更有用

现在的 `run()` 不知道工具内部怎么实现，只要求工具遵守同一个约定：接收当前计数，返回新计数。以后加入 `read_file`、`run_shell`、`search`，循环本身也不需要改动。

模型和 harness 的分工也更清楚了：

| 谁 | 负责什么 |
| --- | --- |
| 模型 | 选择工具名，给出参数，或提出 `done` |
| Harness | 查找工具、检查调用、执行、把结果带到下一轮 |
| 工具 | 真正完成一项动作 |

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

> 本课的 LLM 仍由 `mock_model()` 代替；本课实现的是图中「按名字和参数执行工具」这一步，工具通过 `TOOLS` 注册表查找。

## 6. 试一试

增加一个 `add_two(count: int) -> int` 工具并登记为 `"add_two"`。再修改 `mock_model()`：根据距离目标的剩余值选择工具，让目标为 0 到 4 时都能准确停在目标上。

- 练习起点：[`src/exercises/lesson_02_tools/starter/`](../src/exercises/lesson_02_tools/starter/)
- 参考答案：[`src/exercises/lesson_02_tools/solution/`](../src/exercises/lesson_02_tools/solution/)
- 运行参考答案：`python3 -m src.exercises.lesson_02_tools.solution.loop`
- 运行测试：`python3 -m unittest src.exercises.lesson_02_tools.test_solution`

参考答案使用 `add_two` 后，默认目标的输出是：

```text
第 1 轮：count=0 → add_two({})
第 2 轮：count=2 → add_one({'amount': 1})
第 3 轮：count=3 → done({})
最终结果：3
```

再试一个失败路径。在项目根目录运行：

```bash
python3 -c 'from src.lessons.lesson_02_tools import loop; loop.mock_model = lambda count, target: {"tool": "divide", "arguments": {}}; loop.run(1)'
```

程序会报 `未知工具：divide`。目前出错会让整个程序停下；等后面引入消息历史，模型就能看到工具返回的结果或错误，并决定下一步怎么修正。

下一步：[第 3 课：用消息记录每一轮](03-messages.md)。
