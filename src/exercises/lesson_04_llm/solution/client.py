"""第 4 课练习：调用 OpenAI 兼容的 Chat Completions API。"""

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def call_model(messages: list[dict[str, str]]) -> str:
    """调用真实模型，返回助手回复的纯文本。"""
    base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")

    if not api_key:
        raise RuntimeError("请先设置 LLM_API_KEY 环境变量")

    body = json.dumps(
        {
            "model": model,
            "messages": messages,
            "temperature": 0,
        },
        ensure_ascii=False,
    ).encode("utf-8")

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
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"模型响应格式不符合预期：{payload}") from exc

    if not isinstance(content, str):
        raise RuntimeError(f"模型响应内容不是文本：{payload}")

    return content.strip()
