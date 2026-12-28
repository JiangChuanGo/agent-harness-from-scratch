# 第 11 课　用同一个循环运行主任务和子任务

## 先读本章快照

运行 `python3 -m src.lessons.lesson_11_harness`，会依次看到笔记首行和算术答案 14。打开[本章循环](../src/lessons/lesson_11_harness/loop.py)，从 `for step` 开始逐行追踪构建请求、调用模型、接收答案或执行工具。下方 Web 工作台使用综合版，提供相同的两个任务供观察。

## 先完成一个日常任务

从项目根目录启动工作台。

```bash
python3 -m src.agent_harness_from_scratch
```

打开 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)。端口被占用时加 `--port 8766` 并按终端提示访问。按 Ctrl+C 停止。页面打开时自动执行离线笔记任务。左侧是 Harness 工作窗口：上方展示用户与 LLM 的对话历史，下方输入框提交任务；选择“自由任务”可使用服务启动时配置的真实模型，点击运行后才发送任务。自由任务会在同一会话中累积对话记录、时序图和 `memory.json`；输入 `/` 会显示候选指令及说明（例如 `/clear 清理会话`），选中后填入输入框；发送 `/clear` 可清空聊天记录、Context 和时序图，但不会撤销 `memory.json` 等文件的修改。切换到右侧的 Files 标签可以查看本次运行的 `memory.json` 和 `notes.txt`，harness 修改过的文件左侧会显示红色圆点，点击文件名可查看变更内容；点击 `notes.txt` 还能改写笔记首行后重新运行。每次运行都创建独立的临时工作区。

[服务端](../src/agent_harness_from_scratch/web.py)将一次 POST 请求交给 run。emit 每产生一个事件，服务端就写出一行 JSON 并刷新响应。[工作台](../src/agent_harness_from_scratch/workbench.html)按行读取并追加箭头。点击箭头可暂停跟随，执行仍会继续。点击“跟随最新”回到当前进度。

需要保存独立回放时运行下面的命令。

```bash
python3 -m src.agent_harness_from_scratch --notes --html replay-notes.html
```

这次用户要求记住回答偏好，并读取工作笔记。示例在临时工作区准备两行文本。离线模型按顺序请求 remember 和 read_file，最终从实际读取的内容中取第一行，输出“周五前确认场地。”。打开回放，找到 read_file 的请求，检查 Context 中的回答偏好。再看工具返回的两行原文，以及下一轮模型交给用户的一行答复。将笔记首行改成另一项待办后重跑，答案应随之改变。

第 7 课引入自然语言输入，第 8 课让工具读写文件。现在二者共用同一个 run 入口。离线场景固定决策顺序。使用下文的 `--live` 可以提交自己的任务，文件工具需要在 Python 调用中提供 workspace。

## 再用算术观察委派边界

在左侧切换到“算术委派”并运行，或用下面的单次命令。

先做一次预测。把“计算 2 + 3”交给子 Agent，主 Agent 的历史里会有几条关于这次加法的 tool 消息？运行后用调用 ID 检查。

```bash
python3 -m src.agent_harness_from_scratch --cli
```

预期输出为 `14`。离线模型只适用于这个固定任务。它发出工具请求，用上一次结果决定下一步。把 [demo.py](../src/agent_harness_from_scratch/demo.py) 中的 `b=9` 改成 `b=10`，观察输出是否变成 15，再恢复原值。

## 从第 1 课找回循环

先跳过 [本章 loop.py](../src/lessons/lesson_11_harness/loop.py) 的辅助函数，从 `for step` 开始读。

| 第 1 课 | 现在 | 为什么这样改 |
| --- | --- | --- |
| count | history、plan、memory | 一次计算、一个任务、跨任务偏好的寿命不同 |
| mock_model | model(context, tools=schemas) | 固定输入即可重放决策，也能接入第 10 课的 HTTP 客户端 |
| add_one | execute | 模型一次可以提出多个请求，逐个执行并用 ID 回填 |
| done | 有正文且没有工具调用 | 空响应不能作为成功答案 |
| max_steps | 每个循环自己的轮数上限 | 子任务失败会成为主任务的一条错误观察 |

主循环看到一条 `part` 结果，内容为 5。子循环另有一条 `sub` 结果。两者数值相同，来源不同。子任务从新的 system 和 user 开始，只能调用 add。即使模型主动发出 delegate，执行前的白名单也会拒绝它。

## 哪些状态可以共享

在项目根目录的 Python 解释器中运行下面的代码。

```python
from src.lessons.lesson_11_harness.demo import TASK, demo_model
from src.lessons.lesson_11_harness.loop import run

events = []
answer, history = run(TASK, demo_model, emit=events.append)
for e in events:
    if e["kind"] == "request":
        print(e["agent"], e["step"], len(e["history"]), len(e["context"]))
```

每次 run 创建新的 Plan。若传入同一个 `memory_path`，第 7 课的 MemoryStore 才会跨运行保存偏好。计划与记忆作为参考数据附在请求的 user 副本上，原始用户消息保持不变。这种标注不能防止提示注入，实验请用虚构数据。

文件工具默认关闭。传入 `workspace` 后可读取目录内的文本，写入和删除还须由 `approver(name, args)` 明确放行。只使用专门的临时目录。读取的文件会进入模型请求。第 8 课的路径检查适合单进程演示，不能替代操作系统隔离。子任务不继承目录、审批回调或记忆文件。

## 失败应该在哪里处理

- 先检查整批调用的结构和 ID。重复 ID 会让结果无法配对，所以整个批次在执行前停止。结构正确也不代表批次拥有事务性。
- JSON 参数错误、未知工具或权限拒绝会产生带原 ID 的错误观察。模型下一轮可以纠正它。
- 如果最新调用组放不进窗口，直接终止，避免模型反复看到初始目标。计划勾选仅代表模型报告进度，不能证明答案正确。

配置好[第 4 课](04-llm.md)的环境变量，或在项目根目录的 `config.json` 中填写 DeepSeek 配置后，可显式切换到真实模型。`config.json` 已加入 `.gitignore`，可参考 `config.example.json` 创建；环境变量优先于配置文件，修改配置后需要重启服务。请求会发送到配置的服务，调用顺序和费用取决于服务。

```bash
python3 -m src.agent_harness_from_scratch --live "委派计算 2 + 3，再把结果加 9" --html replay-live.html
```

## 练习

完成 [starter.py](../src/exercises/lesson_11_harness/starter.py)，让模型在两轮内完成一次加法。将[测试](../src/exercises/lesson_11_harness/test_solution.py)中的 `from .solution` 临时改为 `from .starter`，运行 `python3 -m unittest src.exercises.lesson_11_harness.test_solution`。测试还会给出一条值为 17 的工具结果，检查是否硬编码了答案。[参考答案](../src/exercises/lesson_11_harness/solution.py) · [下一课](12-replay.md)
