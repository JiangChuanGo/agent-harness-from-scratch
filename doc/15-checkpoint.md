# 第 15 课　Session、Checkpoint 与中断恢复

先做一次预测：主任务收到 `part=5` 后进程退出。如果直接从头重跑，会发生什么？如果只保存 `history`，恢复后又会缺什么？

## 失败实验

```bash
python3 -m src.agent_harness_from_scratch --checkpoint state.json --stop-after 2
python3 -m src.agent_harness_from_scratch --resume state.json
```

第一条命令输出 `已暂停，检查点：state.json`，第二条输出 `14`。把两条命令产生的事件合并观察，主任务的 `delegate` 调用只出现一次，最终 History 与连续运行 `python3 -m src.agent_harness_from_scratch --cli` 完全一致。

如果不保存检查点、直接重新运行原任务，主任务会再次委派，子任务再次执行加法，外部副作用（这里是一次模型调用与工具执行）重复发生。如果只保存 `history`，计划的两个勾选状态、内存中的偏好、轮次配置和 `session_id` 都会丢失，恢复后可能重新列计划或从第 1 轮重新开始。

恢复第 3 轮至少需要知道：

- `version`、`session_id`、`phase`、`completed_steps`、`max_steps`、`budget`；
- 已提交的完整 `history`；
- 计划步骤及其完成状态 `plan_steps`；
- 记忆条目 `memory_entries`；
- 任务文本 `task`（用于诊断与重建）。

模型、API Key、文件权限和审批回调**不**从检查点恢复，必须由当前进程重新提供。

## 新增的数据流

```text
Session（一次任务，session_id 不变）
  └─ 主循环在每个完整工具批次后写 Checkpoint
       ├─ 开始时 ready(completed_steps=0)
       ├─ 调用任何工具前 executing(completed_steps=step-1)
       ├─ 整批工具结果写入后 ready(completed_steps=step)
       └─ 收到最终文本后 finished(completed_steps=step)
            └─ 暂停（stop_after 或 Web 暂停按钮）→ 返回 None，保留 ready 检查点
                 └─ 下一次 run(resume=path) 校验并恢复 → 新 run_id，同 session_id
```

子任务先完整运行，主任务只保存其返回值；教学版不恢复半个流，也不恢复正在运行的子任务。

## 核心算法：原子保存与下一步校验

[checkpoint.py](../src/agent_harness_from_scratch/checkpoint.py) 使用同目录临时文件、`fsync` 和原子替换，避免读者看到半份 JSON：

```python
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

def save(path, state):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(json.dumps(state, ensure_ascii=False).encode("utf-8"))
        except Exception:
            tmp.unlink(missing_ok=True)
            raise
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)

def next_step(state, max_steps):
    if state["version"] != 1 or state["phase"] != "ready":
        raise ValueError("检查点不能自动恢复")
    step = state["completed_steps"]
    if type(step) is not int or not 0 <= step < max_steps:
        raise ValueError("轮次错误或预算耗尽")
    return step + 1
```

完整模块还包含：

- `load`：文件不存在、损坏或非法 JSON 转为 `ValueError`；
- `validate_history`：头两条必须是 system/user，工具结果必须与对应 assistant 调用 ID 一一配对，不能有孤立结果；
- `validate_state`：拒绝未知版本、`executing`（要求人工核对，不能静默重试）、`finished`、配置不一致（`max_steps`/`budget`）、外部持久记忆与检查点不一致；
- `next_step`：用保存的 `max_steps` 计算下一轮编号，拒绝耗尽轮次。

## 接回循环

在 [loop.py](../src/agent_harness_from_scratch/loop.py) 中：

