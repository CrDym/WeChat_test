"""Helpers for reading local opencode provider configuration."""

from __future__ import annotations

import json
from pathlib import Path


OPENCODE_PROVIDER_CACHE = Path.home() / ".config" / "opencode" / "cache" / "archi-providers.json"


def load_provider_config(model: str, *, validate_model: bool = True) -> tuple[str, str, str]:
    if "/" not in model:
        raise RuntimeError("模型格式必须是 provider/model，例如 archi-openai/gpt-5.5。")

    provider_id, model_id = model.split("/", 1)
    try:
        providers = json.loads(OPENCODE_PROVIDER_CACHE.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise RuntimeError(f"未找到 opencode provider 缓存：{OPENCODE_PROVIDER_CACHE}") from error
    except json.JSONDecodeError as error:
        raise RuntimeError(f"opencode provider 缓存不是有效 JSON：{OPENCODE_PROVIDER_CACHE}") from error

    provider = providers.get(provider_id)
    if not isinstance(provider, dict):
        raise RuntimeError(f"opencode provider 缓存中没有找到 provider：{provider_id}")

    options = provider.get("options")
    if not isinstance(options, dict):
        raise RuntimeError(f"provider {provider_id} 缺少 options 配置。")

    base_url = options.get("baseURL")
    api_key = options.get("apiKey")
    if not isinstance(base_url, str) or not base_url:
        raise RuntimeError(f"provider {provider_id} 缺少 baseURL。")
    if not isinstance(api_key, str) or not api_key:
        raise RuntimeError(f"provider {provider_id} 缺少 apiKey。")

    models = provider.get("models")
    if validate_model and isinstance(models, dict) and model_id not in models:
        raise RuntimeError(f"provider {provider_id} 中没有模型：{model_id}")

    return base_url.rstrip("/"), api_key, model_id
