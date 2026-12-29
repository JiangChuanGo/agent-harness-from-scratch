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
- `src/lessons/`: self-contained runnable demo snapshots for lessons 1–6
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
    loop each turn until final reply or max_steps is reached
        A->>L: send message history messages and tools schema
        L-->>A: return tool_calls or final reply
        A->>A: append assistant message
        alt no tool_calls
            A-->>U: return final result and message history
        else has tool_calls
            A->>T: execute tool by name and arguments
            T-->>A: return tool result
            A->>A: append tool message with tool_call_id
        end
    end
    Note over A,L: Lesson 1: loop, messages and native Tool Calling<br/>Lesson 2: trim context to fit a budget<br/>Lesson 3: long-term memory and injection<br/>Lesson 4: execution permission control<br/>Lesson 5: planning and task tracking<br/>Lesson 6: sub-agent delegation<br/>Lessons 7-8: assemble the harness and replay<br/>Lessons 9-14: streaming, compaction, checkpoint, skills, MCP, evaluation
```

## Course progress

| Lesson | Doc | Demo code |
| --- | --- | --- |
| Introduction: [Course introduction](doc/00-intro.md) | [doc/00-intro.md](doc/00-intro.md) | — |
| Lesson 1: [From a hardcoded loop to Tool Calling](doc/01-loop.md) | [doc/01-loop.md](doc/01-loop.md) | `src/lessons/lesson_01_loop/` |
| Lesson 2: [Context Engineering](doc/02-context.md) | [doc/02-context.md](doc/02-context.md) | `src/lessons/lesson_02_context/` |
| Lesson 3: [Memory (long-term memory)](doc/03-memory.md) | [doc/03-memory.md](doc/03-memory.md) | `src/lessons/lesson_03_memory/` |
| Lesson 4: [Permission](doc/04-permission.md) | [doc/04-permission.md](doc/04-permission.md) | `src/lessons/lesson_04_permission/` |
| Lesson 5: [Planning](doc/05-planning.md) | [doc/05-planning.md](doc/05-planning.md) | `src/lessons/lesson_05_planning/` |
| Lesson 6: [SubAgent](doc/06-subagent.md) | [doc/06-subagent.md](doc/06-subagent.md) | `src/lessons/lesson_06_subagent/` |
| Lesson 7: [Assemble the harness](doc/07-harness.md) | [doc/07-harness.md](doc/07-harness.md) | `src/lessons/lesson_07_harness/` |
| Lesson 8: [Replay a run](doc/08-replay.md) | [doc/08-replay.md](doc/08-replay.md) | `src/agent_harness_from_scratch/` |
| Lesson 9: [Streaming and live events](doc/09-streaming.md) | [doc/09-streaming.md](doc/09-streaming.md) | `src/agent_harness_from_scratch/streaming.py` |
| Lesson 10: [Token budget and context compaction](doc/10-context-budget.md) | [doc/10-context-budget.md](doc/10-context-budget.md) | `src/agent_harness_from_scratch/context_budget.py` |
| Lesson 11: [Session, checkpoint and resume](doc/11-checkpoint.md) | [doc/11-checkpoint.md](doc/11-checkpoint.md) | `src/agent_harness_from_scratch/checkpoint.py` |
| Lesson 12: [Skills and progressive loading](doc/12-skills.md) | [doc/12-skills.md](doc/12-skills.md) | `src/agent_harness_from_scratch/skills.py` |
| Lesson 13: [External tools via MCP](doc/13-mcp.md) | [doc/13-mcp.md](doc/13-mcp.md) | `src/agent_harness_from_scratch/mcp_tools.py` |
| Lesson 14: [Evaluation and behavior regression](doc/14-evaluation.md) | [doc/14-evaluation.md](doc/14-evaluation.md) | `src/agent_harness_from_scratch/evaluation.py` |

## Learning path

From lesson 7, run `python3 -m src.agent_harness_from_scratch` and open the [local workbench](http://127.0.0.1:8765/). Run a task on the left and select an arrow on the right to inspect messages and context changes. Press Ctrl+C to stop. In “Free task” mode, chat history, the sequence diagram and `memory.json` accumulate across turns; send `/clear` to clear the chat, context and timeline without rolling back changes to `memory.json` and other files.

The Settings dialog adjusts the Context message limit, streaming mode, structured-fact compaction (limit/reserve), and pause-after-N-rounds. The left panel provides pause/resume, skill catalog and approved local MCP service selectors, and an evaluation-set runner. The [Lessons 9–14 outline](doc/09-14-outline.md) keeps the design conventions and acceptance criteria (in Chinese).

Lesson 1 starts from the hardcoded loop and adds model decisions, messages, a real LLM and native Tool Calling; `add_one` adds 1, `add_two` adds 2, and the model chooses between them. The offline demo needs no API key, and `--live` switches to a real model. Lesson 2 separates full history from the sent context. Lesson 3 introduces free-form user requests through preference recall. Lesson 4 acts on workspace files. Lessons 5–6 use arithmetic to make planning and delegation easy to verify. Try the combined memory and file-reading task with `python3 -m src.agent_harness_from_scratch --notes --html replay-notes.html`. The final labs combine these features in [one loop](src/agent_harness_from_scratch/loop.py).

- [7 · Assemble the harness](doc/07-harness.md)
- [8 · Replay a run](doc/08-replay.md)
- [9 · Streaming](doc/09-streaming.md)
- [10 · Context budget](doc/10-context-budget.md)
- [11 · Checkpoint and resume](doc/11-checkpoint.md)
- [12 · Skills](doc/12-skills.md)
- [13 · MCP tools](doc/13-mcp.md)
- [14 · Evaluation](doc/14-evaluation.md)

Run the offline example and open the generated HTML locally. The expected answer is 14. The trace contains plaintext messages and tool data.

```bash
python3 -m src.agent_harness_from_scratch --html replay.html
python3 -m unittest discover
```

Offline commands for lessons 9–14:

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
python3 -m src.lessons.lesson_02_context.loop
python3 -m src.lessons.lesson_03_memory.loop
python3 -m src.lessons.lesson_04_permission.loop
python3 -m src.lessons.lesson_05_planning.loop
python3 -m src.lessons.lesson_06_subagent.loop
```