- 初始化或恢复合并到 `for` 之前；恢复时读取检查点、校验、恢复 `history`/`plan.steps`/`memory.entries`，保留 `session_id`，生成新的 `run_id`。
- 写检查点的位置：任务开始写 `ready(0)`；每次工具批次前写 `executing(step-1)`；整批工具结果写入后写 `ready(step)`；最终文本前写 `finished(step)`。每次写入产生 `checkpoint` 事件。
- 主循环在 `stop_after` 条件满足时（整数轮次或 Web 传入的可调用判断函数）记录 `paused` 事件并返回 `(None, history)`，检查点停留在 `ready`。
- 恢复时记录 `resume` 事件，恢复后的第一次主请求轮次为 `completed_steps + 1`。

## 工作台与回放

1. 启动 `python3 -m src.agent_harness_from_scratch`，选择“算术委派 · 离线”。
2. 打开右上角“设置”，把“完成 N 轮后暂停”设为 `2`，保存后发送。右侧时序图出现多条“检查点 · ready/executing/finished”箭头，最后一条是“任务暂停”，左侧“恢复任务”按钮变为可用。
3. 点击“恢复任务”。时间线继续追加：第一条新事件是“恢复任务”，随后第一条主请求是第 3 轮；整个合并轨迹里主任务只调用一次 `delegate`。
4. 运行中也可以点击左侧“暂停”按钮：服务端在当前整批工具完成后写入 `ready` 检查点并暂停，不会在半个工具批次或半个流上中断。
5. 任务完成后再次点击“恢复任务”会得到“检查点已完成，不能自动恢复”的错误；`/clear` 会清空会话历史和临时检查点，但不会回滚 `memory.json`。

命令行复现：

```bash
python3 -m src.agent_harness_from_scratch --checkpoint state.json --stop-after 2
python3 -m src.agent_harness_from_scratch --resume state.json --html replay-resume.html
```

测试 [test_checkpoint.py](../src/agent_harness_from_scratch/test_checkpoint.py) 覆盖：拒绝 `executing`/`finished`/未知版本/耗尽轮次；保存加载与损坏文件；历史配对与孤立结果；配置和记忆冲突；暂停恢复与连续运行历史一致；损坏或 `executing` 检查点被拒绝。

## 练习

完成 [starter.py](../src/exercises/lesson_15_checkpoint/starter.py) 中的 `next_step(state, max_steps)` 和 `validate_history(history)`。把[测试](../src/exercises/lesson_15_checkpoint/test_solution.py)里的 `from .solution` 临时换成 `from .starter`，运行：

```bash
python3 -m unittest src.exercises.lesson_15_checkpoint.test_solution
```

测试覆盖正常下一步、非 ready 阶段、耗尽轮次、布尔值冒充整数、半批结果和孤立工具结果。[参考答案](../src/exercises/lesson_15_checkpoint/solution.py)

**记忆冲突实验**　暂停后把已有的记忆文件改为 `{}`，再尝试恢复。空字典表示用户已清空记忆。若检查点仍保存旧偏好，恢复会报告冲突并保留磁盘内容。反过来，检查点记忆为空而磁盘上新增了偏好，也应报告冲突。

## 能力边界与下一课

- 只支持单进程、单写者；原子替换能防止读到半份 JSON，但**不能保证外部副作用只发生一次**。恢复前应确认上次工具是否已产生外部影响。
- `executing` 检查点说明工具批次可能执行到一半，必须人工核对，不能自动重试。
- 教学版不恢复半个流或正在运行的子任务；模型、密钥、文件权限和审批回调由当前进程重新提供，禁止从文件恢复授权。
- 检查点含明文提示与工具结果；CLI 演示请用临时目录，仓库根目录的 `state*.json`/`checkpoint*.json` 已加入 `.gitignore`。Web 的检查点保存在该会话的临时目录，`/clear` 时删除。
- 反例题：如果恢复时自动重跑 `executing` 检查点，写入或删除可能执行两次；如果把 `approver` 一起序列化进检查点，旧授权会在新进程里复活。
- 下一课把任务状态和外部资源分开：**十份操作指南都要在首轮放进请求吗？外部能力怎样按需加载？** 见[第 16 课](16-skills.md)。

