"""第 17 课练习参考答案：外部工具过滤、命名隔离与 schema 校验。"""

TYPES = ("string", "integer", "number", "boolean", "array", "object")


def expose(items, approved):
    """只暴露获准的远端工具，为本地名称加 math__ 前缀并校验输入 schema。"""
    if not isinstance(items, list):
        raise ValueError("外部工具列表无效")
    approved = set(approved)
    routes, schemas = {}, []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("外部工具声明无效")
        remote = item.get("name")
        if not isinstance(remote, str) or not remote:
            raise ValueError("外部工具名称无效")
        if remote not in approved:
            continue
        local = "math__" + remote
        if local in routes:
            raise ValueError("外部工具重名")
        schema = item.get("inputSchema")
        if not isinstance(schema, dict) or schema.get("type") != "object":
            raise ValueError("外部工具参数模式无效")
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        if (not isinstance(properties, dict) or not isinstance(required, list)
                or any(key not in properties for key in required)
                or any(not isinstance(value, dict) or value.get("type") not in TYPES
                       for value in properties.values())):
            raise ValueError("外部工具参数模式无效")
        description = item.get("description", "")
        if not isinstance(description, str):
            raise ValueError("外部工具说明无效")
        routes[local] = remote
        schemas.append({"type": "function", "function": {
            "name": local, "description": description, "parameters": schema,
        }})
    return routes, schemas
