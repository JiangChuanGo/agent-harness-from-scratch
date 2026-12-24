# ezHarness

从最简单的循环开始，一步步用 Python 构建 Agent harness 的学习课程。

## 目录

- `doc/`：每课讲解
- `src/lessons/`：每课独立可运行的演示快照
- `src/exercises/`：每课练习起点、参考答案与测试
- `src/ezharness/`：课程后期整理出的完整 harness（待补充）

## 课程进度

| 课程 | 文档 | 演示代码 | 练习起点 | 参考答案 |
| --- | --- | --- | --- | --- |
| 第 1 课：Agent Loop | [doc/01-loop.md](doc/01-loop.md) | `src/lessons/lesson_01_loop/` | `src/exercises/lesson_01_loop/starter/` | `src/exercises/lesson_01_loop/solution/` |
| 第 2 课：Tool | [doc/02-tools.md](doc/02-tools.md) | `src/lessons/lesson_02_tools/` | `src/exercises/lesson_02_tools/starter/` | `src/exercises/lesson_02_tools/solution/` |
| 第 3 课：Messages | [doc/03-messages.md](doc/03-messages.md) | `src/lessons/lesson_03_messages/` | `src/exercises/lesson_03_messages/starter/` | `src/exercises/lesson_03_messages/solution/` |
| 第 4 课：LLM | [doc/04-llm.md](doc/04-llm.md) | `src/lessons/lesson_04_llm/` | `src/exercises/lesson_04_llm/starter/` | `src/exercises/lesson_04_llm/solution/` |

## 运行

需要 Python 3，无第三方依赖。在项目根目录执行：

```bash
python3 -m src.lessons.lesson_01_loop.loop
python3 -m src.lessons.lesson_02_tools.loop
python3 -m src.lessons.lesson_03_messages.loop
python3 -m src.lessons.lesson_04_llm.loop
```

运行第 4 课需要先配置 OpenAI 兼容服务：

```bash
export LLM_BASE_URL="https://api.deepseek.com/v1"
export LLM_API_KEY="sk-..."
export LLM_MODEL="deepseek-chat"
```

详细说明见 [doc/04-llm.md](doc/04-llm.md)。

运行参考答案：

```bash
python3 -m src.exercises.lesson_02_tools.solution.loop
python3 -m src.exercises.lesson_03_messages.solution.loop
python3 -m src.exercises.lesson_04_llm.solution.loop
```

运行测试：

```bash
python3 -m unittest src.exercises.lesson_01_loop.test_solution
python3 -m unittest src.exercises.lesson_02_tools.test_solution
python3 -m unittest src.exercises.lesson_03_messages.test_solution
python3 -m unittest src.exercises.lesson_04_llm.test_solution
```

## 约定

- 每课演示代码冻结在 `src/lessons/lesson_XX_topic/`，不随后续课程修改。
- 每课练习独立放在 `src/exercises/lesson_XX_topic/`，不污染演示代码。
- 详细讲解放在 `doc/`，根目录 README 只做课程导航。
