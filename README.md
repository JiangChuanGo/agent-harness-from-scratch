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

从最简单的循环开始，一步步用 Python 构建 Agent harness。

## 目录

- `doc/`：每日讲解
- `src/days/`：第 1–6 日的独立可运行演示快照
- `src/agent_harness_from_scratch/`：完整 harness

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
```

## 章节

| 章节 | 文档 | 演示代码 |
| --- | --- | --- |
| 导论 | [从零构建 Agent Harness](doc/00-intro.md) | — |
| 第 1 天 | [从硬编码循环到原生 Tool Calling](doc/01-loop.md) | `src/days/day_01_loop/` |
| 第 2 天 | [上下文工程](doc/02-context.md) | `src/days/day_02_context/` |
| 第 3 天 | [用 Memory 让 Agent 拥有长期记忆](doc/03-memory.md) | `src/days/day_03_memory/` |
| 第 4 天 | [用 Permission 控制 Agent 的执行权限](doc/04-permission.md) | `src/days/day_04_permission/` |
| 第 5 天 | [用 Planning 完成复杂的多步骤任务](doc/05-planning.md) | `src/days/day_05_planning/` |
| 第 6 天 | [用 SubAgent 实现任务委派与协作](doc/06-subagent.md) | `src/days/day_06_subagent/` |
| 第 7 天 | [用同一个循环运行主任务和子任务](doc/07-harness.md) | `src/days/day_07_harness/` |
| 第 8 天 | [模型到底看到了什么？](doc/08-replay.md) | `src/agent_harness_from_scratch/` |
| 第 9 天 | [Streaming 与实时信息流](doc/09-streaming.md) | `src/agent_harness_from_scratch/streaming.py` |
| 第 10 天 | [Token 预算与上下文压缩](doc/10-context-budget.md) | `src/agent_harness_from_scratch/context_budget.py` |
| 第 11 天 | [Session、Checkpoint 与中断恢复](doc/11-checkpoint.md) | `src/agent_harness_from_scratch/checkpoint.py` |
| 第 12 天 | [Skills 与渐进式加载](doc/12-skills.md) | `src/agent_harness_from_scratch/skills.py` |
| 第 13 天 | [通过 MCP 接入外部工具](doc/13-mcp.md) | `src/agent_harness_from_scratch/mcp_tools.py` |
| 第 14 天 | [Evaluation 与行为回归](doc/14-evaluation.md) | `src/agent_harness_from_scratch/evaluation.py` |

## 运行

需要 Python 3.10+，无第三方依赖。在项目根目录执行第 1–6 日的演示：

```bash
python3 -m src.days.day_01_loop.loop
python3 -m src.days.day_02_context.loop
python3 -m src.days.day_03_memory.loop
python3 -m src.days.day_04_permission.loop
python3 -m src.days.day_05_planning.loop
python3 -m src.days.day_06_subagent.loop
```

按照下面步骤配置 API Key：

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
