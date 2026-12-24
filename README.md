# agent harness from scratch

从最简单的循环开始，一步步用 Python 构建 Agent harness 的学习课程。

## 目录

- `doc/`：每课讲解
- `src/lessons/`：每课独立可运行的演示快照
- `src/exercises/`：每课练习起点、参考答案与测试
- `src/ezharness/`：课程后期整理出的完整 harness（待补充）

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
    Note over A,L: 第 1-3 课：mock_model 代替 LLM<br/>第 4 课：接入真实 LLM<br/>第 5 课：使用原生 Tool Calling<br/>第 6 课：按预算裁剪上下文<br/>第 7 课：长期记忆与记忆注入<br/>第 8 课：执行权限控制<br/>第 9 课：计划与任务跟踪<br/>第 10 课：子 Agent 任务委派
```

## 课程进度

| 课程 | 文档 | 演示代码 | 练习起点 | 参考答案 |
| --- | --- | --- | --- | --- |
| 第 1 课：Agent Loop | [doc/01-loop.md](doc/01-loop.md) | `src/lessons/lesson_01_loop/` | `src/exercises/lesson_01_loop/starter/` | `src/exercises/lesson_01_loop/solution/` |
| 第 2 课：Tool | [doc/02-tools.md](doc/02-tools.md) | `src/lessons/lesson_02_tools/` | `src/exercises/lesson_02_tools/starter/` | `src/exercises/lesson_02_tools/solution/` |
| 第 3 课：Messages | [doc/03-messages.md](doc/03-messages.md) | `src/lessons/lesson_03_messages/` | `src/exercises/lesson_03_messages/starter/` | `src/exercises/lesson_03_messages/solution/` |
| 第 4 课：LLM | [doc/04-llm.md](doc/04-llm.md) | `src/lessons/lesson_04_llm/` | `src/exercises/lesson_04_llm/starter/` | `src/exercises/lesson_04_llm/solution/` |
| 第 5 课：Tool Calling | [doc/05-tool-calling.md](doc/05-tool-calling.md) | `src/lessons/lesson_05_tool_calling/` | `src/exercises/lesson_05_tool_calling/starter/` | `src/exercises/lesson_05_tool_calling/solution/` |
| 第 6 课：上下文工程 | [doc/06-context.md](doc/06-context.md) | `src/lessons/lesson_06_context/` | `src/exercises/lesson_06_context/starter/` | `src/exercises/lesson_06_context/solution/` |
| 第 7 课：Memory（长期记忆） | [doc/07-memory.md](doc/07-memory.md) | `src/lessons/lesson_07_memory/` | `src/exercises/lesson_07_memory/starter/` | `src/exercises/lesson_07_memory/solution/` |
| 第 8 课：Permission | [doc/08-permission.md](doc/08-permission.md) | `src/lessons/lesson_08_permission/` | `src/exercises/lesson_08_permission/starter/` | `src/exercises/lesson_08_permission/solution/` |
| 第 9 课：Planning | [doc/09-planning.md](doc/09-planning.md) | `src/lessons/lesson_09_planning/` | `src/exercises/lesson_09_planning/starter/` | `src/exercises/lesson_09_planning/solution/` |
| 第 10 课：SubAgent | [doc/10-subagent.md](doc/10-subagent.md) | `src/lessons/lesson_10_subagent/` | `src/exercises/lesson_10_subagent/starter/` | `src/exercises/lesson_10_subagent/solution/` |

## 运行

需要 Python 3，无第三方依赖。在项目根目录执行：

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
export LLM_BASE_URL="https://api.deepseek.com/v1"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-chat"
```

详细说明见 [doc/04-llm.md](doc/04-llm.md)、[doc/05-tool-calling.md](doc/05-tool-calling.md)、[doc/06-context.md](doc/06-context.md)、[doc/07-memory.md](doc/07-memory.md)、[doc/08-permission.md](doc/08-permission.md)、[doc/09-planning.md](doc/09-planning.md) 和 [doc/10-subagent.md](doc/10-subagent.md)。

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
```

## 约定

- 每课演示代码冻结在 `src/lessons/lesson_XX_topic/`，不随后续课程修改。
- 每课练习独立放在 `src/exercises/lesson_XX_topic/`，不污染演示代码。
- 详细讲解放在 `doc/`，根目录 README 只做课程导航。

## License / 许可协议

本项目采用双协议（Dual License），文档与代码分别适用不同协议，**禁止任何形式的商业用途**。

This project is dual-licensed. Documentation and source code are covered by different licenses, and **any form of commercial use is strictly prohibited**.

### 中文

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

### English

- **Documentation, tutorials, and visual/text materials** (including `doc/`, `README.md`, explanations, diagrams, and other written or visual content): licensed under the [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)](https://creativecommons.org/licenses/by-nc-sa/4.0/) license. The full legal text is provided in [`LICENSE-CONTENT`](LICENSE-CONTENT).
  - You may copy, redistribute, adapt, and share the materials for non-commercial purposes only;
  - You must give appropriate credit, indicate the license, and provide a link to the license;
  - Adapted material must be shared under the same license (CC BY-NC-SA 4.0);
  - **Commercial use of any kind is prohibited**.
- **Source code** (including all code and scripts under `src/`): licensed under the [PolyForm Noncommercial License 1.0.0 (PolyForm-Noncommercial-1.0.0)](https://polyformproject.org/licenses/noncommercial/1.0.0). The full license text is provided in [`LICENSE-CODE`](LICENSE-CODE).
  - Permitted for non-commercial purposes only, including personal study, research, experimentation, teaching, and use by non-commercial organizations;
  - When distributing the code or new works based on it, you must include a copy of the license terms or the license URL;
  - **Commercial use of any kind is prohibited**.
- For commercial licensing, please contact the project maintainer to obtain separate written permission.
