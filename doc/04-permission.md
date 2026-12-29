# 第 4 课：用 Permission 控制 Agent 的执行权限

第 3 课把偏好留给下一次对话。这一课让自然语言任务作用于工作区。运行示例前先预测：同一位用户先要求创建并读取 notes.txt，再要求删除它，哪一步需要审批，哪一步会被示例策略拒绝？

模型可以决定“想调用哪个工具”，但**是否真的执行**必须由 harness 决定。本课给工具调用加上执行前的权限控制：

- 文件工具被限制在指定工作区内，禁止绝对路径和 `..` 越界；
- 读操作自动允许，写/删除操作必须经过审批回调；
- 没有审批回调时，写/删除默认拒绝；
- 被拒绝的调用不会让循环崩溃，而是把 `错误：...` 作为工具结果回传给模型；
- 每次权限决策都记录到 `events`，便于审计。

本课完整示例在 [`src/lessons/lesson_04_permission/`](../src/lessons/lesson_04_permission/)。

## 1. 配置模型

沿用前面的环境变量：

```bash
export LLM_BASE_URL="https://api.deepseek.com"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-flash"
```

在项目根目录运行：

```bash
python3 -m src.lessons.lesson_04_permission.loop
```

演示使用临时工作区，审批回调允许 `write_file`、拒绝 `delete_file`。输出类似（模型具体调用可能不同）：

```text
第一次对话：创建并读取文件
[审批请求] write_file {'path': 'notes.txt', 'content': 'hello'}
第 1 轮：上下文 2/2 条 → write_file({"path": "notes.txt", "content": "hello"})
  -> 已写入 notes.txt（5 字符）
第 2 轮：上下文 4/4 条 → read_file({"path": "notes.txt"})
  -> hello
第 3 轮：上下文 6/6 条 → 最终回复：已创建并读取 notes.txt。
回答：已创建并读取 notes.txt。
工作区文件： ['notes.txt']

第二次对话：尝试删除文件
[审批请求] delete_file {'path': 'notes.txt'}
第 1 轮：上下文 2/2 条 → delete_file({"path": "notes.txt"})
  -> 错误：权限不足：delete_file({'path': 'notes.txt'})
第 2 轮：上下文 4/4 条 → 最终回复：删除被拒绝，notes.txt 仍然保留。
回答：删除被拒绝，notes.txt 仍然保留。
工作区文件： ['notes.txt']
```

## 2. `permissions.py`：路径沙箱与审批策略

### 工具分级

```python
READ_TOOLS = {"list_files", "read_file"}
WRITE_TOOLS = {"write_file", "delete_file"}
PATH_TOOLS = {"read_file", "write_file", "delete_file"}
```

- 读工具：自动允许；
- 写工具：调用 `approver(tool_name, arguments)`，返回 `True` 才允许；
- 没有提供 `approver`：写工具默认拒绝；
- 不在任何列表里的工具：默认拒绝。

### 路径沙箱

`resolve_path(raw_path)` 只接受工作区内的相对路径：

1. 空路径拒绝；
2. 绝对路径拒绝；
3. 把 `workspace / raw_path` 解析成真实路径后，用 `relative_to(workspace)` 检查是否仍在工作区内；
4. 任何 `..` 越界都会抛出 `PermissionDenied`。

### 授权入口

`authorize(tool_name, arguments)`：

1. 根据工具类别和 `approver` 得出 `allow` 或 `deny`；
2. 如果允许且是文件工具，调用 `resolve_path()` 校验路径并返回解析后的 `Path`；
3. 把决策写入 `self.events`；
4. 拒绝时抛出 `PermissionDenied`，消息包含工具名和参数。

## 3. `tools.py`：工作区文件工具

提供四个工具：

- `list_files()`：列出工作区根目录下的文件名；
- `read_file(path)`：读取工作区内的文本文件；
- `write_file(path, content)`：创建或覆盖文件，必要时创建子目录；
- `delete_file(path)`：删除文件。

工具函数本身只接收已经解析好的 `Path`，路径合法性由 `PermissionManager` 负责，避免每个工具各自写一套检查。

## 4. `loop.py`：执行前检查权限

工具调用处理流程：

1. 解析 `tool_call.function.arguments`；
2. 调用 `permission.authorize(name, arguments)`；
3. 授权通过后，用返回的解析路径执行工具；
4. 捕获 `PermissionDenied`、`ValueError`、`OSError`，把 `错误：{exc}` 作为工具结果回传；
5. 继续下一轮，让模型向用户解释为什么没有执行。

这样模型即使提出危险操作，也无法绕过 harness 的策略；同时拒绝信息会进入消息历史，模型能据此调整回答。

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
    Note over A,L: 第 1 课：循环、消息与原生 Tool Calling<br/>第 2 课：按预算裁剪上下文<br/>第 3 课：长期记忆与记忆注入<br/>第 4 课：执行权限控制<br/>第 5 课：计划与任务跟踪<br/>第 6 课：子 Agent 任务委派<br/>第 7-8 课：组合 Harness 与交互回放<br/>第 9-14 课：流式、压缩、恢复、技能、MCP 与评测
```

> 本课对应图中的第 4 课版本：在 `A->>T` 之前增加权限检查；写工具需要审批回调允许，文件路径必须位于工作区内，拒绝结果作为工具观察消息返回给模型。

下一步：[第 5 课：Planning](05-planning.md)。
