# agent harness from scratch

[English](README.en.md) | **中文**

<div align="center">
<pre>
🟦🟦🟦🟦🟦 🟩　　　🟩 🟨🟨🟨🟨🟨 🟧🟧🟧🟧🟧
🟦　　　🟦 🟩　　　🟩 🟨　　　　 🟧　　　　
🟦🟦🟦🟦🟦 🟩🟩🟩🟩🟩 🟨🟨🟨🟨　 🟧🟧🟧🟧🟧
🟦　　　🟦 🟩　　　🟩 🟨　　　　 　　　　🟧
🟦　　　🟦 🟩　　　🟩 🟨　　　　 🟧🟧🟧🟧🟧
</pre>
</div>

从最简单的循环开始，一步步用 Python 构建 Agent harness 的学习课程。

第一次阅读请先看[课程导论](doc/00-intro.md)：课程目的、先决要求与整体学习思路。
想在一篇文章里建立全局理解，可以阅读单篇长教程：[build an agent harness from scratch in 30 mins](doc/harness-in-30-mins.md)。

## 目录

- `doc/`：每课讲解
- `src/lessons/`：每课独立可运行的演示快照
- `src/exercises/`：每课练习起点、参考答案与测试
- `src/agent_harness_from_scratch/`：课程后期整理出的完整 harness

## 整体交互时序

Agent（harness）与 LLM 的交互可以概括为下面的时序：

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
    Note over A,L: 第 1-3 课：mock_model 代替 LLM<br/>第 4 课：接入真实 LLM<br/>第 5 课：使用原生 Tool Calling<br/>第 6 课：按预算裁剪上下文<br/>第 7 课：长期记忆与记忆注入<br/>第 8 课：执行权限控制<br/>第 9 课：计划与任务跟踪<br/>第 10 课：子 Agent 任务委派<br/>第 11-12 课：组合 Harness 与交互回放<br/>第 13-18 课：流式、压缩、恢复、技能、MCP 与评测
