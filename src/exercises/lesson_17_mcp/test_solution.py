import unittest

from .solution import expose


def schema():
    return {"type": "object", "properties": {
        "a": {"type": "integer"}, "b": {"type": "integer"},
    }, "required": ["a", "b"]}


class McpExerciseTest(unittest.TestCase):
    def test_expose_filters_prefixes_and_isolates_names(self):
        items = [
            {"name": "add", "description": "求和", "inputSchema": schema()},
            {"name": "delete_file", "description": "删除",
             "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}},
                             "required": ["path"]}},
        ]
        routes, schemas = expose(items, {"add"})
        self.assertEqual(routes, {"math__add": "add"})
        self.assertEqual([s["function"]["name"] for s in schemas], ["math__add"])
        self.assertEqual(schemas[0]["function"]["parameters"], schema())
        self.assertNotIn("delete_file", routes)

    def test_expose_rejects_duplicates_and_bad_schema(self):
        good = {"name": "add", "description": "求和", "inputSchema": schema()}
        with self.assertRaisesRegex(ValueError, "重名"):
            expose([good, good], {"add"})
        with self.assertRaisesRegex(ValueError, "参数模式无效"):
            expose([{**good, "inputSchema": {"type": "array"}}], {"add"})
        with self.assertRaisesRegex(ValueError, "参数模式无效"):
            expose([{**good, "inputSchema": {
                "type": "object", "properties": {"a": {"type": "money"}},
            }}], {"add"})
        with self.assertRaisesRegex(ValueError, "名称无效"):
            expose([{**good, "name": ""}], {""})


if __name__ == "__main__":
    unittest.main()
