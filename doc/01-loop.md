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

## 留给你的改动

保持 `run()` 不变，尝试把 `mock_model()` 改成在计数为 2 时提前返回 `done`。当 `target=3` 时，程序会返回什么？这能帮你区分两件事：模型说自己完成了，以及程序验证目标确实达成了。

- 练习起点：[`src/exercises/lesson_01_loop/starter/loop.py`](../src/exercises/lesson_01_loop/starter/loop.py)
- 参考答案：[`src/exercises/lesson_01_loop/solution/loop.py`](../src/exercises/lesson_01_loop/solution/loop.py)
- 运行参考答案：`python3 -m src.exercises.lesson_01_loop.solution.loop`
- 运行测试：`python3 -m unittest src.exercises.lesson_01_loop.test_solution`

参考答案会返回 2。模型可以在没有达到目标时返回 `done`，所以 harness 需要区分「模型说完成」和「目标真的达成」。
