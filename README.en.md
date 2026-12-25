# agent harness from scratch

**English** | [中文](README.md)

<div align="center">
<pre>
🟦🟦🟦🟦🟦 🟩　　　🟩 🟨🟨🟨🟨🟨 🟧🟧🟧🟧🟧
🟦　　　🟦 🟩　　　🟩 🟨　　　　 🟧　　　　
🟦🟦🟦🟦🟦 🟩🟩🟩🟩🟩 🟨🟨🟨🟨　 🟧🟧🟧🟧🟧
🟦　　　🟦 🟩　　　🟩 🟨　　　　 　　　　🟧
🟦　　　🟦 🟩　　　🟩 🟨　　　　 🟧🟧🟧🟧🟧
</pre>
</div>

A hands-on course that builds an agent harness in Python, starting from the simplest loop.

## Layout

- `doc/`: lesson write-ups (in Chinese)
- `src/lessons/`: self-contained runnable demo snapshots for each lesson
- `src/exercises/`: starter code, reference solutions, and tests for each lesson
- `src/ezharness/`: the complete harness assembled at the end of the course (to be added)

## Overall interaction sequence

The interaction between the agent (harness) and the LLM can be summarized as follows:

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant A as Agent / Harness
    participant L as LLM
    participant T as Tools

    U->>A: submit target
    A->>A: initialize messages (system + user)
    loop each turn until done or max_steps is reached
        A->>L: send message history messages
        L-->>A: return next action (tool call or done)
        A->>A: parse action and append assistant message
        alt action is done
            A-->>U: return final result and message history
        else action is a tool call
            A->>T: execute tool by name and arguments
            T-->>A: return tool result
            A->>A: append tool observation message
        end
    end
    Note over A,L: Lesson 1-3: mock_model replaces the LLM<br/>Lesson 4: connect a real LLM<br/>Lesson 5: use native Tool Calling<br/>Lesson 6: trim context to fit a budget<br/>Lesson 7: long-term memory and injection<br/>Lesson 8: execution permission control<br/>Lesson 9: planning and task tracking<br/>Lesson 10: sub-agent delegation
```

## Course progress

| Lesson | Doc | Demo code | Starter | Solution |
| --- | --- | --- | --- | --- |
| Lesson 1: [Agent Loop](doc/01-loop.md) | [doc/01-loop.md](doc/01-loop.md) | `src/lessons/lesson_01_loop/` | `src/exercises/lesson_01_loop/starter/` | `src/exercises/lesson_01_loop/solution/` |
| Lesson 2: [Tool](doc/02-tools.md) | [doc/02-tools.md](doc/02-tools.md) | `src/lessons/lesson_02_tools/` | `src/exercises/lesson_02_tools/starter/` | `src/exercises/lesson_02_tools/solution/` |
| Lesson 3: [Messages](doc/03-messages.md) | [doc/03-messages.md](doc/03-messages.md) | `src/lessons/lesson_03_messages/` | `src/exercises/lesson_03_messages/starter/` | `src/exercises/lesson_03_messages/solution/` |
| Lesson 4: [LLM](doc/04-llm.md) | [doc/04-llm.md](doc/04-llm.md) | `src/lessons/lesson_04_llm/` | `src/exercises/lesson_04_llm/starter/` | `src/exercises/lesson_04_llm/solution/` |
| Lesson 5: [Tool Calling](doc/05-tool-calling.md) | [doc/05-tool-calling.md](doc/05-tool-calling.md) | `src/lessons/lesson_05_tool_calling/` | `src/exercises/lesson_05_tool_calling/starter/` | `src/exercises/lesson_05_tool_calling/solution/` |
| Lesson 6: [Context Engineering](doc/06-context.md) | [doc/06-context.md](doc/06-context.md) | `src/lessons/lesson_06_context/` | `src/exercises/lesson_06_context/starter/` | `src/exercises/lesson_06_context/solution/` |
| Lesson 7: [Memory (long-term memory)](doc/07-memory.md) | [doc/07-memory.md](doc/07-memory.md) | `src/lessons/lesson_07_memory/` | `src/exercises/lesson_07_memory/starter/` | `src/exercises/lesson_07_memory/solution/` |
| Lesson 8: [Permission](doc/08-permission.md) | [doc/08-permission.md](doc/08-permission.md) | `src/lessons/lesson_08_permission/` | `src/exercises/lesson_08_permission/starter/` | `src/exercises/lesson_08_permission/solution/` |
| Lesson 9: [Planning](doc/09-planning.md) | [doc/09-planning.md](doc/09-planning.md) | `src/lessons/lesson_09_planning/` | `src/exercises/lesson_09_planning/starter/` | `src/exercises/lesson_09_planning/solution/` |
| Lesson 10: [SubAgent](doc/10-subagent.md) | [doc/10-subagent.md](doc/10-subagent.md) | `src/lessons/lesson_10_subagent/` | `src/exercises/lesson_10_subagent/starter/` | `src/exercises/lesson_10_subagent/solution/` |

## Running

Requires Python 3 with no third-party dependencies. Run from the project root:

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

Lessons 4-10 require an OpenAI-compatible service to be configured first:

```bash
export LLM_BASE_URL="https://api.deepseek.com/v1"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-chat"
```

See [doc/04-llm.md](doc/04-llm.md), [doc/05-tool-calling.md](doc/05-tool-calling.md), [doc/06-context.md](doc/06-context.md), [doc/07-memory.md](doc/07-memory.md), [doc/08-permission.md](doc/08-permission.md), [doc/09-planning.md](doc/09-planning.md), and [doc/10-subagent.md](doc/10-subagent.md) for details.

Running the reference solutions:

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

Running the tests:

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

## Conventions

- Each lesson's demo code is frozen in `src/lessons/lesson_XX_topic/` and is not modified by later lessons.
- Each lesson's exercises live independently in `src/exercises/lesson_XX_topic/` without polluting the demo code.
- Detailed explanations live in `doc/`; the root README only provides course navigation.

## License

This project uses a dual license: documentation and code are covered by different licenses, and **commercial use of any kind is prohibited**.

- **Documentation, tutorials, and media assets** (including `doc/`, `README.md`, and any explanations, diagrams, or other textual/image content in the project): licensed under [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)](https://creativecommons.org/licenses/by-nc-sa/4.0/); the full text is in [`LICENSE-CONTENT`](LICENSE-CONTENT).
  - You may copy, redistribute, adapt, and share for non-commercial purposes;
  - You must give appropriate credit, link to the license, and indicate if changes were made;
  - Adapted material must be shared under the same license (CC BY-NC-SA 4.0);
  - **Commercial use is not permitted**.
- **Source code** (all code under `src/` and related scripts): licensed under [PolyForm Noncommercial License 1.0.0 (PolyForm-Noncommercial-1.0.0)](https://polyformproject.org/licenses/noncommercial/1.0.0); the full text is in [`LICENSE-CODE`](LICENSE-CODE).
  - Use is limited to non-commercial purposes, including personal study, research, experimentation, teaching, and use within non-commercial organizations;
  - When distributing the code or new works based on it, you must include the license text or a link to it;
  - **Commercial use is not permitted**.
- For commercial licensing, contact the project maintainer for written permission.
