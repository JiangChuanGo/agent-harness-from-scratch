# 第 4 步：接入真实大模型

前面几课用 `mock_model()` 和一条规则模拟模型。这一课把决策交给真实大模型，同时保持 harness 的结构不变：模型读取消息历史，只回复 `add_one` 或 `done`；harness 解析动作、执行工具，再把结果追加回历史。

本课完整示例在 [`src/lessons/lesson_04_llm/`](../src/lessons/lesson_04_llm/)。示例只使用 Python 标准库请求 OpenAI 兼容的 Chat Completions API，不需要安装第三方 SDK。

## 1. 配置模型

需要设置三个环境变量：

```bash
export LLM_BASE_URL="https://api.deepseek.com/v1"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-chat"
```

也可以换成其他 OpenAI 兼容服务，例如：

```bash
# OpenAI
export LLM_BASE_URL="https://api.openai.com/v1"
export LLM_MODEL="gpt-4o-mini"

# 本地 Ollama
export LLM_BASE_URL="http://localhost:11434/v1"
export LLM_API_KEY="ollama"
export LLM_MODEL="llama3.2"
```

在项目根目录运行：

```bash
python3 -m src.lessons.lesson_04_llm.loop
```

模型正常遵循格式时，输出类似：

```text
第 1 轮：count=0 → add_one
第 2 轮：count=1 → add_one
第 3 轮：count=2 → add_one
第 4 轮：count=3 → done
最终结果：3

消息历史：
system: 你是一个计数器 Agent。阅读消息历史中的目标和最近一次工具结果。如果还没有达到目标，只回复 add_one；如果已经达到目标，只回复 done。不要输出解释、标点或代码块。
user: 3
assistant: add_one
user: 工具结果：count=1
assistant: add_one
user: 工具结果：count=2
assistant: add_one
user: 工具结果：count=3
assistant: done
```

这里工具结果用的是普通 `user` 消息，而不是 `role: "tool"`。原因是真实 Chat Completions API 对 `role: "tool"` 有严格的协议要求：它必须携带 `tool_call_id`，并且前面要有一条包含 `tool_calls` 的 `assistant` 消息。第 4 课还没有引入原生 Tool Calling，直接发送 `role: "tool"` 会被服务端以 422 拒绝。等第 5 课接入原生 Tool Calling 后，才会使用正式的 `tool` 消息和 `tool_call_id`。

## 2. `client.py` 做了什么

`call_model(messages)` 负责和模型服务通信：

1. 从环境变量读取 `LLM_BASE_URL`、`LLM_API_KEY` 和 `LLM_MODEL`。
2. 向 `{LLM_BASE_URL}/chat/completions` 发送 POST 请求。
3. 请求体包含 `model`、`messages` 和 `temperature: 0`。
4. 从响应的 `choices[0].message.content` 取出模型回复。
5. 对缺少密钥、HTTP 错误、网络错误和异常响应格式给出可读的 `RuntimeError`。

API Key 只从环境变量读取，不要写进代码或提交到仓库。

## 3. `loop.py` 如何把文本变回动作

`SYSTEM_PROMPT` 明确要求模型只输出一个动作词。`parse_action()` 再对回复做清洗和校验：

```python
def parse_action(text: str) -> str:
    action = text.strip().strip("`").strip().lower()
    if action not in ALLOWED_ACTIONS:
        raise ValueError(f"模型返回了无法识别的动作：{text!r}")
    return action
```

`run()` 的循环结构和第 3 课一致，只是把 `mock_model(messages)` 换成了：

```python
raw = call_model(messages)
action = parse_action(raw)
```

执行工具后追加的是：

```python
messages.append({"role": "user", "content": f"工具结果：count={count}"})
```

这一课模型仍然用**纯文本**回复动作。等下一课引入原生 Tool Calling，模型会直接返回结构化的工具调用，不再需要靠提示词约定动作词。

## 4. 练习：处理模型说错话

真实模型不一定每次严格遵循格式，可能回复 `"maybe"` 或一整段解释。练习要求让 harness 不直接崩溃，而是把错误反馈给模型并重试：

1. 捕获 `parse_action()` 抛出的 `ValueError`。
2. 把模型的原始回复追加为 `assistant` 消息。
3. 追加一条 `user` 纠正消息，要求模型只回复 `add_one` 或 `done`。
4. 不执行工具，继续下一轮；非法回复同样消耗一轮，`max_steps` 仍然能防止死循环。

- 练习起点：[`src/exercises/lesson_04_llm/starter/`](../src/exercises/lesson_04_llm/starter/)
- 参考答案：[`src/exercises/lesson_04_llm/solution/`](../src/exercises/lesson_04_llm/solution/)
- 运行参考答案：`python3 -m src.exercises.lesson_04_llm.solution.loop`
- 运行测试：`python3 -m unittest src.exercises.lesson_04_llm.test_solution`

测试完全离线：通过替换 `call_model` 和 `urlopen` 来验证解析、重试、轮数限制和请求格式，不需要真实 API Key。

下一步：第 5 课，使用模型原生的 Tool Calling。
