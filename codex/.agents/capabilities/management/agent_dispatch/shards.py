"""
# @Author: Yullin
# @Date: 2026-12-22
# @Description: 只读分片 LabelMe 伪框，核销双审结果，输出重试和人工复核清单。
# @Command: py -3 shards.py DATA --list TRAIN.txt --parts 2 --reviews A.json B.json
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

SELECTOR = Path(__file__).resolve().parents[4] / "engine/tools/1-DataEngine/0-Data-Organize/util/select_pseudo.py"
SPEC = importlib.util.spec_from_file_location("select_pseudo", SELECTOR)
selector = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(selector)


def fingerprint(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def plan(dataset, listing, parts):
    if parts < 1:
        raise ValueError("分片数须为正整数")
    root = dataset.resolve(strict=True)
    seen, items, protected = set(), {}, 0
    for name in listing.read_text(encoding="utf-8-sig").splitlines():
        if not name.strip():
            continue
        image = (root / name.strip()).resolve(strict=True)
        image.relative_to(root)
        if image in seen:
            raise ValueError(f"重复图片 {name}")
        seen.add(image)
        rows, skipped = selector.inspect_image(root, image)
        protected += skipped
        with image.open("rb") as stream:
            digest = hashlib.sha256()
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        for row in rows:
            key = fingerprint(row)
            if key in items:
                raise ValueError(f"重复框 {key}")
            items[key] = dict(row, id=key, image_sha256=digest.hexdigest())
    if not items:
        raise ValueError(f"无可审伪框，已保护 {protected} 项")
    count = min(parts, len(items))
    shards = [[] for _ in range(count)]
    for i, key in enumerate(sorted(items)):
        shards[i % count].append(items[key])
    return dict(snapshot=fingerprint(shards), total=len(items), protected=protected, shards=shards)


def collect(batch, files):
    ids = {box["id"] for shard in batch["shards"] for box in shard}
    reviewers = {}
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict) or data.get("snapshot") != batch["snapshot"]:
            raise ValueError(f"{path} 与当前快照不符")
        name = data.get("reviewer")
        if not isinstance(name, str) or not name.strip() or not isinstance(data.get("rows"), list):
            raise ValueError(f"{path} 缺少审核者或结果列表")
        votes = reviewers.setdefault(name.strip().casefold(), {})
        for row in data["rows"]:
            if not isinstance(row, dict) or row.get("id") not in ids:
                raise ValueError(f"{path} 含未知框")
            key = row["id"]
            decision = row.get("decision")
            if decision not in ("keep", "reject", "unsure", "failed"):
                raise ValueError(f"{key} 判定无效")
            if key in votes and not (votes[key] == "failed" and decision != "failed"):
                raise ValueError(f"{key} 同一审核者重复提交")
            votes[key] = decision
    if len(reviewers) != 2:
        raise ValueError("需要两个不同审核者，缺席者提交空 rows")
    return reviewers


def reconcile(batch, files):
    reviewers = collect(batch, files)
    agreed, comparable = 0, 0
    keep, visual, retry = [], [], []
    for part, shard in enumerate(batch["shards"]):
        for box in shard:
            key = box["id"]
            pair = {name: votes.get(key, "missing") for name, votes in reviewers.items()}
            pending = {name: v for name, v in pair.items() if v in ("failed", "missing")}
            if pending:
                retry.append(dict(id=key, part=part, pending=pending))
                continue
            a, b = pair.values()
            if "unsure" not in (a, b):
                comparable += 1
                agreed += int(a == b)
            if a == b == "keep":
                keep.append(key)
            else:
                decision = "reject" if a == b == "reject" else "unsure"
                reason = " / ".join(f"{name}={v}" for name, v in pair.items())
                visual.append(dict(box, decision=decision, reason=reason))
    return dict(snapshot=batch["snapshot"], total=batch["total"], protected=batch["protected"],
                agreed=agreed, comparable=comparable, agreement=agreed / comparable if comparable else None,
                keep=keep, visual_rows=visual, retry=retry)


def parse_args():
    parser = argparse.ArgumentParser(description="只读分片伪框，双审核销，禁止自动回写")
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--list", required=True, type=Path)
    parser.add_argument("--parts", type=int, default=1)
    parser.add_argument("--reviews", type=Path, nargs="+")
    parser.add_argument("--output", type=Path, help="数据集外的全新 JSON 文件，省略则打印")
    return parser.parse_args()


def main(args):
    batch = plan(args.dataset, args.list, args.parts)
    report = reconcile(batch, args.reviews) if args.reviews else batch
    result = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        if args.output.resolve().is_relative_to(args.dataset.resolve()):
            raise ValueError("输出须位于数据集外")
        with args.output.open("x", encoding="utf8") as stream:
            stream.write(result + "\n")
    else:
        print(result)
    return int(bool(report.get("retry") or report.get("visual_rows")))


if __name__ == "__main__":
    try:
        sys.exit(main(parse_args()))
    except (OSError, ValueError, TypeError, KeyError, OverflowError, RuntimeError) as error:
        print(error, file=sys.stderr)
        sys.exit(2)
