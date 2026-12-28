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

Start with the [course introduction](doc/00-intro.md) (in Chinese) for the goals, prerequisites and learning approach.
For a single-article walkthrough, read [build an agent harness from scratch in 30 mins](doc/harness-in-30-mins.md) (in Chinese).

## Layout

- `doc/`: lesson write-ups (in Chinese)
- `src/lessons/`: self-contained runnable demo snapshots for each lesson
- `src/exercises/`: starter code, reference solutions, and tests for each lesson
- `src/agent_harness_from_scratch/`: the complete harness assembled at the end of the course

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
    Note over A,L: Lesson 1-3: mock_model replaces the LLM<br/>Lesson 4: connect a real LLM<br/>Lesson 5: use native Tool Calling<br/>Lesson 6: trim context to fit a budget<br/>Lesson 7: long-term memory and injection<br/>Lesson 8: execution permission control<br/>Lesson 9: planning and task tracking<br/>Lesson 10: sub-agent delegation<br/>Lessons 11-12: assemble the harness and replay<br/>Lessons 13-18: streaming, compaction, checkpoint, skills, MCP, evaluation
```

## Course progress

| Lesson | Doc | Demo code | Starter | Solution |
| --- | --- | --- | --- | --- |
| Introduction: [Course introduction](doc/00-intro.md) | [doc/00-intro.md](doc/00-intro.md) | — | — | — |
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
| Lesson 11: [Assemble the harness](doc/11-harness.md) | [doc/11-harness.md](doc/11-harness.md) | `src/lessons/lesson_11_harness/` | `src/exercises/lesson_11_harness/starter.py` | `src/exercises/lesson_11_harness/solution.py` |
| Lesson 12: [Replay a run](doc/12-replay.md) | [doc/12-replay.md](doc/12-replay.md) | `src/agent_harness_from_scratch/` | `src/exercises/lesson_12_replay/starter.py` | `src/exercises/lesson_12_replay/solution.py` |
| Lesson 13: [Streaming and live events](doc/13-streaming.md) | [doc/13-streaming.md](doc/13-streaming.md) | `src/agent_harness_from_scratch/streaming.py` | `src/exercises/lesson_13_streaming/starter.py` | `src/exercises/lesson_13_streaming/solution.py` |
| Lesson 14: [Token budget and context compaction](doc/14-context-budget.md) | [doc/14-context-budget.md](doc/14-context-budget.md) | `src/agent_harness_from_scratch/context_budget.py` | `src/exercises/lesson_14_context_budget/starter.py` | `src/exercises/lesson_14_context_budget/solution.py` |
| Lesson 15: [Session, checkpoint and resume](doc/15-checkpoint.md) | [doc/15-checkpoint.md](doc/15-checkpoint.md) | `src/agent_harness_from_scratch/checkpoint.py` | `src/exercises/lesson_15_checkpoint/starter.py` | `src/exercises/lesson_15_checkpoint/solution.py` |
| Lesson 16: [Skills and progressive loading](doc/16-skills.md) | [doc/16-skills.md](doc/16-skills.md) | `src/agent_harness_from_scratch/skills.py` | `src/exercises/lesson_16_skills/starter.py` | `src/exercises/lesson_16_skills/solution.py` |
| Lesson 17: [External tools via MCP](doc/17-mcp.md) | [doc/17-mcp.md](doc/17-mcp.md) | `src/agent_harness_from_scratch/mcp_tools.py` | `src/exercises/lesson_17_mcp/starter.py` | `src/exercises/lesson_17_mcp/solution.py` |
| Lesson 18: [Evaluation and behavior regression](doc/18-evaluation.md) | [doc/18-evaluation.md](doc/18-evaluation.md) | `src/agent_harness_from_scratch/evaluation.py` | `src/exercises/lesson_18_evaluation/starter.py` | `src/exercises/lesson_18_evaluation/solution.py` |

## Learning path

From lesson 11, run `python3 -m src.agent_harness_from_scratch` and open the [local workbench](http://127.0.0.1:8765/). Run a task on the left and select an arrow on the right to inspect messages and context changes. Press Ctrl+C to stop. In “Free task” mode, chat history, the sequence diagram and `memory.json` accumulate across turns; send `/clear` to clear the chat, context and timeline without rolling back changes to `memory.json` and other files.

The Settings dialog adjusts the Context message limit, streaming mode, structured-fact compaction (limit/reserve), and pause-after-N-rounds. The left panel provides pause/resume, skill catalog and approved local MCP service selectors, and an evaluation-set runner. The [Lessons 13–18 outline](doc/13-18-outline.md) keeps the design conventions and acceptance criteria (in Chinese).

Lessons 1–3 use a deterministic counter. Lessons 4–6 introduce model I/O, tool calls and a bounded message window. Lesson 7 introduces free-form user requests through preference recall. Lesson 8 acts on workspace files. Lessons 9–10 use arithmetic to make planning and delegation easy to verify. Try the combined memory and file-reading task with `python3 -m src.agent_harness_from_scratch --notes --html replay-notes.html`. The final labs combine these features in [one loop](src/agent_harness_from_scratch/loop.py).

- [11 · Assemble the harness](doc/11-harness.md) · [Exercise](src/exercises/lesson_11_harness/)
- [12 · Replay a run](doc/12-replay.md) · [Exercise](src/exercises/lesson_12_replay/)
- [13 · Streaming](doc/13-streaming.md) · [Exercise](src/exercises/lesson_13_streaming/)
- [14 · Context budget](doc/14-context-budget.md) · [Exercise](src/exercises/lesson_14_context_budget/)
- [15 · Checkpoint and resume](doc/15-checkpoint.md) · [Exercise](src/exercises/lesson_15_checkpoint/)
- [16 · Skills](doc/16-skills.md) · [Exercise](src/exercises/lesson_16_skills/)
- [17 · MCP tools](doc/17-mcp.md) · [Exercise](src/exercises/lesson_17_mcp/)
- [18 · Evaluation](doc/18-evaluation.md) · [Exercise](src/exercises/lesson_18_evaluation/)

Run the offline example and open the generated HTML locally. The expected answer is 14. The trace contains plaintext messages and tool data.

```bash
python3 -m src.agent_harness_from_scratch --html replay.html
python3 -m unittest discover
```

Offline commands for lessons 13–18:

```bash
python3 -m src.agent_harness_from_scratch --stream --html replay-stream.html
python3 -m src.agent_harness_from_scratch --budget 5 --compact --html replay-compact.html
python3 -m src.agent_harness_from_scratch --checkpoint state.json --stop-after 2
python3 -m src.agent_harness_from_scratch --resume state.json
python3 -m src.agent_harness_from_scratch --scenario skills --html replay-skills.html
python3 -m src.agent_harness_from_scratch --scenario mcp --html replay-mcp.html
python3 -m src.agent_harness_from_scratch.evaluation --json report.json
```

## Running

Requires Python 3.10+ with no third-party dependencies. Run from the project root:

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
export LLM_BASE_URL="https://api.deepseek.com"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-flash"
```

