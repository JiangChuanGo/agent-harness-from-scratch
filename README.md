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

- `doc/`：每日讲解
- `src/days/`：第 1–6 日的独立可运行演示快照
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
    loop 每一轮，直到最终回复或达到 max_steps
        A->>L: 发送消息历史 messages 和 tools schema
        L-->>A: 返回 tool_calls 或最终回复
        A->>A: 追加 assistant 消息
        alt 没有 tool_calls
            A-->>U: 返回最终结果和消息历史
        else 有 tool_calls
            A->>T: 按名字和参数执行工具
            T-->>A: 返回工具结果
            A->>A: 追加带 tool_call_id 的 tool 消息
        end
    end
    Note over A,L: 第 1 日：循环、消息与原生 Tool Calling<br/>第 2 日：按预算裁剪上下文<br/>第 3 日：长期记忆与记忆注入<br/>第 4 日：执行权限控制<br/>第 5 日：计划与任务跟踪<br/>第 6 日：子 Agent 任务委派<br/>第 7-8 日：组合 Harness 与交互回放<br/>第 9-14 日：流式、压缩、恢复、技能、MCP 与评测
```

## 课程进度

| 课程 | 文档 | 演示代码 |
| --- | --- | --- |
| 导论：[课程导论](doc/00-intro.md) | [doc/00-intro.md](doc/00-intro.md) | — |
| 1 日从零实现 harness：[从硬编码循环到 Tool Calling](doc/01-loop.md) | [doc/01-loop.md](doc/01-loop.md) | `src/days/day_01_loop/` |
| 2 日从零实现 harness：[上下文工程](doc/02-context.md) | [doc/02-context.md](doc/02-context.md) | `src/days/day_02_context/` |
| 3 日从零实现 harness：[Memory（长期记忆）](doc/03-memory.md) | [doc/03-memory.md](doc/03-memory.md) | `src/days/day_03_memory/` |
| 4 日从零实现 harness：[Permission](doc/04-permission.md) | [doc/04-permission.md](doc/04-permission.md) | `src/days/day_04_permission/` |
| 5 日从零实现 harness：[Planning](doc/05-planning.md) | [doc/05-planning.md](doc/05-planning.md) | `src/days/day_05_planning/` |
| 6 日从零实现 harness：[SubAgent](doc/06-subagent.md) | [doc/06-subagent.md](doc/06-subagent.md) | `src/days/day_06_subagent/` |
| 7 日从零实现 harness：[组装 Harness](doc/07-harness.md) | [doc/07-harness.md](doc/07-harness.md) | `src/days/day_07_harness/` |
| 8 日从零实现 harness：[交互回放](doc/08-replay.md) | [doc/08-replay.md](doc/08-replay.md) | `src/agent_harness_from_scratch/` |
| 9 日从零实现 harness：[Streaming 与实时信息流](doc/09-streaming.md) | [doc/09-streaming.md](doc/09-streaming.md) | `src/agent_harness_from_scratch/streaming.py` |
| 10 日从零实现 harness：[Token 预算与上下文压缩](doc/10-context-budget.md) | [doc/10-context-budget.md](doc/10-context-budget.md) | `src/agent_harness_from_scratch/context_budget.py` |
| 11 日从零实现 harness：[Session、Checkpoint 与中断恢复](doc/11-checkpoint.md) | [doc/11-checkpoint.md](doc/11-checkpoint.md) | `src/agent_harness_from_scratch/checkpoint.py` |
| 12 日从零实现 harness：[Skills 与渐进式加载](doc/12-skills.md) | [doc/12-skills.md](doc/12-skills.md) | `src/agent_harness_from_scratch/skills.py` |
| 13 日从零实现 harness：[通过 MCP 接入外部工具](doc/13-mcp.md) | [doc/13-mcp.md](doc/13-mcp.md) | `src/agent_harness_from_scratch/mcp_tools.py` |
| 14 日从零实现 harness：[Evaluation 与行为回归](doc/14-evaluation.md) | [doc/14-evaluation.md](doc/14-evaluation.md) | `src/agent_harness_from_scratch/evaluation.py` |

## 学习路线与综合实验

从第 7 日开始，在项目根目录运行 `python3 -m src.agent_harness_from_scratch`，打开[本地工作台](http://127.0.0.1:8765/)。左侧切换笔记、算术、技能复核、MCP 外部工具或真实模型任务，右侧点击时序箭头，查看每轮消息和上下文变化。用 Ctrl+C 停止服务。“自由任务”会累积同一会话的对话记录、时序图和 `memory.json`；输入 `/clear` 可清空聊天记录、Context 和时序图，但不会撤销 `memory.json` 等文件的修改。

右上角“设置”可调整 Context 消息上限、流式模式、结构化事实压缩及其输入上限/预留量、完成 N 轮后暂停；左侧提供“暂停/恢复任务”、技能目录、获准的本地服务以及评测集选择和运行入口。第 9–14 日的[编写大纲](doc/09-14-outline.md)保留了设计约定与验收标准。

- **第 1 日**从硬编码循环出发，依次加入模型决策、消息、真实大模型与原生 Tool Calling；`add_one` 只负责加 1，`add_two` 负责加 2，由模型按剩余距离选择工具。离线演示不需要 API Key，`--live` 可切换真实模型。
- **第 2 日**把完整历史与发送上下文分开，按预算保留最近的完整工具调用组。
- **第 3 日是第一个非算术任务**。入口接受用户原话，用两次对话学习保存和回忆偏好。第 4 日让用户用自然语言操作工作区文件。
- **第 5–6 日**用可核对结果的算术题分别观察计划和委派。第 7 日再用同一个循环处理日常任务与计算任务。
- **[第 7 日 · 组装 Harness](doc/07-harness.md)** 在[同一个循环](src/days/day_07_harness/loop.py)中组合这些能力。
- **[第 8 日 · 交互回放](doc/08-replay.md)** 逐步检查 Client、Harness、LLM 和工具之间的消息，复现上下文裁剪导致的失败。
- **第 9–10 日**把模型回复拆成分片实时展示，并在输入预算内按完整调用组裁剪、用结构化事实补回关键结果。
- **第 11–12 日**保存与恢复任务状态，以及只注入技能目录、按需读取指南正文。
- **第 13–14 日**通过本地 MCP 服务接入受控外部工具，并用离线评测集检查能力、行为约束与成本。

先体验最终效果。以下命令无需 API Key，笔记示例输出待办首行，算术示例输出 14。用浏览器打开生成的 HTML，在算术回放中跳到事件 30 对照 History 和 Context。回放含明文消息及工具数据，分享前请脱敏。

```bash
python3 -m src.agent_harness_from_scratch --notes --html replay-notes.html
python3 -m src.agent_harness_from_scratch --html replay.html
python3 -m unittest discover
```

第 9–14 日的离线实验命令：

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
python3 -m src.days.day_01_loop.loop
python3 -m src.days.day_02_context.loop
python3 -m src.days.day_03_memory.loop
python3 -m src.days.day_04_permission.loop
python3 -m src.days.day_05_planning.loop
python3 -m src.days.day_06_subagent.loop
```

