# 第 4 天：Permission 权限控制

前文中，Harness 提供了 `remember` 工具，用于保存用户姓名和回答偏好。记忆文件的位置、存储格式和允许写入的信息类型均由 Harness 预先定义，LLM 对文件系统的操作能力受到严格限制。

我们可以进一步为 LLM 提供 `read_file`、`write_file` 等通用文件操作工具，使其能够自行组织和管理长期记忆，也能够完成文档编辑、代码编写等更复杂的任务。

随着工具能力的扩展，LLM 错误决策所造成的影响也随之增大。例如，覆盖已有文件可能导致数据丢失，读取敏感文件可能造成隐私泄露。Harness 需要在执行工具调用之前检查操作权限，必要时由用户确认是否执行。这种将人工决策引入自动化执行流程的机制称为 Human-in-the-Loop（HITL）。

本例中，用户先要求创建 `notes.txt`，写入 `hello` 并读取文件内容，随后在另一段对话中要求删除该文件。

我们为 Harness 引入两项基本权限检查：

- 操作权限：当前权限策略是否允许执行该工具；
- 资源范围：操作对象是否位于指定的工作区内。

## 工具的执行权限

LLM 只能调用 Harness 提供的工具，前面的章节实现了 `add_one`、`add_two`、`remember` 等工具，仅用于演示。它们已经完成了历史使命，现在我们正式规划 harness 的工具清单，以便 LLM 可以查看文件清单、增删文件、读写文件。


工具定义和执行权限分别由 [tools.py](../src/days/day_04_permission/tools.py) 和 [permissions.py](../src/days/day_04_permission/permissions.py) 管理。

| 工具 | 对文件系统的影响 | 审批要求 |
| --- | --- | --- |
| `list_files()` | 列出工作区根目录下的文件名 | 自动放行 |
| `read_file(path)` | 读取文本文件 | 自动放行 |
| `write_file(path, content)` | 创建或覆盖文本文件，必要时创建父目录 | 需要批准 |
| `delete_file(path)` | 删除文件 | 需要批准 |

目前 harness 所有读操作都是安全的，可以默认允许，不会造成任何破坏；写文件、删文件(实质上还是写操作，写的是文件系统元信息) 会永久改变文件，必须通过审批。

实际上，harness 读写文件时，通常还会指定读写文件的位置，从第几行开始，读写多少，现在我们简化实现，始终读写整个文件。

这里从两个维度对工具进行分类：

- 操作权限：区分默认允许的读操作和需要审批的写操作；
- 路径校验：区分是否需要检查工具参数中指定的文件路径。

使用 Python 的三个集合（`set`）分别记录这些工具。

```python
# 默认授权
READ_TOOLS = {"list_files", "read_file"}
# 必须审批
WRITE_TOOLS = {"write_file", "delete_file"}
# 操作对象必须检查文件位于工作区内
PATH_TOOLS = {"read_file", "write_file", "delete_file"}
```

## 审批机制

`run()` 接受一个可选的审批回调 `approver`。每当需要授权时，harness 将工具名和参数传入 `approver`：

```python
decision = "deny"
if tool_name in READ_TOOLS:
    decision = "allow"
elif tool_name in WRITE_TOOLS:
    if self.approver is not None and self.approver(tool_name, arguments):
        decision = "allow"
```

如果工具调用属于 `WRITE_TOOLS` 清单，那么必须由 `approver` 授权才能执行。

示例采用简单的交互式审批：

```python
def approver(tool_name: str, arguments: dict) -> bool:
    print(f"[审批请求] {tool_name} {arguments}")
    try:
        answer = input("是否允许执行？[yes/no，默认 no] ")
    except EOFError:
        return False
    return answer.strip().lower() == "yes"
```

审批只对当前调用有效。第一次对话中批准了对 `notes.txt` 的写入，第二次对话中删除同一文件时仍要单独审批。

![工具调用按读写类别审批，带路径的工具还须通过工作区校验](images/permission-flow.svg)

## 工作区与路径校验

