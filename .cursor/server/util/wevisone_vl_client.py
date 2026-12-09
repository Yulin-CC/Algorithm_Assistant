"""
# @Author: Yullin
# @Date: 2026-12-09
# @Description: WeVisOne-VL OpenAI 兼容客户端；skip_special_tokens=false，坐标 0..1000
# @Command: python wevisone_vl_client.py
"""

from __future__ import annotations

import base64
import json
import mimetypes
import os
import re
import threading
from urllib import error, request

from servers_io import find_service, get_default_service

_CALL_GATE = threading.Semaphore(6)

SERVICE_KEY = "WeVisOne-VL"
GRID = 1000.0

REF_BOX_RE = re.compile(r"<ref>(.*?)</ref>\s*<box>(.*?)</box>", re.S | re.I)
REF_BOX_OPEN_RE = re.compile(r"<ref>([^<]{1,200})<box>(.*?)</box>", re.S | re.I)
BOX_ONLY_RE = re.compile(r"<box>(.*?)</box>", re.S | re.I)
TEASER_BOX_RE = re.compile(
    r"(?:<ref>)?([^<>\n]{1,80}?)(?:</ref>)?\s*((?:<\d{1,4}>){4})",
    re.S | re.I,
)
REF_POINT_RE = re.compile(r"<ref>(.*?)</ref>\s*<point>(.*?)</point>", re.S | re.I)
REF_POLY_RE = re.compile(
    r"<ref>(.*?)</ref>\s*<(?:polygon|mask)>(.*?)</(?:polygon|mask)>",
    re.S | re.I,
)
GPI_BOX_RE = re.compile(
    r"<\|object_ref_start\|>(.*?)<\|object_ref_end\|>\s*"
    r"<\|box_start\|>(.*?)<\|box_end\|>",
    re.S,
)
GPI_POINT_RE = re.compile(
    r"<\|object_ref_start\|>(.*?)<\|object_ref_end\|>\s*"
    r"<\|point_start\|>(.*?)<\|point_end\|>",
    re.S,
)
COORD_RE = re.compile(r"<(\d{1,4})>")
OBJ_RE = re.compile(r"<OBJ>", re.I)

TASKS = (
    "detection",
    "referring",
    "point",
    "count",
    "count_box",
    "count_point",
    "ocr",
    "ocr_grounding",
    "segmentation",
)
COUNT_RE = re.compile(r"Total number:\s*(\d+)", re.I)


def encode_data_url(path: str) -> str:
    mime = mimetypes.guess_type(path)[0] or "image/jpeg"
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def resolve_service(base_url: str = "", model: str = "", name: str = SERVICE_KEY) -> tuple[str, str]:
    url = (base_url or "").strip().rstrip("/")
    model_name = (model or "").strip()
    if url and model_name:
        return url, model_name
    svc = find_service(name) or {}
    if not svc and not name:
        svc = get_default_service() or {}
    url = url or str(svc.get("base_url") or "").strip().rstrip("/")
    model_name = model_name or str(svc.get("model") or "").strip()
    if not url or not model_name:
        raise RuntimeError(
            f"未指定 --base_url/--model，且 vllm_server.json 无 {name} 服务"
        )
    return url, model_name


def _phrase(query: str) -> str:
    text = (query or "").strip()
    return text if (not text or text[-1] in ".?!") else text + "."


def task_prompt(task: str, target: str = "") -> str:
    kind = (task or "").strip().lower()
    text = (target or "").strip()
    if kind not in TASKS:
        raise ValueError(f"未知 TASK {task!r}，可选 {TASKS}")
    if kind == "detection":
        body = _phrase(text) if text else "object."
        return "Locate all the instances that match the following categories: " + body
    if kind == "referring":
        body = _phrase(text) if text else "the described object."
        return "Locate all the instances that match the following categories: " + body
    if kind == "point":
        return "point to: " + (text if text else "the object")
    if kind in ("count", "count_box"):
        return f"How many {text or 'objects'} in the image? Please count them with boxes."
    if kind == "count_point":
        return f"How many {text or 'objects'} in the image?"
    if kind == "ocr":
        return "detect all the word in the box format"
    if kind == "ocr_grounding":
        return "Locate the following text in the image: " + text
    return (
        "Locate the instances that match the following description and "
        "provide the alpha mattes: " + _phrase(text or "the described object")
    )


def _px(v, size: int) -> int:
    n = max(0, min(1000, int(v)))
    if size <= 1:
        return 0
    return int(round(n / GRID * (size - 1)))


def grid_to_xyxy(nums, w: int, h: int):
    if len(nums) != 4:
        return None
    x1, y1, x2, y2 = [_px(v, w if i % 2 == 0 else h) for i, v in enumerate(nums)]
    xa, xb = (x1, x2) if x1 <= x2 else (x2, x1)
    ya, yb = (y1, y2) if y1 <= y2 else (y2, y1)
    if xb <= xa or yb <= ya:
        return None
    return [float(xa), float(ya), float(xb), float(yb)]


