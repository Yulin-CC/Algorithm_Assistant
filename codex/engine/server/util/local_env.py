"""
本机私密变量：读 workarea/.env、仓库根 .env → os.environ。
清单见 engine/server/config/local_env.json；配置说明见 engine/server/README.md。
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

MODEL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKSPACE_ROOT = os.path.dirname(os.path.dirname(MODEL_ROOT))
LOCAL_ENV_PATH = os.path.join(MODEL_ROOT, "config", "local_env.json")
_ENV_LOADED = False


def workspace_root() -> str:
    return WORKSPACE_ROOT


def local_env_config_path() -> str:
    return LOCAL_ENV_PATH


def load_local_env_config() -> Dict[str, Any]:
    if not os.path.isfile(LOCAL_ENV_PATH):
        return {"env_files": ["workarea/.env", ".env"], "groups": []}
    try:
        with open(LOCAL_ENV_PATH, encoding="utf-8") as f:
            data = json.load(f) or {}
        return data if isinstance(data, dict) else {}
    except Exception:
        return {"env_files": ["workarea/.env", ".env"], "groups": []}


def env_file_paths(cfg: Optional[Dict[str, Any]] = None) -> List[str]:
    c = cfg or load_local_env_config()
    rels = c.get("env_files") or ["workarea/.env", ".env"]
    if not isinstance(rels, list):
        rels = ["workarea/.env", ".env"]
    out: List[str] = []
    for rel in rels:
        rel_s = str(rel or "").strip().replace("/", os.sep)
        if not rel_s:
            continue
        path = rel_s if os.path.isabs(rel_s) else os.path.join(WORKSPACE_ROOT, rel_s)
        out.append(path)
    return out


def _parse_env_line(line: str) -> tuple[str, str] | None:
    text = (line or "").strip()
    if not text or text.startswith("#"):
        return None
    if text.startswith("export "):
        text = text[7:].strip()
    if "=" not in text:
        return None
    key, _, val = text.partition("=")
    key = key.strip()
    if not key:
        return None
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        val = val[1:-1]
    return key, val


def load_env_files(cfg: Optional[Dict[str, Any]] = None, force: bool = False) -> List[str]:
    """补进 os.environ，不覆盖已有变量。返回读到的文件绝对路径。"""
    global _ENV_LOADED
    if _ENV_LOADED and not force:
        return []
    loaded: List[str] = []
    for path in env_file_paths(cfg):
        if not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    parsed = _parse_env_line(line)
                    if not parsed:
                        continue
                    key, val = parsed
                    if key not in os.environ:
                        os.environ[key] = val
            loaded.append(path)
        except Exception:
            continue
    _ENV_LOADED = True
    return loaded


def getenv_first(names: List[str], explicit: str = "") -> str:
    text = (explicit or "").strip()
    if text:
        return text
    load_env_files()
    for name in names or []:
        val = (os.environ.get(str(name)) or "").strip()
        if val:
            return val
    return ""


def getenv_group(group_id: str, explicit: str = "") -> str:
    text = (explicit or "").strip()
    if text:
        return text
    c = load_local_env_config()
    groups = c.get("groups") or []
    keys: List[str] = []
    for g in groups:
        if isinstance(g, dict) and str(g.get("id") or "") == group_id:
            keys = [str(k) for k in (g.get("keys") or []) if str(k).strip()]
            break
    return getenv_first(keys, "")


def bootstrap() -> List[str]:
    return load_env_files()


bootstrap()
