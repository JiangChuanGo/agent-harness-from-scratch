# 第 13 课　Streaming 与实时信息流

在项目根目录运行下面的命令，再用浏览器打开生成的 HTML。

```bash
python3 -m src.agent_harness_from_scratch --stream --html replay-stream.html
```

预期输出 `14`。回放中会出现一类新事件 `delta`，它排在对应的 `response` 之前。本课的离线演示把模型的一次完整回复拆成多个分片，用来观察流式数据的合并规则；它模拟的是分片顺序，不是真实网络延迟。

## 先看一个失败实验

假设上游把工具参数 `{"a":2,"b":3}` 拆成两片发送：

```python
import json

json.loads('{"a":2,')
```

第二行会抛出 `JSONDecodeError`。如果把每一片都当成完整 JSON 解析，就永远得不到参数；如果只保存最后一片，又会丢掉工具名、调用 ID 或前半段参数。

先做一个预测：当第一个工具分片到达时，harness 应该立即执行 `add` 吗？答案是**不应该**。在收到明确的结束信号并校验整条回复之前，参数可能仍不完整，工具调用 ID 也可能尚未到齐。

## 新增的数据流

```text
LLM（或离线适配器）
  └─ 分片：text / tool / end
       ├─ delta 事件 → 观察者与工作台草稿区（实时显示，未进入 History）
       └─ assemble 合并 → 完整 assistant 回复
            └─ validate_reply → 追加 History → 执行工具
```

- 数据由模型或离线适配器生成。
- 分片通过 `delta` 事件对观察者可见，但**草稿不是已提交的消息**，不进入 History，也不会被执行。
- 只有收到 `end` 并合并成功的回复，才继续走原有 `response → validate_reply → History → 工具` 路径。
- 非流式调用保持原路径，不产生 `delta` 事件。

## 核心算法：合并分片

[streaming.py](../src/agent_harness_from_scratch/streaming.py) 先把上游分片归一化为三类：`text`、`tool`、`end`。每个 tool 分片带非负整数 `index`，`id`、`name`、`arguments` 都是增量字符串，同一个 index 的多片按顺序拼接。

```python
def assemble(chunks, on_delta):
    text, slots = [], {}
    for part in chunks:
        kind = part["kind"]
        if kind == "end":
            if sorted(slots) != list(range(len(slots))):
                raise ValueError("工具序号不连续")
            reply = {"role": "assistant", "content": "".join(text) or None}
            if slots:
                reply["tool_calls"] = [slots[i] for i in sorted(slots)]
            return reply
        if kind == "text":
            text.append(part["text"])
        elif kind == "tool":
            i = part["index"]
            if type(i) is not int or i < 0:
                raise ValueError("工具序号无效")
            call = slots.setdefault(i, {"id": "", "type": "function",
                                         "function": {"name": "", "arguments": ""}})
            call["id"] += part.get("id", "")
            for field in ("name", "arguments"):
                call["function"][field] += part.get(field, "")
        else:
            raise ValueError("未知分片")
        on_delta(part)
    raise RuntimeError("响应提前中断")
```

完整实现还检查了分片类型、文本/工具字段必须是字符串、工具序号连续，并在没有 `end` 时抛出“响应提前中断”。

`stream_model(model, messages, tools=None)` 只调用一次模型，再用 `reply_chunks` 把完整回复拆成 `text`、`tool`、`end` 分片。不要对每个分片重新调用模型，否则工具会被重复请求。

## 接回第 11 课的循环

接入点位于 [loop.py](../src/agent_harness_from_scratch/loop.py) 的 `record("request", ...)` 之后：

```python
if stream:
    reply = assemble(
        stream_model(model, context, tools=schemas),
        lambda part: record("delta", "LLM", "Harness", part),
    )
else:
    reply = model(context, tools=schemas)
```

后续的 `response`、`validate_reply`、追加历史和执行工具完全复用原逻辑。委派子任务时 `stream` 会透传，因此子任务也会产生分片事件。第 13 课起每次循环还有 `run_id`，委派事件另记 `parent_run_id` 和 `parent_call_id`，用来区分主子任务和多段运行。

## 工作台与回放

启动工作台：

```bash
python3 -m src.agent_harness_from_scratch
```

1. 左侧选择“算术委派 · 离线”。
2. 打开右上角“设置”，勾选“流式模式（离线模拟分片）”，保存。
3. 点击发送按钮。
4. 观察左侧对话区：模型回复未完成时显示虚线草稿，`response` 到达后草稿消失并换成正式回复；右侧时序图出现多条“分片”箭头，第一条 `delta` 一定早于对应的 `response`。
5. 点选任意一条 `delta`，在“事件详情”查看当前分片内容；`Context` 与 `History` 中此时还没有这条回复。

离线回放中，点击“播放”后可以随时暂停再继续，工具调用计数不会变化——回放只读取浏览器已收到的事件快照，不会重新执行工具。

对照实验：

```bash
python3 -m src.agent_harness_from_scratch --stream --html replay-stream.html
python3 -m src.agent_harness_from_scratch --html replay-plain.html
```

两份回放最终的 History 一致，只有流式回放多出 `delta` 事件。修改 `reply_chunks` 的 `parts` 参数增加分片数，也只影响草稿展示，不影响最终答案。

## 断流时会发生什么

`assemble` 只有在看到 `end` 才返回。如果流在中途结束，会抛出 `RuntimeError("响应提前中断")`，循环记录 `error` 事件并停止；此时还没有调用 `validate_reply`，因此不会执行任何残缺的工具调用。测试 [test_streaming.py](../src/agent_harness_from_scratch/test_streaming.py) 中构造了一个只发一个 tool 分片就结束的流，验证没有 `call` 或 `result` 事件。

## 练习

完成 [starter.py](../src/exercises/lesson_13_streaming/starter.py) 中的 `assemble(chunks, on_delta)`。把[测试](../src/exercises/lesson_13_streaming/test_solution.py)里的 `from .solution` 临时换成 `from .starter`，运行：

```bash
python3 -m unittest src.exercises.lesson_13_streaming.test_solution
```

测试覆盖普通文本分片、两个交错工具调用的配对、非法序号/未知分片，以及缺少 `end` 的断流异常。[参考答案](../src/exercises/lesson_13_streaming/solution.py)

## 能力边界与下一课

- 这里的流式是**离线模拟**：`stream_model` 先拿到完整回复再拆分，不代表真实网络流或首字延迟。接入真实流式客户端时，只需把上游事件转换成 `text`/`tool`/`end` 三类分片，`assemble` 与循环不需要改写。
- 草稿只用于观察，不是可恢复状态；第 15 课的检查点不恢复半个流。
- 反例题：如果只把最后一片 JSON 当作完整参数，或者一看到 tool 分片就执行，会发生什么？前者丢失前半段参数或工具名，后者可能执行不完整或错误的调用。
- 现在可以逐轮检查实际发送的输入了。下一课的问题是：**输入本身太长时，消息条数限制还够用吗？哪些信息可以压缩后补回？** 见[第 14 课](14-context-budget.md)。