def grid_to_xy(nums, w: int, h: int):
    if len(nums) != 2:
        return None
    return [float(_px(nums[0], w)), float(_px(nums[1], h))]


def _inner_none(inner: str) -> bool:
    return (inner or "").strip().lower() in ("", "none")


def _coord_groups(inner: str) -> list:
    chunks = [x.strip() for x in (inner or "").split(",") if x.strip()]
    if not chunks:
        nums = [int(x) for x in COORD_RE.findall(inner or "")]
        return [nums] if nums else []
    out = []
    for g in chunks:
        nums = [int(x) for x in COORD_RE.findall(g)]
        if nums:
            out.append(nums)
    return out


def _collect(pattern, raw: str, kind: str, w: int, h: int) -> list:
    out = []
    for m in pattern.finditer(raw or ""):
        label = (m.group(1) or "").strip()
        inner = (m.group(2) or "").strip()
        if not label or _inner_none(inner):
            continue
        for nums in _coord_groups(inner):
            item = {"label": label, "bbox_2d": [int(v) for v in nums], "points": [], "mask": None}
            if kind == "box" and len(nums) >= 4:
                xyxy = grid_to_xyxy(nums[:4], w, h)
                if xyxy is None:
                    continue
                item["box"] = xyxy
                out.append(item)
            elif kind == "point" and len(nums) >= 2:
                xy = grid_to_xy(nums[:2], w, h)
                if xy is None:
                    continue
                item["point"] = xy
                item["points"] = [xy]
                out.append(item)
            elif kind == "poly" and len(nums) >= 6 and len(nums) % 2 == 0:
                pts = []
                for i in range(0, len(nums), 2):
                    xy = grid_to_xy(nums[i:i + 2], w, h)
                    if xy is None:
                        pts = []
                        break
                    pts.append(xy)
                if len(pts) < 3:
                    continue
                item["points"] = pts
                item["mask"] = {"type": "polygon", "points": pts}
                out.append(item)
    return out


def _push_box(out, seen, label, nums, w, h):
    if len(nums) < 4:
        return
    key = ((label or "").strip(), tuple(int(v) for v in nums[:4]))
    if not key[0] or key in seen:
        return
    xyxy = grid_to_xyxy(nums[:4], w, h)
    if xyxy is None:
        return
    seen.add(key)
    out.append({
        "label": key[0],
        "bbox_2d": [int(v) for v in nums[:4]],
        "points": [],
        "mask": None,
        "box": xyxy,
    })


def parse_boxes(raw: str, w: int, h: int) -> list:
    out = []
    seen = set()
    text = raw or ""
    for pattern in (REF_BOX_RE, REF_BOX_OPEN_RE, GPI_BOX_RE):
        for item in _collect(pattern, text, "box", w, h):
            nums = item.get("bbox_2d") or []
            _push_box(out, seen, item.get("label") or "", nums, w, h)
    if not out:
        last_label = "object"
        for m in re.finditer(r"<ref>([^<]{1,200})", text, re.I):
            last_label = (m.group(1) or last_label).strip() or last_label
        for m in BOX_ONLY_RE.finditer(text):
            inner = (m.group(1) or "").strip()
            if _inner_none(inner):
                continue
            for nums in _coord_groups(inner):
                _push_box(out, seen, last_label, nums, w, h)
    if not out:
        for m in TEASER_BOX_RE.finditer(text):
            label = (m.group(1) or "").strip().strip(":;,-")
            nums = [int(x) for x in COORD_RE.findall(m.group(2) or "")]
            if label.lower() in {"ref", "box", "object_ref_start"}:
                continue
            _push_box(out, seen, label, nums, w, h)
    return [x for x in out if "box" in x]


def parse_points(raw: str, w: int, h: int) -> list:
    out = _collect(REF_POINT_RE, raw, "point", w, h)
    seen = {(x["label"], tuple(x.get("bbox_2d") or [])) for x in out}
    for item in _collect(GPI_POINT_RE, raw, "point", w, h):
        key = (item["label"], tuple(item.get("bbox_2d") or []))
        if key not in seen:
            out.append(item)
            seen.add(key)
    for m in REF_BOX_RE.finditer(raw or ""):
        label = (m.group(1) or "").strip()
        inner = (m.group(2) or "").strip()
        if not label or _inner_none(inner):
            continue
        for nums in _coord_groups(inner):
            if len(nums) != 2:
                continue
            key = (label, tuple(int(v) for v in nums))
            if key in seen:
                continue
            xy = grid_to_xy(nums, w, h)
            if xy is None:
                continue
            out.append({
                "label": label,
                "bbox_2d": [int(v) for v in nums],
                "point": xy,
                "points": [xy],
                "mask": None,
            })
            seen.add(key)
    return out


