"""
# @Author: Yullin
# @Date: 2026-12-09
# @Description: WeVisOne-VL 检测写矩形；分割先出框再 Triton SAM 写多边形
# @Command: python util/detect_segment.py sample --dataset /path --task detect --classes a --en-label a=LampPost --hint a=... --n 12
# @Command: python util/detect_segment.py run --dataset /path --task detect --classes a,b
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

_PKG_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
_REPO = os.path.normpath(os.path.join(_PKG_ROOT, "..", "..", "..", ".."))
_MODEL_UTIL = os.path.join(_REPO, "server", "util")
if _MODEL_UTIL not in sys.path:
    sys.path.insert(0, _MODEL_UTIL)

from common import (
    ensure_dir,
    list_image_files,
    load_json,
    load_json_first,
    resolve_images_dir,
    task_cache,
    task_draft,
    task_result,
    write_json,
)
from wevisone_vl_client import WeVisOneVLClient, parse_grounding, task_prompt

TASK_SLUG = "detseg-wevisone"
TASKS = ("detect", "segment")
JSON_DIRNAME = {"detect": "jsons-det-pre", "segment": "jsons-seg-pre"}
BOX_NMS_IOU = 0.8
CLASS_PALETTE = [
    (0, 200, 80), (0, 180, 255), (40, 40, 220),
    (180, 80, 220), (220, 140, 20), (80, 200, 200),
]


def pkg_cache(dataset_root: str) -> str:
    return task_cache(dataset_root, TASK_SLUG)


def pkg_draft(dataset_root: str) -> str:
    return task_draft(dataset_root, TASK_SLUG)


def pkg_result(dataset_root: str) -> str:
    return task_result(dataset_root, TASK_SLUG)


def config_path(dataset_root: str) -> str:
    return os.path.join(pkg_cache(dataset_root), "config.json")


def classes_json_path(dataset_root: str) -> str:
    return os.path.join(pkg_cache(dataset_root), "classes.json")


def skips_path(dataset_root: str) -> str:
    return os.path.join(pkg_cache(dataset_root), "skips.jsonl")


def sample_root(dataset_root: str) -> str:
    return os.path.join(pkg_cache(dataset_root), "sample")


def sample_jsons_dir(dataset_root: str) -> str:
    return os.path.join(sample_root(dataset_root), "jsons")


def class_folder_name(name: str) -> str:
    text = str(name or "").strip()
    for ch in '<>:"/\\|?*':
        text = text.replace(ch, "_")
    text = text.strip(" .")
    if not text or text in {".", ".."}:
        raise SystemExit(f"非法类别目录名: {name}")
    return text


def sample_vis_class_dir(dataset_root: str, class_name: str, vis_name: str = "vis") -> str:
    vis = str(vis_name or "vis").strip() or "vis"
    return os.path.join(sample_root(dataset_root), vis, class_folder_name(class_name))


def _has_cjk(text: str) -> bool:
    return bool(re.search(r"[\u3400-\u9fff]", str(text or "")))


def _norm_en_label(raw: str) -> str:
    text = str(raw or "").strip()
    if not text or _has_cjk(text):
        return ""
    if not re.match(r"^[A-Za-z][A-Za-z0-9_-]*$", text):
        return ""
    return text


def default_en_label(name: str) -> str:
    return _norm_en_label(name)


def parse_classes(raw) -> list:
    if isinstance(raw, (list, tuple)):
        parts = [str(x) for x in raw]
    else:
        parts = re.split(r"[,|，、;；]+", str(raw or ""))
    out, seen = [], set()
    for p in parts:
        name = str(p).strip()
        if not name:
            continue
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(name)
    return out


def _norm_prior(name: str, raw) -> dict:
    rec = dict(raw) if isinstance(raw, dict) else {}
    aliases = rec.get("aliases")
    if isinstance(aliases, str):
        aliases = [p for p in aliases.split() if p]
    elif not isinstance(aliases, list):
        aliases = [name]
    rec["aliases"] = [str(a).strip() for a in aliases if str(a).strip()]
    if name and name not in rec["aliases"]:
        rec["aliases"] = [name] + rec["aliases"]
    rec["hint"] = str(rec.get("hint") or "").strip()
    rec["en"] = _norm_en_label(rec.get("en") or "") or default_en_label(name)
    return rec


def seed_class_prior(name: str) -> dict:
    return _norm_prior(name, {"aliases": [name], "hint": ""})


def _dump_prior(name: str, rec: dict) -> dict:
    return {
        "aliases": list(rec.get("aliases") or [name]),
        "hint": str(rec.get("hint") or "").strip(),
        "en": str(rec.get("en") or "").strip(),
    }


def _class_map_from_blob(blob) -> dict:
    if not isinstance(blob, dict):
        return {}
    nested = blob.get("classes")
    if isinstance(nested, dict):
        return {str(k): v for k, v in nested.items() if isinstance(v, dict)}
    skip = {"box_modes", "hint_templates", "ocr_knowledge", "phone_names", "classes"}
    return {str(k): v for k, v in blob.items() if k not in skip and isinstance(v, dict)}


def _lookup_prior(store: dict, name: str):
    if not name:
        return None
    if name in store:
        return store[name]
    low = name.lower()
    hits = [v for k, v in store.items() if k.lower() == low]
    if len(hits) == 1:
        return hits[0]
    hits = [
        v for v in store.values()
        if isinstance(v, dict) and str(v.get("en") or "").strip().lower() == low
    ]
    return hits[0] if len(hits) == 1 else None


def _pkg_json(dataset_root, filename: str):
    return load_json_first([
        os.path.join(pkg_cache(dataset_root), filename),
        os.path.join(pkg_draft(dataset_root), filename),
    ], default={}) or {}


def merge_class_priors(dataset_root, classes) -> dict:
    merged = {}
    if dataset_root:
        blob = _pkg_json(dataset_root, "classes.json")
        extra = _class_map_from_blob(blob)
        for k, v in extra.items():
            if isinstance(v, dict):
                merged[str(k)] = _norm_prior(str(k), v)
    names = [c for c in (classes or []) if c] or list(merged.keys())
    out = {}
    for name in names:
        rec = _lookup_prior(merged, name)
        out[name] = rec if rec is not None else seed_class_prior(name)
    return out


class ClassPriors:
    def __init__(self, by_name=None):
        self.by_name = dict(by_name or {})

    def rec(self, name: str) -> dict:
        found = _lookup_prior(self.by_name, name)
        return found if found is not None else _norm_prior(name or "", {})

    def hint(self, name: str) -> str:
        return str(self.rec(name).get("hint") or "").strip()

    def en_label(self, name: str) -> str:
        rec = self.rec(name)
        return _norm_en_label(rec.get("en") or "") or default_en_label(name)

    def alias_blob(self, name: str) -> str:
        rec = self.rec(name)
        aliases = rec.get("aliases") or []
        parts = [str(a) for a in aliases] + [str(rec.get("en") or "")]
        return " ".join(p for p in parts if p)


_PRIORS = None


def current_priors() -> ClassPriors:
    global _PRIORS
    if _PRIORS is None:
        _PRIORS = ClassPriors({})
    return _PRIORS


def set_priors(by_name: dict) -> ClassPriors:
    global _PRIORS
    _PRIORS = ClassPriors(by_name)
    return _PRIORS


def parse_hint_args(items) -> dict:
    out = {}
    for raw in items or []:
        text = str(raw or "").strip()
        if not text:
            continue
        if "=" in text:
            name, hint = text.split("=", 1)
        elif ":" in text:
            name, hint = text.split(":", 1)
        else:
            raise SystemExit(f"--hint 格式应为 类名=提示，收到: {text}")
        name = name.strip()
        hint = hint.strip()
        if name:
            out[name] = hint
    return out


def apply_hint_overrides(priors_map, hints) -> dict:
    if not hints:
        return priors_map
    for name, hint in hints.items():
        rec = dict(priors_map.get(name) or seed_class_prior(name))
        rec["hint"] = str(hint or "").strip()
        priors_map[name] = rec
    return priors_map


def apply_en_overrides(priors_map, mapping) -> dict:
    if not mapping:
        return priors_map
    for name, en in mapping.items():
        rec = dict(priors_map.get(name) or seed_class_prior(name))
        rec["en"] = _norm_en_label(en)
        priors_map[name] = rec
    return priors_map


def write_classes_json(dataset_root, priors_map):
    ensure_dir(pkg_cache(dataset_root))
    path = classes_json_path(dataset_root)
    old = load_json(path, default={}) or {}
    kept = _class_map_from_blob(old)
    classes = {}
    for name, rec in kept.items():
        if name not in (priors_map or {}):
            classes[name] = _dump_prior(name, _norm_prior(name, rec))
    for name, rec in (priors_map or {}).items():
        classes[name] = _dump_prior(name, rec)
    write_json(path, {"classes": classes})
    return path


def require_en_labels(classes):
    missing, bad, seen = [], [], {}
    for name in classes or []:
        en = current_priors().en_label(name)
        if not en:
            missing.append(name)
            continue
        if _has_cjk(en):
            bad.append(f"{name}→{en}")
            continue
        key = en.lower()
        if key in seen:
            raise SystemExit(f"英文标签重复：{seen[key]} 与 {name} 都是 {en}")
        seen[key] = name
    if missing or bad:
        parts = []
        if missing:
            parts.append("缺英文标签：" + "、".join(missing))
        if bad:
            parts.append("含中文：" + "、".join(bad))
        raise SystemExit(
            "jsons 的 label 必须是英文标识符（字母开头，可含数字/_/-）。"
            + "；".join(parts)
            + "。请加 --en-label 中文名=EnglishName"
        )


def json_label(name: str) -> str:
    return current_priors().en_label(name)


def prepare_class_knowledge(
    dataset_root, classes, write=True, hint_overrides=None, en_overrides=None,
) -> ClassPriors:
    priors_map = merge_class_priors(dataset_root, classes)
    apply_hint_overrides(priors_map, hint_overrides)
    apply_en_overrides(priors_map, en_overrides)
    bound = set_priors(priors_map)
    require_en_labels(classes or list(priors_map.keys()))
    if write and dataset_root:
        write_classes_json(dataset_root, priors_map)
    return bound


def _alias_keys(name: str) -> set:
    blob = current_priors().alias_blob(name)
    keys = {str(name or "").strip().lower()}
    keys.update(p for p in blob.lower().split() if p)
    return keys


def canonical_label(raw, classes) -> str:
    text = str(raw or "").strip()
    if not text:
        return ""
    for name in classes:
        if text == name:
            return name
    low = text.lower()
    hits = [name for name in classes if name.lower() == low]
    if len(hits) == 1:
        return hits[0]
    hits = [name for name in classes if current_priors().en_label(name).lower() == low]
    if len(hits) == 1:
        return hits[0]
    hits = [name for name in classes if low in _alias_keys(name)]
    if len(hits) == 1:
        return hits[0]
    hits = [name for name in classes if name.lower() in low or low in name.lower()]
    if len(hits) == 1:
        return hits[0]
    return ""


def rec_of_class(rec, class_name: str, classes) -> bool:
    return canonical_label((rec or {}).get("label"), classes) == class_name


def read_rgb(path: str):
    import cv2
    import numpy as np
    data = np.fromfile(path, dtype=np.uint8)
    bgr = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if bgr is None:
        raise RuntimeError(f"读图失败: {path}")
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def box_center(xyxy) -> list:
    return [(float(xyxy[0]) + float(xyxy[2])) / 2.0, (float(xyxy[1]) + float(xyxy[3])) / 2.0]


def _box_area(xyxy) -> float:
    return max(0.0, float(xyxy[2]) - float(xyxy[0])) * max(0.0, float(xyxy[3]) - float(xyxy[1]))


def _iou_xyxy(a, b) -> float:
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    if inter <= 0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    return inter / (area_a + area_b - inter + 1e-6)


def _nms_boxes(rows, iou_thr=0.5) -> list:
    ranked = sorted(rows or [], key=lambda r: _box_area(r.get("box") or [0, 0, 0, 0]))
    kept = []
    for rec in ranked:
        drop = False
        replace = []
        for i, other in enumerate(kept):
            if other["label"] != rec["label"]:
                continue
            if _iou_xyxy(other["box"], rec["box"]) < iou_thr:
                continue
            if _box_area(rec.get("box") or [0, 0, 0, 0]) + 1 < _box_area(other.get("box") or [0, 0, 0, 0]):
                replace.append(i)
            else:
                drop = True
                break
        if drop:
            continue
        for i in reversed(replace):
            kept.pop(i)
        kept.append(rec)
    return kept


def _poly_xyxy(pts) -> list:
    xs = [float(p[0]) for p in pts]
    ys = [float(p[1]) for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]


def instances_from_boxes(boxed) -> list:
    out = []
    for rec in boxed or []:
        xyxy = rec["box"]
        x1, y1, x2, y2 = [float(v) for v in xyxy[:4]]
        pts = [[x1, y1], [x2, y2]]
        out.append({
            "label": rec["label"],
            "point": rec.get("point") or box_center(xyxy),
            "box": [x1, y1, x2, y2],
            "bbox": [[x1, y1], [x2, y1], [x2, y2], [x1, y2]],
            "shape_type": "rectangle",
            "points": pts,
        })
    return out


def instances_from_polys(rows) -> list:
    out = []
    for rec in rows or []:
        pts = rec.get("points") or []
        if len(pts) < 3:
            continue
        xyxy = rec.get("box") or _poly_xyxy(pts)
        x1, y1, x2, y2 = [float(v) for v in xyxy[:4]]
        out.append({
            "label": rec["label"],
            "point": rec.get("point") or box_center(xyxy),
            "box": [x1, y1, x2, y2],
            "bbox": [[x1, y1], [x2, y1], [x2, y2], [x1, y2]],
            "shape_type": "polygon",
            "points": [[float(p[0]), float(p[1])] for p in pts],
        })
    return out


def locate_text(classes) -> str:
    names = [str(c).strip() for c in (classes or []) if str(c).strip()]
    return ", ".join(names)


def extra_hints(classes) -> str:
    parts = []
    for name in classes or []:
        hint = current_priors().hint(name)
        if hint:
            parts.append(f"{name}: {hint}")
    return "\n".join(parts)


def _make_client(base_url="", model="", timeout=600):
    client = WeVisOneVLClient(base_url=base_url, model=model, timeout=timeout)
    if not client.health_check():
        raise RuntimeError(f"WeVisOne-VL 不可用: {client.base_url} model={client.model}")
    return client


def append_skip(dataset_root: str, rec: dict):
    if not dataset_root:
        print(f"SKIP {json.dumps(rec, ensure_ascii=False)}")
        return
    path = skips_path(dataset_root)
    ensure_dir(os.path.dirname(path))
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"SKIP {rec.get('reason')} stem={rec.get('stem')} inst={rec.get('label') or '-'}")


def wevisone_locate(client: WeVisOneVLClient, image_abs: str, classes, task: str) -> tuple:
    rgb = read_rgb(image_abs)
    h, w = rgb.shape[:2]
    extra = extra_hints(classes)
    raw = client.locate(
        image_abs, "detection", locate_text(classes), extra_text=extra, max_tokens=8192,
    )
    parsed = parse_grounding(raw, w, h)
    return rgb, w, h, parsed, task_prompt("detection", locate_text(classes))


def sam_from_boxes(sam, rgb, boxed, stem="", image_abs="", dataset_root="") -> tuple:
    from sam_client import mask_to_polygon

    if not boxed:
        return [], []
    encoded = sam.encode(rgb)
    rows, skip = [], []
    for rec in boxed:
        mask = sam.decode_box(encoded, rec["box"])
        pts = mask_to_polygon(mask)
        if not pts:
            item = {
                "stem": stem,
                "image": image_abs,
                "task": "segment",
                "reason": "sam_empty",
                "label": rec.get("label") or "",
                "note": "WeVisOne 有框，Triton SAM 未出多边形",
            }
            append_skip(dataset_root, item)
            skip.append(item)
            continue
        rows.append({
            "label": rec["label"],
            "box": rec["box"],
            "points": pts,
            "point": rec.get("point") or box_center(rec["box"]),
        })
    return instances_from_polys(rows), skip


def _rows_boxes(parsed, classes) -> list:
    rows = []
    for rec in parsed.get("boxes") or []:
        label = canonical_label(rec.get("label"), classes)
        box = rec.get("box") or []
        if not label or len(box) < 4:
            continue
        rows.append({
            "label": label,
            "box": list(box),
            "point": box_center(box),
        })
    return _nms_boxes(rows, iou_thr=BOX_NMS_IOU)


def _rows_polys(parsed, classes) -> list:
    rows = []
    for rec in parsed.get("masks") or []:
        label = canonical_label(rec.get("label"), classes)
        pts = rec.get("points") or []
        if not label or len(pts) < 3:
            continue
        xyxy = _poly_xyxy(pts)
        rows.append({
            "label": label,
            "box": xyxy,
            "points": pts,
            "point": box_center(xyxy),
        })
    return rows


def annotate_file(client, image_abs: str, classes, task: str, dataset_root="", sam=None):
    t0 = time.perf_counter()
    rgb, w, h, parsed, _prompt = wevisone_locate(client, image_abs, classes, task)
    stem = Path(image_abs).stem
    skip = []
    t_sam = 0.0
    if parsed.get("obj_only"):
        rec = {
            "stem": stem,
            "image": image_abs,
            "task": task,
            "reason": "obj_only",
            "label": "",
            "note": "chat 只有 <OBJ> 无坐标，跳过该图",
        }
        append_skip(dataset_root, rec)
        skip.append(rec)
        boxed, instances = [], []
    else:
        boxed = _rows_boxes(parsed, classes)
        if task == "detect":
            instances = instances_from_boxes(boxed)
        else:
            if sam is None:
                raise RuntimeError("segment 需要 Triton SAM：WeVisOne 出框后再 decode_box")
            t1 = time.perf_counter()
            instances, skip_sam = sam_from_boxes(
                sam, rgb, boxed, stem=stem, image_abs=image_abs, dataset_root=dataset_root,
            )
            t_sam = time.perf_counter() - t1
            skip.extend(skip_sam)
    return {
        "image_abs": image_abs,
        "width": w,
        "height": h,
        "boxed": boxed,
        "instances": instances,
        "n_boxes": len(boxed),
        "n_kept": len(instances),
        "skip": skip,
        "timing": {
            "total": round(time.perf_counter() - t0, 3),
            "wevisone": round(time.perf_counter() - t0 - t_sam, 3),
            "sam": round(t_sam, 3),
        },
        "error": None,
    }


def _make_sam(task: str):
    if (task or "").strip().lower() != "segment":
        return None
    from sam_client import make_client

    return make_client()


def _sam_url(sam) -> str:
    if sam is None:
        return "skip"
    from sam_client import get_default_sam

    return get_default_sam().get("url") or "-"


def write_labelme(json_path: str, image_abs: str, w: int, h: int, instances: list):
    json_dir = os.path.dirname(os.path.abspath(json_path))
    rel = os.path.relpath(os.path.abspath(image_abs), json_dir).replace("\\", "/")
    shapes = []
    for inst in instances:
        en = json_label(inst["label"])
        if not en or _has_cjk(en):
            raise RuntimeError(f"jsons 不能写中文 label：{inst.get('label')!r}")
        shapes.append({
            "label": en,
            "points": [[float(x), float(y)] for x, y in inst["points"]],
            "group_id": None,
            "shape_type": inst["shape_type"],
            "flags": {},
        })
    write_json(json_path, {
        "version": "0.1.4",
        "flags": {},
        "shapes": shapes,
        "imagePath": rel,
        "imageData": None,
        "imageHeight": int(h),
        "imageWidth": int(w),
    })


def json_exists_ok(path: str) -> bool:
    data = load_json(path, default=None)
    if not data:
        return False
    shapes = data.get("shapes")
    return isinstance(shapes, list)


def _class_color(label: str) -> tuple:
    name = str(label or "").strip().lower() or "obj"
    acc = 0
    for ch in name:
        acc = (acc * 33 + ord(ch)) & 0xFFFFFFFF
    return CLASS_PALETTE[acc % len(CLASS_PALETTE)]


def _inst_xyxy(inst):
    box = inst.get("box") or []
    if len(box) >= 4:
        return [float(v) for v in box[:4]]
    pts = inst.get("points") or []
    if len(pts) >= 2:
        xs = [float(p[0]) for p in pts]
        ys = [float(p[1]) for p in pts]
        return [min(xs), min(ys), max(xs), max(ys)]
    return None


def _line_width(h, w) -> int:
    return max(1, round((h + w) / 2 * 0.0006))


def overlay_caption(inst) -> str:
    label = str((inst or {}).get("label") or "")
    en = json_label(label)
    return en or label or "obj"


def draw_overlay(rgb, instances) -> object:
    import cv2
    import numpy as np
    vis = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    h, w = vis.shape[:2]
    lw = _line_width(h, w)
    for inst in instances or []:
        color = _class_color(inst.get("label") or "")
        xyxy = _inst_xyxy(inst)
        if inst.get("shape_type") == "polygon" and len(inst.get("points") or []) >= 3:
            pts = np.array(inst["points"], dtype=np.int32).reshape(-1, 1, 2)
            overlay = vis.copy()
            cv2.fillPoly(overlay, [pts], color)
            vis = cv2.addWeighted(overlay, 0.28, vis, 0.72, 0)
            cv2.polylines(vis, [pts], True, color, lw, cv2.LINE_AA)
        elif xyxy is not None:
            x0, y0, x1, y1 = [int(v) for v in xyxy]
            cv2.rectangle(vis, (x0, y0), (x1, y1), color, lw, cv2.LINE_AA)
        if xyxy is not None:
            x0, y0 = int(xyxy[0]), int(xyxy[1])
            text = overlay_caption(inst)
            cv2.putText(
                vis, text, (x0, max(12, y0 - 4)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA,
            )
    return vis


def save_overlay(path: str, bgr):
    import cv2
    ensure_dir(os.path.dirname(path) or ".")
    ok, buf = cv2.imencode(Path(path).suffix or ".jpg", bgr)
    if not ok:
        raise RuntimeError(f"无法写叠图: {path}")
    buf.tofile(path)


def load_or_write_config(dataset_root, task, classes, extra=None):
    old = _pkg_json(dataset_root, "config.json")
    data = dict(old) if isinstance(old, dict) else {}
    data.update({"task": task, "classes": classes, "dataset_root": dataset_root})
    if extra:
        data.update(extra)
    write_json(config_path(dataset_root), data)
    return data


def load_run_config(dataset_root, task, classes):
    cfg = _pkg_json(dataset_root, "config.json")
    classes = parse_classes(classes) or parse_classes(cfg.get("classes") or [])
    task = (task or cfg.get("task") or "").strip().lower()
    if task not in TASKS:
        raise SystemExit("请指定 --task detect 或 segment")
    if len(classes) < 1:
        raise SystemExit("请提供类别，例如 --classes car,person")
    return task, classes


def resolve_json_dir(dataset_root: str, jsons_arg: str, task: str) -> str:
    raw = (jsons_arg or "").strip()
    default_name = JSON_DIRNAME.get((task or "").strip().lower(), "jsons-seg-pre")
    if os.path.isabs(raw):
        return os.path.realpath(raw)
    if not raw or raw.lower() in {"jsons-det-pre", "jsons-seg-pre"}:
        return os.path.realpath(os.path.join(dataset_root, default_name))
    return os.path.realpath(os.path.join(dataset_root, raw))


def cmd_sample(args):
    from tqdm import tqdm
    dataset_root = os.path.realpath(args.dataset)
    classes = parse_classes(args.classes)
    task = (args.task or "").strip().lower()
    if task not in TASKS:
        raise SystemExit("请指定 --task detect 或 segment")
    if len(classes) < 1:
        raise SystemExit("请提供至少一个类别")
    img_dir = resolve_images_dir(dataset_root, args.images)
    files = list_image_files(img_dir)
    if not files:
        raise SystemExit(f"未找到图像: {img_dir}")
    n = min(max(1, int(args.n or 12)), len(files))
    rng = random.Random(int(args.seed))
    picked = rng.sample(files, n)
    vis_by_class = {
        name: ensure_dir(sample_vis_class_dir(dataset_root, name, getattr(args, "vis_dir", None) or "vis"))
        for name in classes
    }
    jsons_out = ensure_dir(sample_jsons_dir(dataset_root))
    prepare_class_knowledge(
        dataset_root, classes, write=True,
        hint_overrides=parse_hint_args(getattr(args, "hint", None)),
        en_overrides=parse_hint_args(getattr(args, "en_label", None)),
    )
    load_or_write_config(dataset_root, task, classes, {
        "sample_n": n, "seed": int(args.seed), "images_dirname": args.images, "img_dir": img_dir,
    })
    client = _make_client(args.base_url, args.model, args.timeout)
    sam = _make_sam(task)
    print(
        f"sample 待标注: {n} / 共 {len(files)}（task={task}, classes={classes}, "
        f"service=WeVisOne-VL, model={client.model}, sam={_sam_url(sam)}）"
    )

    def _one(path):
        stem = Path(path).stem
        try:
            rec = annotate_file(client, path, classes, task, dataset_root=dataset_root, sam=sam)
        except Exception as e:
            print(f"⚠ {stem}: {e}")
            rec = {
                "boxed": [], "instances": [], "n_boxes": 0, "n_kept": 0,
                "skip": [], "error": str(e), "width": 0, "height": 0,
            }
        rgb = read_rgb(path)
        h, w = rgb.shape[:2]
        overlay_paths = {}
        instances = rec.get("instances") or []
        for name in classes:
            insts = [i for i in instances if rec_of_class(i, name, classes)]
            overlay = draw_overlay(rgb, insts)
            out_vis = os.path.join(vis_by_class[name], f"{stem}.jpg")
            save_overlay(out_vis, overlay)
            overlay_paths[name] = out_vis
        out_json = os.path.join(jsons_out, f"{stem}.json")
        write_labelme(out_json, path, w, h, instances)
        return {
            "stem": stem,
            "json": out_json,
            "n_boxes": rec.get("n_boxes", 0),
            "n_kept": rec.get("n_kept", 0),
            "overlays": overlay_paths,
            "error": rec.get("error"),
            "skip": rec.get("skip") or [],
        }

    rows = []
    with ThreadPoolExecutor(max_workers=max(1, int(args.workers))) as pool:
        futs = [pool.submit(_one, p) for p in picked]
        for fut in tqdm(as_completed(futs), total=len(futs), desc="sample"):
            rows.append(fut.result())
    vis = os.path.join(sample_root(dataset_root), str(getattr(args, "vis_dir", None) or "vis").strip() or "vis")
    print(f"sample 完成 → 叠图 {vis}/<类名>/")
    for name in classes:
        print(f"  {name}: {vis_by_class[name]}")
    n_skip = sum(len(r.get("skip") or []) for r in rows)
    if n_skip:
        print(f"跳过 {n_skip} 条（obj_only/sam_empty）→ {skips_path(dataset_root)}")
    print("看 vis 后回复「直接全量」再 run。")


def cmd_run(args):
    from tqdm import tqdm
    dataset_root = os.path.realpath(args.dataset)
    task, classes = load_run_config(dataset_root, args.task, args.classes)
    img_dir = resolve_images_dir(dataset_root, args.images)
    files = list_image_files(img_dir)
    if args.limit:
        files = files[: int(args.limit)]
    if not files:
        raise SystemExit(f"未找到图像: {img_dir}")
    prepare_class_knowledge(
        dataset_root, classes, write=True,
        hint_overrides=parse_hint_args(getattr(args, "hint", None)),
        en_overrides=parse_hint_args(getattr(args, "en_label", None)),
    )
    json_dir = ensure_dir(resolve_json_dir(dataset_root, getattr(args, "jsons", "") or "", task))
    load_or_write_config(dataset_root, task, classes, {
        "images_dirname": args.images,
        "img_dir": img_dir,
        "jsons_dirname": os.path.basename(json_dir),
    })
    jobs = []
    n_skip = 0
    for path in files:
        jp = os.path.join(json_dir, f"{Path(path).stem}.json")
        if not args.force and json_exists_ok(jp):
            n_skip += 1
            continue
        jobs.append(path)
    client = _make_client(args.base_url, args.model, args.timeout)
    sam = _make_sam(task)
    print(
        f"run 待标注: {len(jobs)}（跳过已有 {n_skip}，本批 {len(files)}，"
        f"task={task}, jsons={os.path.relpath(json_dir, dataset_root)}, "
        f"service=WeVisOne-VL, model={client.model}, sam={_sam_url(sam)}）"
    )
    n_fail = 0
    n_empty = 0
    n_inst = 0
    n_obj_skip = 0

    def _one(path):
        rec = annotate_file(client, path, classes, task, dataset_root=dataset_root, sam=sam)
        if rec.get("error") and not rec.get("instances"):
            raise RuntimeError(rec["error"])
        stem = Path(path).stem
        write_labelme(
            os.path.join(json_dir, f"{stem}.json"),
            path, rec["width"], rec["height"], rec["instances"],
        )
        rec["stem"] = stem
        return rec

    if jobs:
        with ThreadPoolExecutor(max_workers=max(1, int(args.workers))) as pool:
            futs = [pool.submit(_one, p) for p in jobs]
            for fut in tqdm(as_completed(futs), total=len(futs), desc="detect_segment"):
                try:
                    rec = fut.result()
                except Exception as e:
                    n_fail += 1
                    print(f"⚠ {e}")
                    continue
                n_inst += rec["n_kept"]
                n_obj_skip += len(rec.get("skip") or [])
                if rec["n_kept"] == 0:
                    n_empty += 1
    print(f"全量完成 → {json_dir}  （未覆盖其它 json 目录，未写 labels/）")
    print("计数:", json.dumps({
        "ran": len(jobs), "skipped_existing": n_skip, "failed": n_fail,
        "empty": n_empty, "instances": n_inst, "obj_or_nopoly_skip": n_obj_skip,
    }, ensure_ascii=False))


def cmd_image(args):
    classes = parse_classes(args.classes)
    task = (args.task or "detect").strip().lower()
    if task not in TASKS:
        raise SystemExit("请指定 --task detect 或 segment")
    if len(classes) < 1:
        raise SystemExit("请提供至少一个类别")
    if not os.path.isfile(args.image):
        raise SystemExit(f"图像不存在: {args.image}")
    ds = (getattr(args, "dataset", None) or "").strip()
    prepare_class_knowledge(
        os.path.realpath(ds) if ds else "", classes, write=bool(ds),
        hint_overrides=parse_hint_args(getattr(args, "hint", None)),
        en_overrides=parse_hint_args(getattr(args, "en_label", None)),
    )
    client = _make_client(args.base_url, args.model, args.timeout)
    rec = annotate_file(
        client, os.path.abspath(args.image), classes, task, dataset_root=ds, sam=_make_sam(task),
    )
    print(json.dumps({
        "image": rec["image_abs"],
        "task": task,
        "model": client.model,
        "n_boxes": rec["n_boxes"],
        "n_kept": rec["n_kept"],
        "skip": rec.get("skip") or [],
        "instances": [
            {
                "label": i["label"],
                "box": i.get("box"),
                "shape_type": i["shape_type"],
                "n_pts": len(i["points"]),
            }
            for i in rec["instances"]
        ],
    }, ensure_ascii=False, indent=2))
    overlay_path = (args.overlay or "").strip()
    if overlay_path:
        rgb = read_rgb(rec["image_abs"])
        save_overlay(overlay_path, draw_overlay(rgb, rec["instances"]))
        print(f"overlay: {overlay_path}")


def _add_shared(p, require_dataset=True, require_classes=False):
    if require_dataset:
        p.add_argument("--dataset", required=True, help="数据集根目录（含 images/）")
    else:
        p.add_argument("--dataset", default="", help="可选；有则写入 draft 类别知识")
    p.add_argument("--images", default="images", help="图像子目录名，默认 images")
    p.add_argument(
        "--task", default="",
        help="detect（矩形 → jsons-det-pre）或 segment（WeVisOne 框 + Triton SAM → jsons-seg-pre）",
    )
    p.add_argument("--classes", default="", required=require_classes, help="类别，逗号分隔")
    p.add_argument("--base_url", default="", help="空则读 vllm_server.json 的 WeVisOne-VL，不是 default Qwen")
    p.add_argument("--model", default="", help="空则读 WeVisOne-VL 的 model")
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--force", action="store_true")
    p.add_argument("--jsons", default="", help="LabelMe 输出目录；空则 <dataset>/jsons-det-pre 或 jsons-seg-pre")
    p.add_argument("--hint", action="append", default=[], help="类别提示，可重复：类名=提示")
    p.add_argument("--en-label", action="append", default=[], help="写入 jsons 的英文标签：中文名=EnglishName")


def parse_args():
    p = argparse.ArgumentParser(
        description=(
            "WeVisOne-VL detect（矩形）/ segment（WeVisOne 框 + Triton SAM 多边形）"
            " → jsons-det-pre | jsons-seg-pre"
        )
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample", help="抽样本叠图，给人看 vis")
    _add_shared(s, require_classes=True)
    s.add_argument("--n", type=int, default=12)
    s.add_argument("--seed", type=int, default=0)
    s.add_argument("--vis-dir", default="vis", help="叠图根目录，位于 cache/sample/ 下")
    r = sub.add_parser("run", help="全量写入 jsons-det-pre（detect）或 jsons-seg-pre（segment）")
    _add_shared(r)
    r.add_argument("--limit", type=int, default=None)
    i = sub.add_parser("image", help="单张图 detect/segment，打印 JSON")
    i.add_argument("--image", required=True)
    i.add_argument("--overlay", default="")
    _add_shared(i, require_dataset=False, require_classes=True)
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.cmd == "sample":
        cmd_sample(args)
    elif args.cmd == "run":
        cmd_run(args)
    elif args.cmd == "image":
        cmd_image(args)
    else:
        raise SystemExit("未知子命令")
