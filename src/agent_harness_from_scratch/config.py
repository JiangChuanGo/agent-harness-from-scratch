"""读取本地模型配置。config.json 不纳入版本控制。"""
import json
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.json"
ENV_NAMES = {
    "base_url": "LLM_BASE_URL",
    "api_key": "LLM_API_KEY",
    "model": "LLM_MODEL",
}


def load_config(path=None):
    """读取 config.json 中的 llm 配置；文件不存在时返回空字典。"""
    path = Path(path) if path is not None else DEFAULT_CONFIG_PATH
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"无法读取配置文件 {path}：{exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"配置文件 {path} 顶层必须是对象")
    llm = data.get("llm", {})
    if not isinstance(llm, dict):
        raise ValueError(f"配置文件 {path} 中的 llm 必须是对象")
    config = {}
    for key in ENV_NAMES:
        value = llm.get(key)
        if value is None:
            continue
        if not isinstance(value, str):
            raise ValueError(f"配置项 llm.{key} 必须是字符串")
        config[key] = value.strip()
    return config


def apply_config(path=None):
    """将配置写入环境变量；显式设置的环境变量优先。"""
    config = load_config(path)
    for key, env in ENV_NAMES.items():
        value = config.get(key, "")
        if value and not os.environ.get(env, "").strip():
            os.environ[env] = value
    return config