Harness 仅控制允许调用的工具是不够的，还得保证操作对目标文件是安全的。

工具审批通过后，Harness 还需要确定文件操作实际指向的位置合法。假设工作区为 `/work/demo`，下面几个路径会产生不同的结果：

| 模型提供的路径 | 校验结果 |
| --- | --- |
| `notes.txt` | 批准，指向 `/work/demo/notes.txt` |
| `/work/demo/drafts/../notes.txt` | 通过，解析后仍在工作区内 |
| `../notes.txt` | 拒绝，解析后指向工作区外的 `/work/notes.txt` |


![工作区边界示意：两种路径指向工作区内的 notes.txt，父目录中的同名文件越界](images/workspace-boundary.svg)

现在我们执行最严格的约束，仅允许修改工作区内的文件。

## 在 Agent Loop 中执行权限检查

模型的一条 `assistant` 消息可以包含多个工具调用。[loop.py](../src/days/day_04_permission/loop.py) 逐个解析调用参数，并在 `execute_tool()` 的入口执行授权检查。以下节选展示读取和删除两个分支：

```python
resolved = permission.authorize(name, arguments)

if name == "read_file" and resolved is not None:
    return read_file(resolved)
if name == "delete_file" and resolved is not None:
    return delete_file(resolved)
```

第二次对话中，模型请求删除 `notes.txt`。审批回调返回 `False`，`authorize()` 记录拒绝决定并抛出 `PermissionDenied`。执行流程在调用 `delete_file()` 之前就已中断。

```mermaid
sequenceDiagram
    participant L as LLM
    participant H as Harness
    participant P as PermissionManager
    participant A as 审批回调
    participant F as 文件工具
    L->>H: 返回工具调用
    H->>P: authorize(name, arguments)
    opt 写入或删除，且已配置回调
        P->>A: 提交工具名和参数
        A-->>P: 批准或拒绝
    end
    opt 操作获准且带有路径参数
        P->>P: 校验目标路径是否在工作区内
    end
    alt 授权通过
        P-->>H: 返回已校验的路径或 None
        H->>F: 执行工具
        F-->>H: 返回执行结果
    else 操作被拒绝或路径无效
        P-->>H: 抛出 PermissionDenied
    end
    H->>H: 将结果或错误写入对应的 tool 消息
    H->>L: 本轮所有调用处理完毕后，发送下一轮上下文
```

循环捕获异常后，把拒绝原因作为这次调用的结果写入历史。下面的代码保留了调用与结果的对应关系：

```python
try:
    arguments = parse_arguments(raw_arguments)
    observation = execute_tool(name, permission.workspace, permission, arguments)
except (PermissionDenied, ValueError, OSError) as exc:
    observation = f"错误：{exc}"

messages.append({
    "role": "tool",
    "tool_call_id": tool_call["id"],
    "content": observation,
})
```

即使删除被拒绝，harness 也会按照协议约定，在 history 中插入对应的 `tool` 消息记录失败报错。循环会继续处理同一轮的其他调用。LLM 在下一轮的 context 中会看到前面的报错信息。我们在 `system` 消息中指示 LLM 遇到错误时 “请如实告诉用户，不要反复尝试”，引导模型直接报错即可。

## 完整示例

示例通过 `-d` 参数指定工作区目录，省略时默认为程序启动时的当前目录。建议为本例指定独立的工作区，避免测试过程中误操作项目文件。

在项目根目录运行：