第 1 日的离线演示不需要 API Key；加上 `--live` 以及运行第 2–6 日需要先配置 OpenAI 兼容服务：

```bash
export LLM_BASE_URL="https://api.deepseek.com"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-flash"
```

第 7 日起的 Web 工作台与 `--live` 也可以直接读取项目根目录的 `config.json`。先复制模板，再填写 DeepSeek API Key：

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

详细说明见 [doc/01-loop.md](doc/01-loop.md)、[doc/02-context.md](doc/02-context.md)、[doc/03-memory.md](doc/03-memory.md)、[doc/04-permission.md](doc/04-permission.md)、[doc/05-planning.md](doc/05-planning.md)、[doc/06-subagent.md](doc/06-subagent.md)、[doc/07-harness.md](doc/07-harness.md)、[doc/08-replay.md](doc/08-replay.md) 以及第 9–14 日文档。

运行集成测试：

```bash
python3 -m unittest discover
python3 -m unittest src.agent_harness_from_scratch.test_streaming
python3 -m unittest src.agent_harness_from_scratch.test_context_budget
python3 -m unittest src.agent_harness_from_scratch.test_checkpoint
python3 -m unittest src.agent_harness_from_scratch.test_skills
python3 -m unittest src.agent_harness_from_scratch.test_mcp
python3 -m unittest src.agent_harness_from_scratch.test_evaluation
```

## 约定

- 第 1–6 日演示代码冻结在 `src/days/day_XX_topic/`，不随后续课程修改。
- 第 7 日起的完整 harness、实验模块和 Web 工作台位于 `src/agent_harness_from_scratch/`。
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
