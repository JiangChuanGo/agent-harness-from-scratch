import unittest

from .solution import assemble


class AssembleTest(unittest.TestCase):
    def test_text_and_tool_chunks(self):
        deltas = []
        reply = assemble([
            {"kind": "text", "text": "先"},
            {"kind": "text", "text": "计算"},
            {"kind": "tool", "index": 0, "id": "c1", "name": "add", "arguments": '{"a":'},
            {"kind": "tool", "index": 0, "arguments": "2}"},
            {"kind": "end"},
        ], deltas.append)
        self.assertEqual(reply["content"], "先计算")
        self.assertEqual(reply["tool_calls"][0]["function"]["arguments"], '{"a":2}')
        self.assertEqual(len(deltas), 4)

    def test_invalid_chunks(self):
        with self.assertRaisesRegex(ValueError, "工具序号不连续"):
            assemble([{"kind": "tool", "index": 2}, {"kind": "end"}], None)
        with self.assertRaisesRegex(RuntimeError, "响应提前中断"):
            assemble([{"kind": "text", "text": "半"}], None)


if __name__ == "__main__":
    unittest.main()
