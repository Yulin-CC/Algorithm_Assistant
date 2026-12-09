"""
# @Author: Yullin
# @Date: 2026-12-09
# @Description: WeVisOne-VL 文字定位/OCR、点定位/计数、指代定位；mask 走框+Triton SAM
# @Command: python util/locate.py --help
# @Command: python util/locate.py ocr --dataset /path --limit 1
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image, ImageDraw

_PKG_ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
_REPO = os.path.normpath(os.path.join(_PKG_ROOT, "..", "..", "..", ".."))
_MODEL_UTIL = os.path.join(_REPO, "server", "util")
if _MODEL_UTIL not in sys.path:
    sys.path.insert(0, _MODEL_UTIL)

from common import (
    ensure_dir,
    list_image_files,
    load_json,
    resolve_images_dir,
    write_json,
)
from wevisone_vl_client import WeVisOneVLClient, parse_grounding, task_prompt

SLUG = "smartimage-wevisone"
OCR_TASKS = ("ocr", "ocr_grounding")
POINT_TASKS = ("point", "count_box", "count_point")
REF_TASKS = ("referring",)
LEAF_TASKS = OCR_TASKS + POINT_TASKS + REF_TASKS
NEED_QUERY = {
    "ocr_grounding": "--text",
    "point": "--target",
    "count_box": "--target",
    "count_point": "--target",
    "referring": "--target",
}


def leaf_root(dataset_root: str, task: str) -> str:
    return os.path.join(dataset_root, "draft", SLUG, task)


def jsons_dir(dataset_root: str, task: str) -> str:
    return os.path.join(leaf_root(dataset_root, task), "result", "jsons")


def vis_dir(dataset_root: str, task: str) -> str:
    return os.path.join(leaf_root(dataset_root, task), "vis")


def skips_path(dataset_root: str, task: str) -> str:
    return os.path.join(leaf_root(dataset_root, task), "cache", "skips.jsonl")


def image_size(path: str) -> tuple:
    with Image.open(path) as im:
        return int(im.size[0]), int(im.size[1])


def _make_client(base_url="", model="", timeout=600):
    client = WeVisOneVLClient(base_url=base_url, model=model, timeout=timeout)
    if not client.health_check():
        raise RuntimeError(f"WeVisOne-VL 不可用: {client.base_url} model={client.model}")
    return client


def client_task(leaf_task: str, shape: str) -> str:
    if leaf_task == "ocr_grounding":
        return "ocr_grounding"
    return leaf_task


def query_of(args) -> str:
    return str(getattr(args, "text", "") or getattr(args, "target", "") or "").strip()


def append_skip(dataset_root: str, task: str, rec: dict):
    if not dataset_root:
        print(f"SKIP {json.dumps(rec, ensure_ascii=False)}")
        return
    path = skips_path(dataset_root, task)
    ensure_dir(os.path.dirname(path))
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"SKIP {rec.get('reason')} stem={rec.get('stem')} task={task}")


def refine_masks_sam(sam, image_abs: str, boxes) -> list:
    from sam_client import mask_to_polygon

    if not boxes:
        return []
    encoded = sam.encode_file(image_abs)
    masks = []
    for rec in boxes:
        box = rec.get("box") or []
        if len(box) < 4:
            continue
        pts = mask_to_polygon(sam.decode_box(encoded, box))
        if not pts:
            continue
        masks.append({
            "label": rec.get("label") or "",
            "box": [float(v) for v in box[:4]],
            "points": pts,
        })
    return masks


def locate_one(client, image_abs: str, leaf_task: str, query: str, shape="box",
               dataset_root="", sam=None) -> dict:
    t0 = time.perf_counter()
    w, h = image_size(image_abs)
    kind = client_task(leaf_task, shape)
    prompt = task_prompt(kind, query)
    raw = client.locate(image_abs, kind, query, max_tokens=8192)
    parsed = parse_grounding(raw, w, h)
    stem = Path(image_abs).stem
    skip = []
    boxes = list(parsed.get("boxes") or [])
    points = list(parsed.get("points") or [])
    masks = list(parsed.get("masks") or [])
    want_mask = leaf_task == "referring" and (shape or "box").strip().lower() == "mask"
    t_sam = 0.0
    sam_flag = "off"
    if parsed.get("obj_only"):
        rec = {
            "stem": stem,
            "image": image_abs,
            "task": leaf_task,
            "reason": "obj_only",
            "note": "chat 只有 <OBJ> 无坐标，跳过",
        }
        append_skip(dataset_root, leaf_task, rec)
        skip.append(rec)
        boxes, points, masks = [], [], []
    elif want_mask:
        if sam is None:
            raise RuntimeError("指代 --shape mask 需要 Triton SAM：WeVisOne 出框后再 decode_box")
        t1 = time.perf_counter()
        masks = refine_masks_sam(sam, image_abs, boxes)
        t_sam = time.perf_counter() - t1
        sam_flag = "on"
        if boxes and not masks:
            rec = {
                "stem": stem,
                "image": image_abs,
                "task": leaf_task,
                "reason": "sam_empty",
                "note": "WeVisOne 有框，Triton SAM 未出多边形",
            }
            append_skip(dataset_root, leaf_task, rec)
            skip.append(rec)
    return {
        "image": image_abs,
        "stem": stem,
        "width": w,
        "height": h,
        "task": leaf_task,
        "client_task": kind,
        "shape": (shape or "box").strip().lower() if leaf_task == "referring" else "",
        "query": query,
        "prompt": prompt,
        "model": client.model,
        "raw": raw,
        "boxes": boxes,
        "points": points,
        "masks": masks,
        "count": parsed.get("count"),
        "obj_only": bool(parsed.get("obj_only")),
        "skip": skip,
        "sam": sam_flag,
        "timing": {
            "total": round(time.perf_counter() - t0, 3),
            "wevisone": round(time.perf_counter() - t0 - t_sam, 3),
            "sam": round(t_sam, 3),
        },
        "error": None,
    }


def result_ok(path: str) -> bool:
    data = load_json(path, default=None)
    if not isinstance(data, dict):
        return False
    if data.get("error"):
        return False
    return bool(data.get("image"))


def draw_vis(image_abs: str, rec: dict, out_path: str):
    im = Image.open(image_abs).convert("RGB")
    draw = ImageDraw.Draw(im, "RGBA")
    for row in rec.get("boxes") or []:
        box = row.get("box") or []
        if len(box) < 4:
            continue
        x1, y1, x2, y2 = [float(v) for v in box[:4]]
        draw.rectangle([x1, y1, x2, y2], outline=(0, 180, 80, 255), width=2)
    for row in rec.get("points") or []:
        xy = row.get("point") or []
        if len(xy) < 2:
            continue
        x, y = float(xy[0]), float(xy[1])
        r = 6
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(220, 40, 40, 180), outline=(220, 40, 40, 255))
    for row in rec.get("masks") or []:
        pts = row.get("points") or []
        if len(pts) < 3:
            continue
        flat = [(float(p[0]), float(p[1])) for p in pts]
        draw.polygon(flat, outline=(40, 80, 220, 255), fill=(40, 80, 220, 60))
    ensure_dir(os.path.dirname(out_path))
    im.convert("RGB").save(out_path, quality=92)


def collect_files(args) -> list:
    image = str(getattr(args, "image", "") or "").strip()
    dataset = str(getattr(args, "dataset", "") or "").strip()
    if image:
        if not os.path.isfile(image):
            raise SystemExit(f"图像不存在: {image}")
        return [os.path.abspath(image)]
    if not dataset:
        raise SystemExit("请给 --image 或 --dataset，禁止猜盘")
    img_dir = resolve_images_dir(os.path.realpath(dataset), getattr(args, "images", "images") or "images")
    files = list_image_files(img_dir)
    if getattr(args, "limit", None):
        files = files[: int(args.limit)]
    if not files:
        raise SystemExit(f"未找到图像: {img_dir}")
    return files


def write_result(dataset_root: str, rec: dict, want_vis: bool):
    task = rec["task"]
    out_json = os.path.join(jsons_dir(dataset_root, task), f"{rec['stem']}.json")
    write_json(out_json, rec)
    rec["json"] = out_json
    if want_vis:
        out_vis = os.path.join(vis_dir(dataset_root, task), f"{rec['stem']}.jpg")
        draw_vis(rec["image"], rec, out_vis)
        rec["vis"] = out_vis
    return rec


def run_task(args):
    from tqdm import tqdm

    leaf_task = args.cmd
    query = query_of(args)
    flag = NEED_QUERY.get(leaf_task)
    if flag and not query:
        raise SystemExit(f"{leaf_task} 需要 {flag}")
    shape = str(getattr(args, "shape", "box") or "box").strip().lower()
    if leaf_task == "referring" and shape not in {"box", "mask"}:
        raise SystemExit("指代 --shape 只能是 box 或 mask")
    dataset = str(getattr(args, "dataset", "") or "").strip()
    files = collect_files(args)
    if dataset:
        dataset = os.path.realpath(dataset)
    client = _make_client(args.base_url, args.model, args.timeout)
    sam = None
    sam_url = "off"
    if leaf_task == "referring" and shape == "mask":
        from sam_client import make_client, get_default_sam

        sam = make_client()
        sam_url = get_default_sam().get("url") or "-"
    jobs = []
    n_skip_exist = 0
    for path in files:
        if dataset and not args.force:
            jp = os.path.join(jsons_dir(dataset, leaf_task), f"{Path(path).stem}.json")
            if result_ok(jp):
                n_skip_exist += 1
                continue
        jobs.append(path)
    print(
        f"{leaf_task} 待跑: {len(jobs)}（跳过已有 {n_skip_exist}，本批 {len(files)}，"
        f"service=WeVisOne-VL, model={client.model}, sam={sam_url}, "
        f"draft=smartimage-wevisone/{leaf_task}）"
    )

    def _one(path):
        rec = locate_one(
            client, path, leaf_task, query, shape=shape, dataset_root=dataset, sam=sam,
        )
        if dataset:
            write_result(dataset, rec, want_vis=bool(getattr(args, "vis", False)))
        return rec

    rows = []
    n_fail = 0
    if jobs:
        with ThreadPoolExecutor(max_workers=max(1, int(args.workers))) as pool:
            futs = [pool.submit(_one, p) for p in jobs]
            for fut in tqdm(as_completed(futs), total=len(futs), desc=leaf_task):
                try:
                    rows.append(fut.result())
                except Exception as e:
                    n_fail += 1
                    print(f"⚠ {e}")
    if dataset:
        print(f"完成 → {jsons_dir(dataset, leaf_task)}  （未写 labels/）")
    else:
        for rec in rows:
            print(json.dumps({
                "image": rec["image"],
                "task": rec["task"],
                "prompt": rec["prompt"],
                "n_boxes": len(rec["boxes"]),
                "n_points": len(rec["points"]),
                "n_masks": len(rec["masks"]),
                "count": rec.get("count"),
                "skip": rec.get("skip") or [],
                "sam": rec.get("sam") or "off",
            }, ensure_ascii=False, indent=2))
    n_obj = sum(len(r.get("skip") or []) for r in rows)
    print("计数:", json.dumps({
        "ran": len(jobs), "skipped_existing": n_skip_exist, "failed": n_fail,
        "obj_or_nopoly_skip": n_obj,
        "boxes": sum(len(r.get("boxes") or []) for r in rows),
        "points": sum(len(r.get("points") or []) for r in rows),
        "masks": sum(len(r.get("masks") or []) for r in rows),
    }, ensure_ascii=False))


def _add_shared(p, need_query=False, query_dest="target"):
    g = p.add_mutually_exclusive_group()
    g.add_argument("--image", default="", help="单张图；不写 labels/")
    g.add_argument("--dataset", default="", help="数据集根（含 images/）；产物 draft/smartimage-wevisone/<task>/")
    p.add_argument("--images", default="images", help="图像子目录名，默认 images")
    if need_query:
        p.add_argument(
            f"--{query_dest}", dest=query_dest, required=True,
            help="ocr_grounding 用文字；点/计数/指代用目标描述",
        )
    p.add_argument("--base_url", default="", help="空则读 vllm_server.json 的 WeVisOne-VL，不是 default Qwen")
    p.add_argument("--model", default="", help="空则读 WeVisOne-VL 的 model")
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--limit", type=int, default=None, help="数据集最多处理张数；全量须用户确认，本叶不猜盘")
    p.add_argument("--force", action="store_true")
    p.add_argument("--vis", action="store_true", help="有 --dataset 时另写 vis 叠图")


def parse_args():
    p = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="WeVisOne-VL 智慧图像三能力。写 draft/smartimage-wevisone/<task>/，不写 labels/。",
        epilog=(
            "三能力（官方 task；视觉提示 visual_prompt 不做；不定档）：\n"
            "\n"
            "  文字定位/OCR\n"
            "    ocr              全图框字\n"
            "    ocr_grounding    按给定文字找（--text）\n"
            "\n"
            "  点定位/计数\n"
            "    point            点定位（--target）\n"
            "    count_box        用框计数（--target）\n"
            "    count_point      用点计数（--target）\n"
            "\n"
            "  指代定位/分割\n"
            "    referring        --shape box 出框；mask 为 WeVisOne 框再 Triton SAM\n"
        ),
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    o = sub.add_parser("ocr", help="[文字定位/OCR] 全图框字")
    _add_shared(o)
    g = sub.add_parser("ocr_grounding", help="[文字定位/OCR] 按给定文字找")
    _add_shared(g, need_query=True, query_dest="text")

    pt = sub.add_parser("point", help="[点定位/计数] 点定位")
    _add_shared(pt, need_query=True)
    cb = sub.add_parser("count_box", help="[点定位/计数] 用框计数")
    _add_shared(cb, need_query=True)
    cp = sub.add_parser("count_point", help="[点定位/计数] 用点计数")
    _add_shared(cp, need_query=True)

    rf = sub.add_parser("referring", help="[指代定位/分割] 出框；mask 再交 Triton SAM")
    _add_shared(rf, need_query=True)
    rf.add_argument(
        "--shape", default="box", choices=("box", "mask"),
        help="box=矩形；mask=WeVisOne 框 + Triton SAM 多边形",
    )
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.cmd not in LEAF_TASKS:
        raise SystemExit(f"未知任务 {args.cmd}")
    run_task(args)