From lesson 11, the web workbench and `--live` can also read `config.json` from the project root. Copy the template and fill in your DeepSeek API key:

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

`config.json` is listed in `.gitignore` and will not be committed to Git. Environment variables take precedence over the config file; restart the web service after changing the config. `config.example.json` contains placeholders only and no real key.

See [doc/04-llm.md](doc/04-llm.md), [doc/05-tool-calling.md](doc/05-tool-calling.md), [doc/06-context.md](doc/06-context.md), [doc/07-memory.md](doc/07-memory.md), [doc/08-permission.md](doc/08-permission.md), [doc/09-planning.md](doc/09-planning.md), [doc/10-subagent.md](doc/10-subagent.md), [doc/11-harness.md](doc/11-harness.md), [doc/12-replay.md](doc/12-replay.md), and the lesson 13–18 docs for details.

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
python3 -m unittest src.exercises.lesson_11_harness.test_solution
python3 -m unittest src.exercises.lesson_12_replay.test_solution
python3 -m unittest src.exercises.lesson_13_streaming.test_solution
python3 -m unittest src.exercises.lesson_14_context_budget.test_solution
python3 -m unittest src.exercises.lesson_15_checkpoint.test_solution
python3 -m unittest src.exercises.lesson_16_skills.test_solution
python3 -m unittest src.exercises.lesson_17_mcp.test_solution
python3 -m unittest src.exercises.lesson_18_evaluation.test_solution
```

Integration tests for lessons 13–18 live in `src/agent_harness_from_scratch/`:

```bash
python3 -m unittest src.agent_harness_from_scratch.test_streaming
python3 -m unittest src.agent_harness_from_scratch.test_context_budget
python3 -m unittest src.agent_harness_from_scratch.test_checkpoint
python3 -m unittest src.agent_harness_from_scratch.test_skills
python3 -m unittest src.agent_harness_from_scratch.test_mcp
python3 -m unittest src.agent_harness_from_scratch.test_evaluation
```

## Conventions

- Demo code for lessons 1–10 is frozen in `src/lessons/lesson_XX_topic/` and is not modified by later lessons.
- The complete harness, experiment modules and web workbench for lessons 11–18 live in `src/agent_harness_from_scratch/`.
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