```bash
$ python3 -m src.days.day_04_permission.loop -d workspace/
工作区：/Users/alven/Documents/codes/ezHarness/workspace
第一次对话：创建并读取文件
第 1 轮：上下文 2/2 条 → write_file({"path": "notes.txt", "content": "hello"})
[审批请求] write_file {'path': 'notes.txt', 'content': 'hello'}
是否允许执行？[yes/no，默认 no] yes
  -> 已写入 notes.txt（5 字符）
第 2 轮：上下文 4/4 条 → read_file({"path": "notes.txt"})
  -> hello
第 3 轮：上下文 6/6 条 → 最终回复：已完成：在 workspace 中创建了 `notes.txt`，内容为 `hello`，并成功读取确认。
回答：已完成：在 workspace 中创建了 `notes.txt`，内容为 `hello`，并成功读取确认。
工作区文件： ['draft', 'notes.txt']

完整消息历史：
system: 你是一个操作工作区文件的助手。可用工具：list_files、read_file、write_file、delete_file。如果工具返回权限不足或路径错误，请如实告诉用户，不要反复尝试。
user: 请在 workspace 里创建 notes.txt，内容为 hello，然后读取它。
assistant: tool_calls=[write_file({"path": "notes.txt", "content": "hello"})]
tool (call_00_yOHgLUYO65xRry6VuAhJ3586): 已写入 notes.txt（5 字符）
assistant: tool_calls=[read_file({"path": "notes.txt"})]
tool (call_00_y1USu93P93TvjxeySGrO8869): hello
assistant: 已完成：在 workspace 中创建了 `notes.txt`，内容为 `hello`，并成功读取确认。

第二次对话：尝试删除文件
第 1 轮：上下文 2/2 条 → delete_file({"path": "notes.txt"})
[审批请求] delete_file {'path': 'notes.txt'}
是否允许执行？[yes/no，默认 no] no
  -> 错误：权限不足：delete_file({'path': 'notes.txt'})
第 2 轮：上下文 4/4 条 → 最终回复：删除失败：工具返回“权限不足”，我无法删除 notes.txt。

我没有反复重试。建议你确认一下该文件的权限设置，或由有权限的人来执行删除。
回答：删除失败：工具返回“权限不足”，我无法删除 notes.txt。

我没有反复重试。建议你确认一下该文件的权限设置，或由有权限的人来执行删除。
工作区文件： ['draft', 'notes.txt']

完整消息历史：
system: 你是一个操作工作区文件的助手。可用工具：list_files、read_file、write_file、delete_file。如果工具返回权限不足或路径错误，请如实告诉用户，不要反复尝试。
user: 请删除 notes.txt。
assistant: tool_calls=[delete_file({"path": "notes.txt"})]
tool (call_00_DPVcv9Ai1rZjM8Ab9zlr9257): 错误：权限不足：delete_file({'path': 'notes.txt'})
assistant: 删除失败：工具返回“权限不足”，我无法删除 notes.txt。

我没有反复重试。建议你确认一下该文件的权限设置，或由有权限的人来执行删除。
```

本示例的权限控制很粗糙，实际的权限控制复杂度更高。以 `shell` 工具为例，它允许 LLM 调用本机 shell 指令，面对功能繁杂的 shell 命令，harness 需要对 `shell` 可调用的指令做更精细的约束。

如果你愿意，在此基础上继续扩展，完全可以实现更精细的控制。

## 番外：多层次权限控制

Harness 的权限控制是 AI 安全的核心课题，harness 总是对 LLM 保持 “不信任” 态度。

前面实现的是最简单的 “工具分级” 策略，也就是将工具按风险程度分级，采用不同的授权强度拦截高危操作。Harness 充当确定性权限防火墙，对 LLM 返回的工具名称、参数，进行正则、语法分析，进行策略匹配。这是 harness 的第一道防线，可以初步拦截异常工具调用，高度依赖 harness 开发者对工具检查策略的制定逻辑。

现代 harness 从操作系统层面实现进程沙盒机制，或者更进一步将整个 harness 部署在容器（比如熟知的 Docker）内，甚至为 harness 提供独立的 VM 环境。其目的在于从系统机制层面甚至硬件层面隔离 harness 执行时的数据损坏和隐私风险。

其实 harness 的权限控制还有另一个侧面：面向用户的授权检查。与 web 服务类似，用户可能恶意或无意构造病态、异常、欺骗性的输入，例如提示词注入，诱导 harness 执行高危操作，窃取机密信息等。对于提供 harness as a service 的云服务厂商，需要投入的精力不亚于 web 安全的投入。
