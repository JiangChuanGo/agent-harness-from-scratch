# 第 1 步：从一个计数器理解 Agent Loop

本课完整示例在 [`src/lessons/lesson_01_loop/loop.py`](../src/lessons/lesson_01_loop/loop.py)。

任务：从 0 数到 3。先猜一下：需要做几次加法？需要问几次模型？

在项目根目录运行（只需要 Python 3，无第三方依赖）：

```bash
python3 -m src.lessons.lesson_01_loop.loop
```

## 先看最普通的循环

如果只想数到 3，下面的代码就够了：

```python
count = 0
while count < 3:
    count += 1
```

这里，循环自己知道目标是什么，也知道怎么做。现在换个要求：让一个单独的函数决定下一步，循环只负责执行它给出的动作。这样，换一种决策方式时，执行逻辑可以不动。

## 打开 `src/lessons/lesson_01_loop/loop.py`，沿着一轮执行读代码

1. `run()` 持有当前状态 `count`。初始值是 0。
2. `mock_model(count, target)` 用一条规则模拟模型。它只返回动作名，不做加法。
3. `run()` 收到 `add_one` 就执行 `count += 1`，收到 `done` 就返回结果。其他动作会触发 `ValueError`。
4. 下一轮把更新后的 `count` 再交给 `mock_model()`。这一步让上一次执行的结果影响下一次决策。

这里的 `run()` 就是最小的 harness：它维护状态、调用决策函数、执行动作，并限制最多能问多少次。示例没有连接真实大模型。

## 对照输出

```text
第 1 轮：count=0 → add_one
第 2 轮：count=1 → add_one
第 3 轮：count=2 → add_one
第 4 轮：count=3 → done
最终结果：3
```

日志打印的是**执行之前**的计数。第三轮执行后，计数已经是 3；第四轮模型第一次看见 3，于是返回 `done`。所以有三次加法、四次决策。

## 实验：只给三轮会怎样？

不用修改源文件，在项目根目录分别运行：

```bash
python3 -c 'from src.lessons.lesson_01_loop.loop import run; print(run(target=3, max_steps=3))'
python3 -c 'from src.lessons.lesson_01_loop.loop import run; print(run(target=3, max_steps=4))'
```

第一条命令会触发 `RuntimeError`，第二条返回 3。这里的轮数限制统计的是决策次数，不是加法次数。限制的用处是：即使模型一直不说 `done`，程序也能停下来。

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

> 第 1 课还没有真实 LLM、独立工具和消息历史：图中的 LLM 由 `mock_model()` 代替，工具执行就是 `count += 1`。这里先看清完整形态，后面几课会逐块补齐。

## 留给你的改动

保持 `run()` 不变，尝试把 `mock_model()` 改成在计数为 2 时提前返回 `done`。当 `target=3` 时，程序会返回什么？这能帮你区分两件事：模型说自己完成了，以及程序验证目标确实达成了。

- 练习起点：[`src/exercises/lesson_01_loop/starter/loop.py`](../src/exercises/lesson_01_loop/starter/loop.py)
- 参考答案：[`src/exercises/lesson_01_loop/solution/loop.py`](../src/exercises/lesson_01_loop/solution/loop.py)
- 运行参考答案：`python3 -m src.exercises.lesson_01_loop.solution.loop`
- 运行测试：`python3 -m unittest src.exercises.lesson_01_loop.test_solution`

参考答案会返回 2。模型可以在没有达到目标时返回 `done`，所以 harness 需要区分「模型说完成」和「目标真的达成」。
