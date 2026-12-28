# 第 17 课　通过 MCP 接入外部工具

首次阅读可跟踪一次加法：从 tools/list 找到远端 add，在本地批准表中得到 math__add，然后沿 tools/call 的请求 ID 找回文本结果。先跑通这一条路径，再阅读超时和子进程退出处理。

先做两个预测：

1. 内置工具已经有 `add`，外部服务也发布一个名为 `add` 的工具。直接把外部 schema 拼进 schemas 会发生什么？
2. 外部服务同时声明了 `delete_file`，模型能因此获得删除文件的权限吗？

## 失败实验与边界

第一个问题的答案是**同名冲突**：两个工具都叫 `add`，模型无法区分要调用内置还是外部，执行路由也会覆盖。第二个问题的答案是**不能**：服务声明只是“它提供什么”，本地批准列表决定“我们允许暴露什么”。本课本地策略只批准 `math` 服务的 `add`，因此 `delete_file` 不会进入 schemas，也不能被直接调用。

```bash
python3 -m src.agent_harness_from_scratch --scenario mcp --html replay-mcp.html
```

预期输出 `14`。回放中主任务最后的加法调用是 `math__add`，子任务仍然只调用内置 `add`；`math__add` 的工具调用事件之后有一条 `mcp` 事件，记录服务名 `math`、远端名 `add`、协议请求 ID 和返回文本 `14`。

## 新增的数据流

```text
固定启动的本地示例子进程（mcp_demo_server.py，stdout 只走协议，诊断写 stderr）
  └─ 客户端 initialize（协议版本 2025-11-25，核对 tools 能力）
       └─ notifications/initialized
            └─ tools/list（处理 nextCursor 分页）
                 └─ expose(items, approved)：过滤未批准项，本地名加 math__ 前缀
                      └─ 主任务 schemas / allowed（子任务不继承）
                           └─ 模型调用 math__add
                                └─ tools/call → 文本结果 → tool 观察
                                     └─ 错误/超时 → 带原 tool_call_id 的错误观察，不自动重试
```

## 核心算法：过滤、命名隔离与调用

[mcp_tools.py](../src/agent_harness_from_scratch/mcp_tools.py) 中的 `expose` 与 `invoke`：

```python
def expose(items, approved):
    routes, schemas = {}, []
    for item in items:
        remote = item["name"]
        if remote not in approved:
            continue
        local = "math__" + remote
        if local in routes:
            raise ValueError("外部工具重名")
        routes[local] = remote
        schemas.append({"type": "function", "function": {
            "name": local, "description": item.get("description", ""),
            "parameters": item["inputSchema"]}})
    return routes, schemas

def invoke(rpc, routes, name, args):
    if name not in routes:
        raise ValueError("未批准的外部工具")
    result = rpc("tools/call", {"name": routes[name], "arguments": args})
    blocks = result["content"]
    if not blocks or any(b["type"] != "text" for b in blocks):
        raise ValueError("示例仅支持文本结果")
    text = "\n".join(b["text"] for b in blocks)
    if result.get("isError"):
        raise ValueError(text)
    return text
```

完整模块补齐了：

- `validate_arguments`：按输入 schema 做最小校验，整数参数拒绝 `bool`、浮点和字符串；
- `StdioClient`：每行一条 JSON-RPC 消息；`initialize` 核对协议版本与 `tools` 能力，发送 `notifications/initialized`，`tools/list` 处理 `nextCursor` 并防止游标循环；限定超时、单行响应长度、请求 ID 匹配；超时立即关闭并回收子进程；诊断写入 stderr，不污染 stdout；
- `McpSession`：保存本地路由、schema 与最近一次调用信息，协议请求 ID 与模型调用 ID 分开记录；
- 固定启动命令为仓库示例程序 [mcp_demo_server.py](../src/agent_harness_from_scratch/mcp_demo_server.py)，模型不能选择命令。示例服务分两页声明 `add` 与 `delete_file`，但只实际计算 `add`，不执行删除。

## 接回循环

在 [loop.py](../src/agent_harness_from_scratch/loop.py) 中：

- 主任务传入 `mcp` 会话时，在构造 `allowed` 之前把 `mcp.schemas` 加入 schemas；子任务不传，因此不继承外部工具。
- `execute` 中外部路由放在 `file_tool` 兜底分支之前；调用成功记录 `mcp` 事件并返回文本，异常也先记录 `mcp` 事件再抛出，由循环映射为原 `tool_call_id` 的错误观察。
- 外部工具失败不会自动重试；超时会关闭连接并清理子进程，后续调用得到“连接已关闭”的错误观察。
- 批准表来自本地配置，不能由模型或检查点修改。

## 工作台与回放

1. 启动 `python3 -m src.agent_harness_from_scratch`，左侧“场景”选择“MCP 外部工具 · 离线”。
2. 左侧“获准的本地服务”选择 `math（仅批准 add）`。
3. 点击发送。观察右侧时间线：主任务有 `math__add()` 调用，随后出现“MCP · add”事件；点选它，“事件详情”显示服务名、远端名、请求 ID 和返回文本 `14`。子任务请求的 Tools 中只有内置 `add`，没有 `math__add` 或 `math__delete_file`。
4. 观察事件详情里的 schemas：只有 `math__add`，服务声明的 `delete_file` 没有暴露。

命令行复现：

```bash
python3 -m src.agent_harness_from_scratch --scenario mcp --html replay-mcp.html
```

测试 [test_mcp.py](../src/agent_harness_from_scratch/test_mcp.py) 覆盖：前缀过滤与重名、未批准工具不暴露也不能直接调用、服务端 `isError` 与本地参数错误都变成可见错误观察、超时后子进程已被回收、离线答案仍为 `14`、子任务不继承外部工具。

## 练习

完成 [starter.py](../src/exercises/lesson_17_mcp/starter.py) 中的 `expose(items, approved)`。把[测试](../src/exercises/lesson_17_mcp/test_solution.py)里的 `from .solution` 临时换成 `from .starter`，运行：

```bash
python3 -m unittest src.exercises.lesson_17_mcp.test_solution
```

测试覆盖只暴露获准工具、`math__` 前缀隔离、重复声明报错、非法输入 schema 与空名称拒绝。[参考答案](../src/exercises/lesson_17_mcp/solution.py)

## 能力边界与下一课

- 只示范文本结果和本地 stdio 服务；MCP 的资源、提示模板、远程认证、流式传输和通用客户端留作选修。
- 示例仅固定启动仓库内程序；不要允许模型或远端声明选择任意本地命令。
- 服务声明的 schema 与返回文本都属于外部不可信输入；批准与参数校验必须在本地完成。子进程超时/关闭要回收，避免残留。
- 反例题：直接拼接同名工具会让路由冲突；把“服务声明了 `delete_file`”当成授权，等于把权限交给远端。另一个反例是超时后自动重试非幂等工具，可能重复产生副作用。
- 现在同一个任务有内置 `add` 与外部 `math__add` 等多条执行路径。下一课的问题是：**怎样用可重复的离线评测比较这些实现，并发现“答对但违反约束”的情况？** 见[第 18 课](18-evaluation.md)。
