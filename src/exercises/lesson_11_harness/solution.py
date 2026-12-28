from ...lessons.lesson_11_harness.demo import action


def model(messages, tools):
    last = messages[-1]
    if last["role"] == "tool":
        return {"role": "assistant", "content": last["content"]}
    return {"role": "assistant", "tool_calls": [action("a", "add", a=2, b=3)]}
