"""
# @Author: Yullin
# @Date: 2026-12-03
# @Description: Ultralytics Platform VLM（vlm-4b / vlm-2b）托管出框；multipart POST /v1/predict
# @Command: python ultralytics_vlm_client.py --image /path.jpg --classes car
"""

from __future__ import annotations

import json
import os
import threading
import uuid
from urllib import error, request

from platform_io import (
    api_key_from_env,
    default_model,
    load_platform_config,
    predict_url,
)

_CALL_GATE = threading.Semaphore(4)
DEFAULT_MAX_BYTES = 4_500_000


def _max_bytes() -> int:
    cfg = load_platform_config()
    try:
        return int(cfg.get("max_upload_bytes") or DEFAULT_MAX_BYTES)
    except Exception:
        return DEFAULT_MAX_BYTES


def _multipart_post(url: str, key: str, fields: dict, file_path: str, timeout: float) -> dict:
    boundary = "----ul" + uuid.uuid4().hex
    body = bytearray()

    def add(name: str, value: str):
        body.extend(f"--{boundary}\r\n".encode())
        body.extend(
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        )

    for name, value in fields.items():
        if isinstance(value, (list, tuple)):
            for item in value:
                add(name, str(item))
        else:
            add(name, str(value))

    filename = os.path.basename(file_path)
    body.extend(f"--{boundary}\r\n".encode())
    body.extend(
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'.encode()
    )
    body.extend(b"Content-Type: application/octet-stream\r\n\r\n")
    with open(file_path, "rb") as f:
        body.extend(f.read())
    body.extend(f"\r\n--{boundary}--\r\n".encode())

    req = request.Request(
        url,
        data=bytes(body),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    with _CALL_GATE:
        try:
            with request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
        except error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            try:
                msg = json.loads(raw).get("error") or raw
            except Exception:
                msg = raw
            raise RuntimeError(f"Ultralytics VLM HTTP {e.code}: {msg}") from e
    try:
        return json.loads(raw)
    except Exception as e:
        raise RuntimeError(f"Ultralytics VLM 非 JSON 响应: {raw[:500]!r}") from e


def parse_predict_rows(body: dict) -> list:
    images = body.get("images") or []
    if not images:
        return []
    results = (images[0] or {}).get("results") or []
    out = []
    for r in results:
        if not isinstance(r, dict):
            continue
        name = str(r.get("name") or "").strip()
        box = r.get("box") or {}
        if not name or not isinstance(box, dict):
            continue
        try:
            xyxy = [
                float(box["x1"]),
                float(box["y1"]),
                float(box["x2"]),
                float(box["y2"]),
            ]
        except (KeyError, TypeError, ValueError):
            continue
        if xyxy[2] <= xyxy[0] or xyxy[3] <= xyxy[1]:
            continue
        conf = r.get("confidence")
        out.append({
            "label": name,
            "box": xyxy,
            "confidence": conf,
            "class_index": r.get("class"),
        })
    return out


class UltralyticsVLMClient:
    def __init__(self, model="", api_key="", timeout=120, normalize=False):
        self.cfg = load_platform_config()
        self.url = predict_url(self.cfg)
        self.model = (model or "").strip() or default_model(self.cfg)
        self.api_key = api_key_from_env(self.cfg, api_key)
        if not self.api_key:
            raise RuntimeError(
                "未设置 Ultralytics API key：环境变量 ULTRALYTICS_API_KEY / ULTRA_API_KEY，或构造参数 api_key"
            )
        self.timeout = float(timeout)
        self.normalize = bool(normalize)

    def health_check(self) -> bool:
        base = str(self.cfg.get("base_url") or "https://api.ultralytics.com/v1").strip().rstrip("/")
        url = f"{base}/account/summary"
        try:
            req = request.Request(
                url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                method="GET",
            )
            with request.urlopen(req, timeout=15) as resp:
                return 200 <= int(resp.status) < 300
        except Exception:
            return False

    def locate(self, image_path: str, classes) -> list:
        if not os.path.isfile(image_path):
            raise FileNotFoundError(image_path)
        size = os.path.getsize(image_path)
        if size > _max_bytes():
            raise RuntimeError(f"图 {size} 字节超过接口上限 {_max_bytes()}")
        names = [str(c).strip() for c in (classes or []) if str(c).strip()]
        if not 1 <= len(names) <= 200:
            raise ValueError("类别须 1–200 个")
        fields = {"model": self.model, "classes": names}
        if self.normalize:
            fields["normalize"] = "true"
        body = _multipart_post(self.url, self.api_key, fields, image_path, self.timeout)
        return parse_predict_rows(body)

    def locate_raw(self, image_path: str, classes) -> dict:
        """返回完整 JSON（调试）。"""
        if not os.path.isfile(image_path):
            raise FileNotFoundError(image_path)
        names = [str(c).strip() for c in (classes or []) if str(c).strip()]
        fields = {"model": self.model, "classes": names}
        if self.normalize:
            fields["normalize"] = "true"
        return _multipart_post(self.url, self.api_key, fields, image_path, self.timeout)


def main():
    import argparse

    p = argparse.ArgumentParser(description="Ultralytics VLM 单图出框")
    p.add_argument("--image", required=True)
    p.add_argument("--classes", required=True, help="逗号分隔")
    p.add_argument("--model", default="")
    p.add_argument("--api-key", default="")
    p.add_argument("--timeout", type=float, default=120)
    p.add_argument("--probe", action="store_true")
    args = p.parse_args()
    client = UltralyticsVLMClient(model=args.model, api_key=args.api_key, timeout=args.timeout)
    if args.probe:
        print("ok" if client.health_check() else "FAIL")
        return 0 if client.health_check() else 1
    classes = [c.strip() for c in args.classes.split(",") if c.strip()]
    rows = client.locate(args.image, classes)
    print(json.dumps({"model": client.model, "n": len(rows), "boxes": rows}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())