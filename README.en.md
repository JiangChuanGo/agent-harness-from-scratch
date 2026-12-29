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

A hands-on series that builds an agent harness in Python, starting from the simplest loop.

Start with the [introduction](doc/00-intro.md) (in Chinese) for the goals and overall approach.

## Layout

- `doc/`: day write-ups (in Chinese)
- `src/days/`: self-contained runnable demo snapshots for days 1–6
- `src/agent_harness_from_scratch/`: the complete harness assembled from day 7 onward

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
```

## Chapters

| Chapter | Doc | Demo code |
| --- | --- | --- |
| Introduction | [Building an Agent Harness from Scratch](doc/00-intro.md) | — |
| Day 1 | [From a hardcoded loop to native Tool Calling](doc/01-loop.md) | `src/days/day_01_loop/` |
| Day 2 | [Context Engineering](doc/02-context.md) | `src/days/day_02_context/` |
| Day 3 | [Long-term Memory for the Agent](doc/03-memory.md) | `src/days/day_03_memory/` |
| Day 4 | [Controlling Agent Permissions](doc/04-permission.md) | `src/days/day_04_permission/` |
| Day 5 | [Multi-step Tasks with Planning](doc/05-planning.md) | `src/days/day_05_planning/` |
| Day 6 | [Task Delegation and Collaboration with SubAgents](doc/06-subagent.md) | `src/days/day_06_subagent/` |
| Day 7 | [Running Main and Subtasks in One Loop](doc/07-harness.md) | `src/days/day_07_harness/` |
| Day 8 | [What Does the Model Actually See?](doc/08-replay.md) | `src/agent_harness_from_scratch/` |
| Day 9 | [Streaming and Live Events](doc/09-streaming.md) | `src/agent_harness_from_scratch/streaming.py` |
| Day 10 | [Token Budget and Context Compaction](doc/10-context-budget.md) | `src/agent_harness_from_scratch/context_budget.py` |
| Day 11 | [Session, Checkpoint and Resume](doc/11-checkpoint.md) | `src/agent_harness_from_scratch/checkpoint.py` |
| Day 12 | [Skills and Progressive Loading](doc/12-skills.md) | `src/agent_harness_from_scratch/skills.py` |
| Day 13 | [External Tools via MCP](doc/13-mcp.md) | `src/agent_harness_from_scratch/mcp_tools.py` |
| Day 14 | [Evaluation and Behavior Regression](doc/14-evaluation.md) | `src/agent_harness_from_scratch/evaluation.py` |

## Running

Requires Python 3.10+ with no third-party dependencies. Run the demos for days 1–6 from the project root:

```bash
python3 -m src.days.day_01_loop.loop
python3 -m src.days.day_02_context.loop
python3 -m src.days.day_03_memory.loop
python3 -m src.days.day_04_permission.loop
python3 -m src.days.day_05_planning.loop
python3 -m src.days.day_06_subagent.loop
```

The offline demo for day 1 needs no API key; `--live` and days 2–6 require an OpenAI-compatible service to be configured first. Copy the template in the project root and fill in your DeepSeek API key:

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

The demos for days 1–6 and the web workbench and `--live` from day 7 all read the same `config.json`. `config.json` is listed in `.gitignore` and will not be committed to Git. You can also override the config with the environment variables `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL`; restart the web service after changing the config. `config.example.json` contains placeholders only and no real key.

From day 7, run `python3 -m src.agent_harness_from_scratch` and open the [local workbench](http://127.0.0.1:8765/); you can also run `python3 -m src.agent_harness_from_scratch --notes --html replay-notes.html` to generate an offline replay.

Run the tests:

```bash
python3 -m unittest discover
```

## Conventions

- Demo code for days 1–6 is frozen in `src/days/day_XX_topic/` and is not modified by later content.
- The complete harness, experiment modules and web workbench for days 7–14 live in `src/agent_harness_from_scratch/`.
- Detailed explanations live in `doc/`; the root README only provides navigation.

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