The offline demo for lesson 1 needs no API key; `--live` and lessons 2–6 require an OpenAI-compatible service to be configured first:

```bash
export LLM_BASE_URL="https://api.deepseek.com"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-flash"
```

From lesson 7, the web workbench and `--live` can also read `config.json` from the project root. Copy the template and fill in your DeepSeek API key:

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

See [doc/01-loop.md](doc/01-loop.md), [doc/02-context.md](doc/02-context.md), [doc/03-memory.md](doc/03-memory.md), [doc/04-permission.md](doc/04-permission.md), [doc/05-planning.md](doc/05-planning.md), [doc/06-subagent.md](doc/06-subagent.md), [doc/07-harness.md](doc/07-harness.md), [doc/08-replay.md](doc/08-replay.md), and the lesson 9–14 docs for details.

Run the integration tests:

```bash
python3 -m unittest discover
python3 -m unittest src.agent_harness_from_scratch.test_streaming
python3 -m unittest src.agent_harness_from_scratch.test_context_budget
python3 -m unittest src.agent_harness_from_scratch.test_checkpoint
python3 -m unittest src.agent_harness_from_scratch.test_skills
python3 -m unittest src.agent_harness_from_scratch.test_mcp
python3 -m unittest src.agent_harness_from_scratch.test_evaluation
```

## Conventions

- Demo code for lessons 1–6 is frozen in `src/lessons/lesson_XX_topic/` and is not modified by later lessons.
- The complete harness, experiment modules and web workbench for lessons 7–14 live in `src/agent_harness_from_scratch/`.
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
