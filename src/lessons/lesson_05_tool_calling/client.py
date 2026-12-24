"""第 5 步：调用 OpenAI 兼容的 Chat Completions API，支持原生 Tool Calling。"""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def call_model(messages: list[dict], tools: list[dict] | None = None) -> dict:
    """调用模型，返回 choices[0].message（可能包含 tool_calls）。"""
    base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")

    if not api_key:
        raise RuntimeError("请先设置 LLM_API_KEY 环境变量")

    request_body = {
        "model": model,
        "messages": messages,
        "temperature": 0,
    }
    if tools is not None:
        request_body["tools"] = tools

    body = json.dumps(request_body, ensure_ascii=False).encode("utf-8")

    request = Request(
        f"{base_url}/chat/completions",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"模型请求失败：HTTP {exc.code} {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"无法连接模型服务：{exc.reason}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError("模型服务返回的不是合法 JSON") from exc

    try:
        message = payload["choices"][0]["message"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"模型响应格式不符合预期：{payload}") from exc

    if not isinstance(message, dict):
        raise RuntimeError(f"模型响应中的 message 不是对象：{payload}")

    message.setdefault("role", "assistant")
    return message
