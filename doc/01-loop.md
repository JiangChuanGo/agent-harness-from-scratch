# 第 1 步：从一个计数器理解 Agent Loop

本课完整示例在 [`src/lessons/lesson_01_loop/loop.py`](../src/lessons/lesson_01_loop/loop.py)。

先从一个简单的任务开始：从 0 数到 3。

在项目根目录运行：

```bash
python3 -m src.lessons.lesson_01_loop.loop
```

## 第一个循环

这个简单的任务，直接写代码就能解决：

```python
count = 0
while count < 3:
    count += 1
```

代码很简单，一目了然。但我们不可能把所有问题的解决方法都硬编码进 Harness，于是就需要借助大模型了。让我们换个角度看这个循环：

- `count`：当前状态，记录已经数到多少。
- `count < 3`：判断什么时候结束。
- `count += 1`：执行动作，计数加 1。

我们可以让大模型来做 `count < 3` 这个决策：达到目标就结束循环，没达到就继续。让大模型代替硬编码做决策，是 harness 能处理一般任务的基础。无论是判断“是否数到 3”，还是判断“报错是否已清除”，不同任务场景下，harness 都可以用同一个循环（loop）来胜任。

这就是 harness 思想的起点：**决策和执行分开**。

## Harness Loop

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

我们将数数的任务包装到 `run` 中：

1. 这个 harness 只有一个状态变量：`count`，初始值为 0。
2. `mock_model(count, target)` 模拟大模型决策，只会返回 `add_one` 或 `done`。
3. 返回 `done` 就结束循环并返回当前计数；返回 `add_one` 就给 `count` 加 1；其他未知动作会触发 `ValueError`。
4. 下一轮把更新后的 `count` 再交给 `mock_model()` 继续决策。

为了避免模型一直不返回 `done` 导致无限循环，harness 用 `max_steps` 限制循环次数，到达上限后强制结束。

`run()` 就是最小的 harness：它维护状态、调用决策函数、执行动作，并限制模型调用次数。当然，这一课还没有真实大模型，`mock_model()` 只是一个按规则出牌的函数。

## 对照输出

```text
第 1 轮：count=0 → add_one
第 2 轮：count=1 → add_one
第 3 轮：count=2 → add_one
第 4 轮：count=3 → done
最终结果：3
```

日志打印的是**执行之前**的计数。第三轮执行完，计数已经是 3；第四轮模型第一次看到 3，于是返回 `done`。所以，一共做了三次加法、四次决策。

注意：模型并没有亲自执行加法，它只是每轮看一眼当前状态，然后决定下一步做什么。

## 实验：max_steps 不够会怎样？

不用修改源文件，在项目根目录分别运行：

```bash
python3 -c 'from src.lessons.lesson_01_loop.loop import run; print(run(target=3, max_steps=3))'
python3 -c 'from src.lessons.lesson_01_loop.loop import run; print(run(target=3, max_steps=4))'
```

第一条命令会触发 `RuntimeError`，第二条返回 3。这里的轮数限制统计的是决策次数，不是加法次数。

这个限制看起来简单，却很重要：哪怕模型一直不说 `done`，程序也能停下来，不会无限循环。

## Agent 与 LLM 的交互时序

把第 1 课放回完整课程中，Agent（harness）与 LLM 的交互可以概括为下面的时序：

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

> 图中的 LLM 由 `mock_model()` 代替，工具执行就是 `count += 1`。

## 尝试改进

保持 `run()` 不变，试着把 `mock_model()` 改成在计数为 2 时提前返回 `done`。当 `target=3` 时，程序会返回什么？

这个小改动能帮你分清两件事：模型说自己完成了，以及目标真的达成了。

- 练习起点：[`src/exercises/lesson_01_loop/starter/loop.py`](../src/exercises/lesson_01_loop/starter/loop.py)
- 参考答案：[`src/exercises/lesson_01_loop/solution/loop.py`](../src/exercises/lesson_01_loop/solution/loop.py)
- 运行参考答案：`python3 -m src.exercises.lesson_01_loop.solution.loop`
- 运行测试：`python3 -m unittest src.exercises.lesson_01_loop.test_solution`

参考答案会返回 2。模型完全可能在没达到目标时就说“我做完了”，所以 harness 不能只听模型的口头汇报，还要区分“模型说完成”和“目标真的达成”。
