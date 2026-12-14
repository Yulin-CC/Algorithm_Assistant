"""
# @Author: Yullin
# @Date: 2026-09-11
# @Description: 探测 vLLM /models 与 SAM TCP 端口；不下模型
# @Command: python engine/server/util/probe.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from servers_io import (
    find_service,
    get_default_service,
    probe_hostport,
    probe_base_url,
    servers_config_path,
)

ULTRA_SERVICE = "UltralyticsVLM"

MODEL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAM_CONFIG_PATH = os.path.join(MODEL_ROOT, "config", "sam.json")


def sam_url() -> str:
    if not os.path.isfile(SAM_CONFIG_PATH):
        return ""
    try:
        with open(SAM_CONFIG_PATH, encoding="utf-8") as f:
            data = json.load(f) or {}
        return str((data or {}).get("url") or "").strip()
    except Exception:
        return ""


def probe_ultralytics_vlm() -> bool:
    try:
        from ultralytics_vlm_client import UltralyticsVLMClient

        client = UltralyticsVLMClient()
        return client.health_check()
    except Exception:
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="检查单个已配置的服务")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--service", help="服务 id、名称或模型名，省略时取默认项")
    group.add_argument("--sam", action="store_true", help="只检查 SAM 端口")
    parser.add_argument("--skip-sam", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.sam:
        if args.skip_sam:
            parser.error("不能同时选择和跳过 SAM")
        url = sam_url()
        if not url:
            print("未配置 SAM")
            return 2
        name, ok = "SAM TCP", probe_hostport(url)
    else:
        print(f"配置文件 {servers_config_path()}")
        target = find_service(args.service) if args.service else get_default_service()
        if not target:
            print("未找到唯一的服务配置")
            return 2
        name = target["name"]
        if name == ULTRA_SERVICE:
            ok = probe_ultralytics_vlm()
        else:
            ok = probe_base_url(target["base_url"])
    print(name, "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
