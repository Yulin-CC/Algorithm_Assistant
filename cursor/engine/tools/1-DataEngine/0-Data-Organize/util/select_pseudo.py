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


class MissingLabel(Exception):
    def __init__(self, annotation):
        super().__init__("缺标注")
        self.annotation = annotation


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("dataset", "list", "output"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--source", default="")
    return parser.parse_args()


def output_allowed(root, out):
    root = root.resolve()
    out = out.resolve()
    if not out.is_relative_to(root):
        return True
    parts = out.relative_to(root).parts
    return len(parts) == 3 and parts[0] == "draft" and parts[1] == "clean-class" and bool(parts[2]) and parts[2] not in (".", "..")


def box_id(source, image, index):
    return hashlib.sha256(f"{source}\n{image}\n{index}".encode()).hexdigest()[:16]


def annotation_file(image):
    return image.parent.parent / "jsons-bbox" / image.with_suffix(".json").name


def strip_image_data(raw):
    key = b'"imageData"'
    index = raw.find(key)
    if index < 0:
        return raw
    cursor = index + len(key)
    while cursor < len(raw) and raw[cursor] in b" \t\r\n:":
        cursor += 1
    if cursor >= len(raw) or raw[cursor:cursor + 1] != b'"':
        return raw
    cursor += 1
    end = cursor
    while end < len(raw):
        if raw[end:end + 1] == b"\\":
            end += 2
            continue
        if raw[end:end + 1] == b'"':
            break
        end += 1
    if end >= len(raw):
        return raw
    return raw[:index] + b'"imageData": null' + raw[end + 1:]


def load_document(raw):
    body = raw[3:] if raw.startswith(b"\xef\xbb\xbf") else raw
    if len(body) > 200000 and b'"imageData"' in body[:12000]:
        body = strip_image_data(body)
    return json.loads(body.decode("utf-8"))


def inspect_image(root, image, source=""):
    bbox = annotation_file(image)
    if image.parent.name != "images" or not image.is_file():
        raise ValueError("缺图或路径不符合 images 约定")
    bbox.resolve().relative_to(root)
    if not bbox.is_file():
        raise MissingLabel(bbox.relative_to(root).as_posix())
    raw = bbox.read_bytes()
    doc = load_document(raw)
    if not isinstance(doc, dict) or not isinstance(doc.get("shapes"), list):
        raise ValueError("缺少 shapes 数组")
    rows = []
    digest = hashlib.sha256(raw).hexdigest()
    rel_image = image.relative_to(root).as_posix()
    rel_bbox = bbox.relative_to(root).as_posix()
    for index, shape in enumerate(doc["shapes"]):
        if not isinstance(shape, dict):
            raise ValueError(f"异常对象 {index}")
        if shape.get("description") != "pseudo" or shape.get("shape_type") != "rectangle":
            continue
        points = shape.get("points")
        label = shape.get("label")
        if not isinstance(label, str) or not label.strip():
            raise ValueError(f"类别或框类型异常 {index}")
        if not isinstance(points, list) or len(points) not in (2, 4) or not all(
            isinstance(p, list) and len(p) == 2 and all(type(v) in (float, int) and math.isfinite(v) for v in p)
            for p in points
        ):
            raise ValueError(f"坐标异常 {index}")
        x, y = zip(*points)
        if min(x) == max(x) or min(y) == max(y):
            raise ValueError(f"退化框 {index}")
        xyxy = [min(x), min(y), max(x), max(y)]
        rows.append(dict(
            id=box_id(source, rel_image, index), source=source, image=rel_image, annotation=rel_bbox,
            index=index, shape_index=index, label=label, description="pseudo", bbox=list(xyxy),
            xyxy=xyxy, sha256=digest))
    return rows, len(doc["shapes"]) - len(rows)


def scan(root, lines, candidates, issues, source=""):
    seen = set()
    classes = Counter()
    stats = dict(total=0, success=0, skipped=0, failed=0, protected=0, missing_json=0)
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
            rows, protected = inspect_image(root, image, source)
        except MissingLabel as exc:
            stats["missing_json"] += 1
            print(json.dumps(dict(image=name, error="缺标注", annotation=exc.annotation), ensure_ascii=False), file=issues)
            continue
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
    source = str(getattr(args, "source", "") or "")
    if any(sep in source for sep in ("/", "\\")) or source in (".", ".."):
        raise ValueError("source 必须是单层名称")
    if not root.is_dir() or not output_allowed(root, out):
        raise ValueError("需要有效数据根；集内只允许 draft/clean-class/<run_id>，集外目录仍可用")
    with args.list.open(encoding="utf-8-sig") as lines:
        out.mkdir(parents=True, exist_ok=False)
        with (out / "candidates.jsonl").open("x", encoding="utf8") as rows, (
            out / "issues.jsonl"
        ).open("x", encoding="utf8") as issues:
            stats = scan(root, lines, rows, issues, source)
    report = json.dumps(stats, ensure_ascii=False, indent=2)
    (out / "summary.json").write_text(report, encoding="utf8")
    print(report)
    return int(bool(stats["failed"] or stats["skipped"] or not stats["total"]))


if __name__ == "__main__":
    try:
        raise SystemExit(main(parse_args()))
    except (OSError, ValueError) as error:
        raise SystemExit(str(error))
