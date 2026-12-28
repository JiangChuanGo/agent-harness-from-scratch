import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from .checkpoint import load, next_step, save, validate_history, validate_state
from .demo import TASK, demo_model
from .loop import run


def sample_state(**overrides):
    state = {
        "version": 1,
        "session_id": "s1",
        "phase": "ready",
        "completed_steps": 1,
        "max_steps": 4,
        "budget": 7,
        "history": [
            {"role": "system", "content": "s"},
            {"role": "user", "content": "u"},
            {"role": "assistant", "tool_calls": [
                {"id": "c1", "type": "function",
                 "function": {"name": "add", "arguments": "{}"}}
            ]},
            {"role": "tool", "tool_call_id": "c1", "content": "2"},
        ],
        "plan_steps": [],
        "memory_entries": {},
    }
    state.update(overrides)
    return state


class CheckpointTest(unittest.TestCase):
    def test_next_step_and_rejections(self):
        state = sample_state()
        self.assertEqual(next_step(state, 4), 2)
        for bad in (
            sample_state(version=2),
            sample_state(phase="executing"),
            sample_state(phase="finished"),
            sample_state(completed_steps=-1),
            sample_state(completed_steps=True),
            sample_state(completed_steps=4),
        ):
            with self.assertRaises(ValueError):
                next_step(bad, 4)
        with self.assertRaisesRegex(ValueError, "轮次错误或预算耗尽"):
            next_step(sample_state(completed_steps=4), 4)

    def test_save_load_and_corruption(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            save(path, sample_state())
            self.assertEqual(load(path), sample_state())
            path.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "无法读取检查点"):
                load(path)
            with self.assertRaisesRegex(ValueError, "检查点不存在"):
                load(Path(tmp) / "missing.json")

    def test_validate_history_pairs_and_orphans(self):
        validate_history(sample_state()["history"])
        with self.assertRaisesRegex(ValueError, "工具结果不完整"):
            validate_history(sample_state()["history"][:-1])
        orphan = sample_state()["history"][:2] + [
            {"role": "tool", "tool_call_id": "x", "content": "1"}
        ]
        with self.assertRaisesRegex(ValueError, "没有对应调用"):
            validate_history(orphan)
        with self.assertRaisesRegex(ValueError, "system 和 user"):
            validate_history([{"role": "user", "content": "u"},
                              {"role": "user", "content": "u"}])

    def test_validate_state_config_and_memory(self):
        state = sample_state()
        self.assertEqual(validate_state(state, max_steps=4, budget=7), 2)
        with self.assertRaisesRegex(ValueError, "版本不支持"):
            validate_state(sample_state(version=9))
        with self.assertRaisesRegex(ValueError, "executing"):
            validate_state(sample_state(phase="executing"))
        with self.assertRaisesRegex(ValueError, "已完成"):
            validate_state(sample_state(phase="finished"))
        with self.assertRaisesRegex(ValueError, "max_steps"):
            validate_state(state, max_steps=5)
        with self.assertRaisesRegex(ValueError, "budget"):
            validate_state(state, budget=5)
        with self.assertRaisesRegex(ValueError, "记忆"):
            validate_state(sample_state(memory_entries={"a": "b"}),
                           memory_entries={"a": "c"})

    def test_empty_external_memory_conflicts_in_both_directions(self):
        with TemporaryDirectory() as folder:
            state = Path(folder) / "checkpoint.json"
            memory = Path(folder) / "memory.json"
            for saved, current in [({}, {"name": "Ada"}), ({"name": "Ada"}, {})]:
                save(state, sample_state(memory_entries=saved))
                memory.write_text(json.dumps(current))
                with self.assertRaisesRegex(ValueError, "记忆"):
                    run("resume", demo_model, resume=state, memory_path=memory, max_steps=4)
                self.assertEqual(json.loads(memory.read_text()), current)

    def test_pause_resume_matches_continuous_run(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            events1 = []
            answer1, history1 = run(
                TASK, demo_model, checkpoint=path, stop_after=2,
                emit=events1.append,
            )
            self.assertIsNone(answer1)
            state = load(path)
            self.assertEqual(state["phase"], "ready")
            self.assertEqual(state["completed_steps"], 2)
            self.assertEqual(events1[-1]["kind"], "paused")
            self.assertTrue(any(e["kind"] == "checkpoint" for e in events1))

            events2 = []
            answer2, history2 = run(
                TASK, demo_model, resume=path, emit=events2.append,
            )
            self.assertEqual(answer2, "14")
            self.assertEqual(load(path)["phase"], "finished")
            main_requests = [e for e in events2
                             if e["kind"] == "request" and e["agent"] == "main"]
            self.assertEqual(main_requests[0]["step"], 3)
            calls = [e for e in events1 + events2
                     if e["kind"] == "call" and e["agent"] == "main"
                     and e["data"]["function"]["name"] == "delegate"]
            self.assertEqual(len(calls), 1)
            _, continuous_history = run(TASK, demo_model)
            self.assertEqual(history2, continuous_history)
            with self.assertRaisesRegex(ValueError, "已完成"):
                run(TASK, demo_model, resume=path)

    def test_resume_rejects_corrupt_and_executing(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            path.write_text(json.dumps(sample_state(phase="executing")),
                            encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "executing"):
                run("x", demo_model, resume=path)
            path.write_text("{", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "无法读取检查点"):
                run("x", demo_model, resume=path)


if __name__ == "__main__":
    unittest.main()
