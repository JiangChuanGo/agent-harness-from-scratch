"""读取本地模型配置。config.json 不纳入版本控制。"""
from ..days.config import (  # noqa: F401
    DEFAULT_CONFIG_PATH,
    ENV_NAMES,
    PROJECT_ROOT,
    apply_config,
    llm_settings,
    load_config,
)
