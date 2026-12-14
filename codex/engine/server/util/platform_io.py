"""
Ultralytics Platform 配置：engine/server/config/ultralytics_platform.json
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from local_env import getenv_first, getenv_group

MODEL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLATFORM_PATH = os.path.join(MODEL_ROOT, "config", "ultralytics_platform.json")


def platform_config_path() -> str:
    return PLATFORM_PATH


def load_platform_config() -> Dict[str, Any]:
    path = PLATFORM_PATH
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def predict_url(cfg: Optional[Dict[str, Any]] = None) -> str:
    c = cfg or load_platform_config()
    base = str(c.get("base_url") or "https://api.ultralytics.com/v1").strip().rstrip("/")
    sub = str(c.get("predict_path") or "/predict").strip()
    if not sub.startswith("/"):
        sub = "/" + sub
    return base + sub


def default_model(cfg: Optional[Dict[str, Any]] = None) -> str:
    c = cfg or load_platform_config()
    return str(c.get("model") or "vlm-4b").strip() or "vlm-4b"


def api_key_from_env(cfg: Optional[Dict[str, Any]] = None, explicit: str = "") -> str:
    c = cfg or load_platform_config()
    names: List[str] = list(c.get("api_key_env") or [])
    if not names:
        return getenv_group("ultralytics", explicit)
    return getenv_first(names, explicit)