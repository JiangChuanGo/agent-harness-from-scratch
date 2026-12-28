# 第 12 课　模型到底看到了什么？

在项目根目录运行以下命令，用浏览器打开生成的 HTML。文件可离线播放，拖动或后退都不会重新执行工具。

```bash
python3 -m src.agent_harness_from_scratch --html replay.html
```

## 三次暂停

也可以直接在第 11 课的工作台里做实验。选择“算术委派”，打开右上角的“设置”，将 Context 消息上限设为 7，保存后点击运行。右侧点选事件，或用上一步、下一步浏览。将上限改成 5 再运行，找出最后一次 Context 中消失的计算结果。

| 视图 | 观察内容 |
| --- | --- |
| 事件详情 | 当前箭头承载的数据。请求事件在这里列出工具定义 |
| History | 当前时刻已写入的消息，包括尚未发给模型的工具结果 |
| Context | 这个任务最近一次发给模型的消息 |
| 上下文变化 | 同一任务相邻请求的消息差异。修改显示成移除旧版和加入新版，子任务独立比较 |
| Files | 本次运行使用的 `memory.json`、`notes.txt` 等工作区文件。harness 修改过的文件左侧有红点，点击文件名查看变更 diff；点击 `notes.txt` 可编辑下次运行内容 |

History 与 Context 中的每条消息用不同颜色的框区分来源（system、user、assistant、tool），左侧显示来源名称，右侧显示消息内容。

在“自由任务”中连续发送消息时，对话记录和时序图会累积，同一会话的 `memory.json` 也会保留；输入 `/clear` 会清空聊天记录、Context 和时序图，但不会撤销 `memory.json` 等文件的修改。

切到“工作笔记”，比较事件 9 和 10。事件 9 的文件内容已经进入 History，事件 10 才把它发送给模型。

使用事件下拉框直接跳转。以下编号对应默认离线示例。

1. **事件 5，记忆写入。** 在右侧切换 History 和 Context。历史已经新增 assistant 与第一条 tool 结果，最近发给模型的仍是两条消息。到事件 8，偏好才随新请求进入模型视野。一次返回两次调用时，要等全部结果回填后再发请求。
2. **事件 12，子任务首次请求。** 左侧工具定义只有 add，右侧也没有主任务的偏好。跳到事件 19 看主任务收到的结果，查找调用 ID `part`。观察者能看到两段轨迹，主模型只能看到委派的返回值。
3. **事件 30，最后一次请求。** 历史 12 条，本轮发送 7 条。最早的两组共 5 条已裁掉，偏好和计划仍由独立状态注入。找出 `sum` 对应的 14，再看模型的回复。

## 控制变量实验

```bash
python3 -m src.agent_harness_from_scratch --budget 20 --html replay-wide.html
python3 -m src.agent_harness_from_scratch --budget 5 --html replay-small.html
python3 -m src.agent_harness_from_scratch --budget 4 --html replay-error.html
```

后两条命令预期以非零状态退出，也会保存回放。比较各文件的最后一次主任务请求。

| 消息上限 | 观察 | 原因 |
| --- | --- | --- |
| 20 | 最后一轮可见全部 12 条 | 没有裁剪 |
| 7 | 可见 14 和最后的计划更新 | 固定头 2 条，最近两组各 3、2 条 |
| 5 | 计划已完成，缺少答案 | 只剩 1 个空位，不能拆开含加法结果的 3 条消息。离线模型主动报错 |
| 4 | 首轮工具执行后停止 | 固定头加首组至少需要 5 条 |

这是消息条数预算。工具定义、长文本和注入数据也占 token，真实请求不能用条数精确估价。思考如何将关键数值放入任务状态，并用预算 5 复测。

## 自己实现一个观察者

[循环](../src/agent_harness_from_scratch/loop.py)只通过 `emit(event)` 输出快照。事件包含来源、目的地、任务、轮数、数据、完整历史和最近请求。response 在验证和追加前记录，result 在工具消息追加后记录。只有在 request 时，两份列表的长度差才表示本轮裁剪量。

完成 [starter.py](../src/exercises/lesson_12_replay/starter.py)。把[测试](../src/exercises/lesson_12_replay/test_solution.py)中的 `from .solution` 临时换成 `from .starter`，运行 `python3 -m unittest src.exercises.lesson_12_replay.test_solution`。预算 7 的答案应为 `[0, 0, 0, 3, 5]`。[参考答案](../src/exercises/lesson_12_replay/solution.py)

[导出器](../src/agent_harness_from_scratch/replay.py)把快照嵌入[播放器](../src/agent_harness_from_scratch/replay.html)。动画速度是教学节奏，不代表网络耗时。每个事件都复制历史，长任务会占用较多内存。无需回放时省略 emit。文件含明文提示、工具参数、返回内容及可能的服务错误，分享前请检查并脱敏。
