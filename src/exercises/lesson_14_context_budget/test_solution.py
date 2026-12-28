import unittest

from .solution import fit


class FitTest(unittest.TestCase):
    def test_keeps_newest_complete_groups(self):
        measure = lambda payload: len(str(payload))
        head = [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}]
        groups = [
            [{"role": "assistant", "content": "a1"}, {"role": "tool", "content": "t1"}],
            [{"role": "assistant", "content": "a2"}, {"role": "tool", "content": "t2"}],
        ]
        full = head + groups[0] + groups[1]
        limit = measure({"messages": full, "tools": []})
        window, cost = fit(head, groups, [], measure, limit, 0)
        self.assertEqual(window, full)
        self.assertEqual(cost, limit)
        window, _ = fit(head, groups, [], measure, limit - 1, 0)
        self.assertEqual(window, head + groups[1])

    def test_errors(self):
        measure = lambda payload: len(str(payload))
        head = [{"role": "system", "content": "s"}]
        with self.assertRaisesRegex(ValueError, "预留量无效"):
            fit(head, [], [], measure, 10, 10)
        with self.assertRaisesRegex(ValueError, "固定输入超限"):
            fit(head, [], [], measure, 1, 0)
        with self.assertRaisesRegex(ValueError, "最新调用组超限"):
            fit(head, [[{"role": "assistant", "content": "x"}]], [], measure,
                measure({"messages": head, "tools": []}) + 1, 0)


if __name__ == "__main__":
    unittest.main()
