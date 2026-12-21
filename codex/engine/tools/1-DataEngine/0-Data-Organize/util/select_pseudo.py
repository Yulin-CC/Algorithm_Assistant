"""
# @Author: Yullin
# @Date: 2026-12-15
# @Description: 只读筛选 LabelMe 伪框，向新目录写候选、异常和统计。
# @Command: python select_pseudo.py --dataset DATA --list DATA/train.txt --output RUN
"""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("dataset", "list", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    return parser.parse_args()


def inspect_image(root, image):
    bbox = image.parent.parent / "jsons-bbox" / image.with_suffix(".json").name
    if image.parent.name != "images" or not image.is_file():
        raise ValueError("缺图或路径不符合 images 约定")
    bbox.resolve().relative_to(root)
    raw = bbox.read_bytes()
    doc = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(doc, dict) or not isinstance(doc.get("shapes"), list):
        raise ValueError("缺少 shapes 数组")
    rows = []
    digest = hashlib.sha256(raw).hexdigest()
    for index, shape in enumerate(doc["shapes"]):
        if not isinstance(shape, dict):
            raise ValueError(f"异常对象 {index}")
        if shape.get("description") != "pseudo":
            continue
        flags = shape.get("flags")
        if isinstance(flags, dict) and flags.get("human_class_confirmed") is True:
            continue
        points = shape.get("points")
        label = shape.get("label")
        if not isinstance(label, str) or not label.strip() or shape.get("shape_type") != "rectangle":
            raise ValueError(f"类别或框类型异常 {index}")
        if not isinstance(points, list) or len(points) not in (2, 4) or not all(
            isinstance(p, list) and len(p) == 2 and all(type(v) in (float, int) and math.isfinite(v) for v in p)
            for p in points
        ):
            raise ValueError(f"坐标异常 {index}")
        x, y = zip(*points)
        if min(x) == max(x) or min(y) == max(y):
            raise ValueError(f"退化框 {index}")
        rows.append(dict(image=image.relative_to(root).as_posix(), index=index, label=label,
                         xyxy=[min(x), min(y), max(x), max(y)], sha256=digest))
    return rows, len(doc["shapes"]) - len(rows)


def scan(root, lines, candidates, issues):
    seen = set()
    classes = Counter()
    stats = dict(total=0, success=0, skipped=0, failed=0, protected=0)
    for line in lines:
        name = line.strip()
        if not name:
            continue
        stats["total"] += 1
        try:
            image = (root / name).resolve()
            image.relative_to(root)
            if image in seen:
                stats["skipped"] += 1
                print(json.dumps(dict(image=name, error="duplicate")), file=issues)
                continue
            seen.add(image)
            rows, protected = inspect_image(root, image)
        except (OSError, ValueError, OverflowError, RuntimeError) as exc:
            stats["failed"] += 1
            print(json.dumps(dict(image=name, error=str(exc)), ensure_ascii=False), file=issues)
            continue
        stats["success"] += 1
        stats["protected"] += protected
        for row in rows:
            classes[row["label"]] += 1
            print(json.dumps(row, ensure_ascii=False), file=candidates)
    return dict(**stats, candidates=sum(classes.values()), classes=classes)


def main(args):
    root = args.dataset.resolve(strict=True)
    out = args.output.resolve()
    if not root.is_dir() or out.is_relative_to(root):
        raise ValueError("需要有效数据根和根目录外的新输出目录")
    with args.list.open(encoding="utf-8-sig") as lines:
        out.mkdir(parents=True, exist_ok=False)
        with (out / "candidates.jsonl").open("x", encoding="utf8") as rows, (
            out / "issues.jsonl"
        ).open("x", encoding="utf8") as issues:
            stats = scan(root, lines, rows, issues)
    report = json.dumps(stats, ensure_ascii=False, indent=2)
    (out / "summary.json").write_text(report, encoding="utf8")
    print(report)
    return int(bool(stats["failed"] or stats["skipped"] or not stats["total"]))


if __name__ == "__main__":
    try:
        raise SystemExit(main(parse_args()))
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