```

## 课程进度

| 课程 | 文档 | 演示代码 | 练习起点 | 参考答案 |
| --- | --- | --- | --- | --- |
| 导论：[课程导论](doc/00-intro.md) | [doc/00-intro.md](doc/00-intro.md) | — | — | — |
| 第 1 课：[Agent Loop](doc/01-loop.md) | [doc/01-loop.md](doc/01-loop.md) | `src/lessons/lesson_01_loop/` | `src/exercises/lesson_01_loop/starter/` | `src/exercises/lesson_01_loop/solution/` |
| 第 2 课：[Tool](doc/02-tools.md) | [doc/02-tools.md](doc/02-tools.md) | `src/lessons/lesson_02_tools/` | `src/exercises/lesson_02_tools/starter/` | `src/exercises/lesson_02_tools/solution/` |
| 第 3 课：[Messages](doc/03-messages.md) | [doc/03-messages.md](doc/03-messages.md) | `src/lessons/lesson_03_messages/` | `src/exercises/lesson_03_messages/starter/` | `src/exercises/lesson_03_messages/solution/` |
| 第 4 课：[LLM](doc/04-llm.md) | [doc/04-llm.md](doc/04-llm.md) | `src/lessons/lesson_04_llm/` | `src/exercises/lesson_04_llm/starter/` | `src/exercises/lesson_04_llm/solution/` |
| 第 5 课：[Tool Calling](doc/05-tool-calling.md) | [doc/05-tool-calling.md](doc/05-tool-calling.md) | `src/lessons/lesson_05_tool_calling/` | `src/exercises/lesson_05_tool_calling/starter/` | `src/exercises/lesson_05_tool_calling/solution/` |
| 第 6 课：[上下文工程](doc/06-context.md) | [doc/06-context.md](doc/06-context.md) | `src/lessons/lesson_06_context/` | `src/exercises/lesson_06_context/starter/` | `src/exercises/lesson_06_context/solution/` |
| 第 7 课：[Memory（长期记忆）](doc/07-memory.md) | [doc/07-memory.md](doc/07-memory.md) | `src/lessons/lesson_07_memory/` | `src/exercises/lesson_07_memory/starter/` | `src/exercises/lesson_07_memory/solution/` |
| 第 8 课：[Permission](doc/08-permission.md) | [doc/08-permission.md](doc/08-permission.md) | `src/lessons/lesson_08_permission/` | `src/exercises/lesson_08_permission/starter/` | `src/exercises/lesson_08_permission/solution/` |
| 第 9 课：[Planning](doc/09-planning.md) | [doc/09-planning.md](doc/09-planning.md) | `src/lessons/lesson_09_planning/` | `src/exercises/lesson_09_planning/starter/` | `src/exercises/lesson_09_planning/solution/` |
| 第 10 课：[SubAgent](doc/10-subagent.md) | [doc/10-subagent.md](doc/10-subagent.md) | `src/lessons/lesson_10_subagent/` | `src/exercises/lesson_10_subagent/starter/` | `src/exercises/lesson_10_subagent/solution/` |
| 第 11 课：[组装 Harness](doc/11-harness.md) | [doc/11-harness.md](doc/11-harness.md) | `src/lessons/lesson_11_harness/` | `src/exercises/lesson_11_harness/starter.py` | `src/exercises/lesson_11_harness/solution.py` |
| 第 12 课：[交互回放](doc/12-replay.md) | [doc/12-replay.md](doc/12-replay.md) | `src/agent_harness_from_scratch/` | `src/exercises/lesson_12_replay/starter.py` | `src/exercises/lesson_12_replay/solution.py` |
| 第 13 课：[Streaming 与实时信息流](doc/13-streaming.md) | [doc/13-streaming.md](doc/13-streaming.md) | `src/agent_harness_from_scratch/streaming.py` | `src/exercises/lesson_13_streaming/starter.py` | `src/exercises/lesson_13_streaming/solution.py` |
| 第 14 课：[Token 预算与上下文压缩](doc/14-context-budget.md) | [doc/14-context-budget.md](doc/14-context-budget.md) | `src/agent_harness_from_scratch/context_budget.py` | `src/exercises/lesson_14_context_budget/starter.py` | `src/exercises/lesson_14_context_budget/solution.py` |
| 第 15 课：[Session、Checkpoint 与中断恢复](doc/15-checkpoint.md) | [doc/15-checkpoint.md](doc/15-checkpoint.md) | `src/agent_harness_from_scratch/checkpoint.py` | `src/exercises/lesson_15_checkpoint/starter.py` | `src/exercises/lesson_15_checkpoint/solution.py` |
| 第 16 课：[Skills 与渐进式加载](doc/16-skills.md) | [doc/16-skills.md](doc/16-skills.md) | `src/agent_harness_from_scratch/skills.py` | `src/exercises/lesson_16_skills/starter.py` | `src/exercises/lesson_16_skills/solution.py` |
| 第 17 课：[通过 MCP 接入外部工具](doc/17-mcp.md) | [doc/17-mcp.md](doc/17-mcp.md) | `src/agent_harness_from_scratch/mcp_tools.py` | `src/exercises/lesson_17_mcp/starter.py` | `src/exercises/lesson_17_mcp/solution.py` |
| 第 18 课：[Evaluation 与行为回归](doc/18-evaluation.md) | [doc/18-evaluation.md](doc/18-evaluation.md) | `src/agent_harness_from_scratch/evaluation.py` | `src/exercises/lesson_18_evaluation/starter.py` | `src/exercises/lesson_18_evaluation/solution.py` |

## 学习路线与综合实验

从第 11 课开始，在项目根目录运行 `python3 -m src.agent_harness_from_scratch`，打开[本地工作台](http://127.0.0.1:8765/)。左侧切换笔记、算术、技能复核、MCP 外部工具或真实模型任务，右侧点击时序箭头，查看每轮消息和上下文变化。用 Ctrl+C 停止服务。“自由任务”会累积同一会话的对话记录、时序图和 `memory.json`；输入 `/clear` 可清空聊天记录、Context 和时序图，但不会撤销 `memory.json` 等文件的修改。

右上角“设置”可调整 Context 消息上限、流式模式、结构化事实压缩及其输入上限/预留量、完成 N 轮后暂停；左侧提供“暂停/恢复任务”、技能目录、获准的本地服务以及评测集选择和运行入口。第 13–18 课的[编写大纲](doc/13-18-outline.md)保留了设计约定与验收标准。

- **第 1–3 课**用同一个计数器观察决策、执行和历史。先预测目标为 3 时模型要调用几次，再检查最后一次 done。
- **第 4–6 课**依次替换模型、动作协议和上下文窗口。第 3 课的 tool 是本地约定，第 4 课用普通文本回传观察，第 5 课才正式按调用 ID 配对。
- **第 7 课是第一个非算术任务**。入口接受用户原话，用两次对话学习保存和回忆偏好。第 8 课让用户用自然语言操作工作区文件。
- **第 9–10 课**用可核对结果的算术题分别观察计划和委派。第 11 课再用同一个循环处理日常任务与计算任务。
- **[第 11 课 · 组装 Harness](doc/11-harness.md)** 在[同一个循环](src/lessons/lesson_11_harness/loop.py)中组合这些能力。[练习与答案](src/exercises/lesson_11_harness/)
- **[第 12 课 · 交互回放](doc/12-replay.md)** 逐步检查 Client、Harness、LLM 和工具之间的消息，复现上下文裁剪导致的失败。[练习与答案](src/exercises/lesson_12_replay/)
- **第 13–14 课**把模型回复拆成分片实时展示，并在输入预算内按完整调用组裁剪、用结构化事实补回关键结果。
- **第 15–16 课**保存与恢复任务状态，以及只注入技能目录、按需读取指南正文。
- **第 17–18 课**通过本地 MCP 服务接入受控外部工具，并用离线评测集检查能力、行为约束与成本。

先体验最终效果。以下命令无需 API Key，笔记示例输出待办首行，算术示例输出 14。用浏览器打开生成的 HTML，在算术回放中跳到事件 30 对照 History 和 Context。回放含明文消息及工具数据，分享前请脱敏。

```bash
python3 -m src.agent_harness_from_scratch --notes --html replay-notes.html
python3 -m src.agent_harness_from_scratch --html replay.html
python3 -m unittest discover
```

第 13–18 课的离线实验命令：

```bash
python3 -m src.agent_harness_from_scratch --stream --html replay-stream.html
python3 -m src.agent_harness_from_scratch --budget 5 --compact --html replay-compact.html
python3 -m src.agent_harness_from_scratch --checkpoint state.json --stop-after 2
python3 -m src.agent_harness_from_scratch --resume state.json
python3 -m src.agent_harness_from_scratch --scenario skills --html replay-skills.html
python3 -m src.agent_harness_from_scratch --scenario mcp --html replay-mcp.html
python3 -m src.agent_harness_from_scratch.evaluation --json report.json
```

## 运行

需要 Python 3.10+，无第三方依赖。在项目根目录执行：

```bash
python3 -m src.lessons.lesson_01_loop.loop
python3 -m src.lessons.lesson_02_tools.loop
python3 -m src.lessons.lesson_03_messages.loop
python3 -m src.lessons.lesson_04_llm.loop
python3 -m src.lessons.lesson_05_tool_calling.loop
python3 -m src.lessons.lesson_06_context.loop
python3 -m src.lessons.lesson_07_memory.loop
python3 -m src.lessons.lesson_08_permission.loop
python3 -m src.lessons.lesson_09_planning.loop
python3 -m src.lessons.lesson_10_subagent.loop
```

运行第 4-10 课需要先配置 OpenAI 兼容服务：

```bash
export LLM_BASE_URL="https://api.deepseek.com"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-flash"
```

第 11 课起的 Web 工作台与 `--live` 也可以直接读取项目根目录的 `config.json`。先复制模板，再填写 DeepSeek API Key：

```bash
cp config.example.json config.json
```

```json
{
  "llm": {
    "base_url": "https://api.deepseek.com",
    "api_key": "sk-...",
    "model": "deepseek-flash"
  }
}
```

`config.json` 已加入 `.gitignore`，不会被提交到 Git。环境变量优先于配置文件；修改配置后需要重启 Web 服务。`config.example.json` 只保留占位符，不包含真实密钥。

详细说明见 [doc/04-llm.md](doc/04-llm.md)、[doc/05-tool-calling.md](doc/05-tool-calling.md)、[doc/06-context.md](doc/06-context.md)、[doc/07-memory.md](doc/07-memory.md)、[doc/08-permission.md](doc/08-permission.md)、[doc/09-planning.md](doc/09-planning.md)、[doc/10-subagent.md](doc/10-subagent.md)、[doc/11-harness.md](doc/11-harness.md)、[doc/12-replay.md](doc/12-replay.md) 以及第 13–18 课文档。

运行参考答案：

```bash
python3 -m src.exercises.lesson_02_tools.solution.loop
python3 -m src.exercises.lesson_03_messages.solution.loop
python3 -m src.exercises.lesson_04_llm.solution.loop
python3 -m src.exercises.lesson_05_tool_calling.solution.loop
python3 -m src.exercises.lesson_06_context.solution.loop
python3 -m src.exercises.lesson_07_memory.solution.loop
python3 -m src.exercises.lesson_08_permission.solution.loop
python3 -m src.exercises.lesson_09_planning.solution.loop
python3 -m src.exercises.lesson_10_subagent.solution.loop
```

运行测试：

```bash
python3 -m unittest src.exercises.lesson_01_loop.test_solution
python3 -m unittest src.exercises.lesson_02_tools.test_solution
python3 -m unittest src.exercises.lesson_03_messages.test_solution
python3 -m unittest src.exercises.lesson_04_llm.test_solution
python3 -m unittest src.exercises.lesson_05_tool_calling.test_solution
python3 -m unittest src.exercises.lesson_06_context.test_solution
python3 -m unittest src.exercises.lesson_07_memory.test_solution
python3 -m unittest src.exercises.lesson_08_permission.test_solution
python3 -m unittest src.exercises.lesson_09_planning.test_solution
python3 -m unittest src.exercises.lesson_10_subagent.test_solution
python3 -m unittest src.exercises.lesson_11_harness.test_solution
python3 -m unittest src.exercises.lesson_12_replay.test_solution
python3 -m unittest src.exercises.lesson_13_streaming.test_solution
python3 -m unittest src.exercises.lesson_14_context_budget.test_solution
python3 -m unittest src.exercises.lesson_15_checkpoint.test_solution
python3 -m unittest src.exercises.lesson_16_skills.test_solution
python3 -m unittest src.exercises.lesson_17_mcp.test_solution
python3 -m unittest src.exercises.lesson_18_evaluation.test_solution
```

第 13–18 课的集成测试位于 `src/agent_harness_from_scratch/`：

```bash
python3 -m unittest src.agent_harness_from_scratch.test_streaming
python3 -m unittest src.agent_harness_from_scratch.test_context_budget
python3 -m unittest src.agent_harness_from_scratch.test_checkpoint
python3 -m unittest src.agent_harness_from_scratch.test_skills
python3 -m unittest src.agent_harness_from_scratch.test_mcp
python3 -m unittest src.agent_harness_from_scratch.test_evaluation
```

## 约定

- 第 1–10 课演示代码冻结在 `src/lessons/lesson_XX_topic/`，不随后续课程修改。
- 第 11 课起的完整 harness、实验模块和 Web 工作台位于 `src/agent_harness_from_scratch/`。
- 各课练习独立放在 `src/exercises/lesson_XX_topic/`，不污染演示代码。
- 详细讲解放在 `doc/`，根目录 README 只做课程导航。

## 许可协议

本项目采用双协议（Dual License），文档与代码分别适用不同协议，**禁止任何形式的商业用途**。

- **文档、教程与图文素材**（包括 `doc/`、`README.md` 以及项目中的讲解、示意图和其他文字/图片内容）：采用 [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)](https://creativecommons.org/licenses/by-nc-sa/4.0/) 协议，完整文本见 [`LICENSE-CONTENT`](LICENSE-CONTENT)。
  - 允许在非商业目的下复制、转载、改编和分享；
  - 必须保留署名、注明协议并提供协议链接；
  - 改编作品必须以相同协议（CC BY-NC-SA 4.0）共享；
  - **不得用于任何商业用途**。
- **源代码**（包括 `src/` 下的全部代码及相关脚本）：采用 [PolyForm Noncommercial License 1.0.0 (PolyForm-Noncommercial-1.0.0)](https://polyformproject.org/licenses/noncommercial/1.0.0) 协议，完整文本见 [`LICENSE-CODE`](LICENSE-CODE)。
  - 仅允许用于非商业目的，包括个人学习、研究、实验、教学及非商业组织内部使用；
  - 分发代码或基于代码的新作品时，必须附带本协议文本或协议链接；
  - **不得用于任何商业用途**。
- 如需商业授权，请另行联系项目维护者取得书面许可。