def parse_masks(raw: str, w: int, h: int) -> list:
    return _collect(REF_POLY_RE, raw, "poly", w, h)


def parse_count(raw: str):
    m = COUNT_RE.search(raw or "")
    return int(m.group(1)) if m else None


def parse_grounding(raw: str, w: int, h: int) -> dict:
    text = raw or ""
    boxes = parse_boxes(text, w, h)
    points = parse_points(text, w, h)
    masks = parse_masks(text, w, h)
    obj_only = bool(OBJ_RE.search(text)) and not boxes and not points and not masks
    return {
        "boxes": boxes,
        "points": points,
        "masks": masks,
        "count": parse_count(text),
        "obj_only": obj_only,
    }


def self_test() -> None:
    w, h = 1001, 1001
    boxes = parse_boxes("<ref>car</ref><box><100><200><300><400></box>", w, h)
    assert len(boxes) == 1 and boxes[0]["label"] == "car"
    assert boxes[0]["box"] == [100.0, 200.0, 300.0, 400.0]
    none = parse_boxes("<ref>car</ref><box>None</box>", w, h)
    assert none == []
    pts = parse_points("<ref>lamp</ref><point><500><500></point>", w, h)
    assert len(pts) == 1 and pts[0]["point"] == [500.0, 500.0]
    two = parse_points("<ref>dot</ref><box><10><20></box>", w, h)
    assert len(two) == 1 and two[0]["points"] == [[10.0, 20.0]]
    gpi = parse_boxes(
        "<|object_ref_start|>car<|object_ref_end|><|box_start|><100><200><300><400><|box_end|>",
        w, h,
    )
    assert len(gpi) == 1
    empty = parse_grounding("there is <OBJ> but no pixels", 640, 480)
    assert empty["boxes"] == [] and empty["points"] == [] and empty["masks"] == []
    assert empty["obj_only"] is True
    poly = parse_masks("<ref>car</ref><polygon><0><0><100><0><100><100></polygon>", w, h)
    assert len(poly) == 1 and poly[0]["mask"]["type"] == "polygon"
    open_tag = parse_boxes("<ref>person out of the crosswalk<box><10><20><30><40></box>", w, h)
    assert len(open_tag) == 1 and "person" in open_tag[0]["label"]
    teaser = parse_boxes("dog <13><274><399><949>", w, h)
    assert len(teaser) == 1 and teaser[0]["label"] == "dog"
    print("self_test ok", {"boxes": 1, "points": 2, "none": 0, "obj_only": True, "open": 1, "teaser": 1})


class WeVisOneVLClient:
    def __init__(self, base_url="", model="", timeout=600, service_name=SERVICE_KEY):
        url, model_name = resolve_service(base_url, model, name=service_name)
        self.base_url = url
        self.model = model_name
        self.timeout = timeout

    def health_check(self) -> bool:
        url = f"{self.base_url}/models"
        try:
            req = request.Request(url, method="GET")
            with request.urlopen(req, timeout=10) as resp:
                return 200 <= int(resp.status) < 300
        except Exception:
            return False

    def chat(self, messages, max_tokens=8192, temperature=0) -> str:
        url = self.base_url.rstrip("/") + "/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": int(max_tokens),
            "temperature": temperature,
            "skip_special_tokens": False,
            "spaces_between_special_tokens": False,
            "enable_thinking": False,
            "chat_template_kwargs": {"enable_thinking": False, "thinking": False},
            "reasoning_effort": "none",
        }
        req = request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with _CALL_GATE:
                with request.urlopen(req, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
        except error.URLError as e:
            raise RuntimeError(f"WeVisOne 请求失败 ({url}): {e}") from e
        msg = (body.get("choices") or [{}])[0].get("message") or {}
        content = msg.get("content")
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError(f"空 content: {msg!r}")
        return content

    def chat_image(self, image_path: str, prompt: str, max_tokens=8192) -> str:
        if not os.path.isfile(image_path):
            raise FileNotFoundError(image_path)
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": encode_data_url(image_path)}},
                    {"type": "text", "text": prompt},
                ],
            }
        ]
        return self.chat(messages, max_tokens=max_tokens)

    def locate(self, image_path: str, task: str, target: str = "", extra_text: str = "",
               max_tokens=8192) -> str:
        prompt = task_prompt(task, target)
        extra = str(extra_text or "").strip()
        if extra:
            prompt = prompt + "\n" + extra
        return self.chat_image(image_path, prompt, max_tokens=max_tokens)


if __name__ == "__main__":
    self_test()
    svc = find_service(SERVICE_KEY) or {}
    dft = get_default_service() or {}
    print("WeVisOne-VL", {"port": svc.get("port"), "model": svc.get("model"), "default": svc.get("default")})
    print("default", {"name": dft.get("name"), "model": dft.get("model"), "default": dft.get("default")})
