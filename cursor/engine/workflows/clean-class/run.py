"""
# @Author: Yullin
# @Date: 2026-12-15
# @Description: 按清单扫描伪框，按需发送裁图并续跑，仅向新目录写人工批准的副本。
# @Command: python run.py config.yaml scan
"""
import argparse
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import yaml

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parents[1]
sys.path[:0] = [str(ENGINE / s) for s in (
    "tools/1-DataEngine/0-Data-Organize/util", "server/util",
    "tools/0-General/0-SmartImage/qwen/util")]
import select_pseudo
from class_review import review
from vllm_client import VLLMClient


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(encoding="utf8") as stream:
        for line in stream:
            yield json.loads(line)


def identity(item):
    box_id = item.get("id")
    if isinstance(box_id, str) and box_id:
        return box_id
    return hashlib.sha256(dump(item).encode()).hexdigest()


def snapshot(root, listing):
    files = {}
    for name in listing.read_text(encoding="utf-8-sig").splitlines():
        if not name.strip():
            continue
        image = (root / name.strip()).resolve()
        image.relative_to(root)
        if not image.is_file():
            raise ValueError("缺图 " + name.strip())
        label = image.parent.parent / "jsons-bbox" / image.with_suffix(".json").name
        label.resolve().relative_to(root)
        if not label.is_file():
            rel = image.relative_to(root).as_posix()
            if rel in files:
                raise ValueError("重复图像或共用标注文件 " + rel)
            files[rel] = digest(image)
            continue
        for path in (image, label):
            rel = path.relative_to(root).as_posix()
            if rel in files:
                raise ValueError("重复图像或共用标注文件 " + rel)
            files[rel] = digest(path)
    return files


def load_reviews(path, candidates):
    latest = {}
    if not path.is_file():
        return latest
    for record in rows(path):
        key = record.get("id")
        decision = record.get("decision")
        reviewer = record.get("reviewer")
        stamp = record.get("timestamp")
        if not isinstance(key, str) or key not in candidates or decision not in ("keep", "reject", "unsure"):
            raise ValueError("人工复核与候选冲突")
        if not isinstance(reviewer, str) or not reviewer.strip() or not isinstance(stamp, str) or not stamp.strip():
            raise ValueError("人工复核缺少 reviewer 或 timestamp")
        latest[key] = record
    return latest


def verdict_of(key, done, reviews):
    if key in reviews:
        return reviews[key]["decision"]
    record = done.get(key)
    if not record:
        return None
    return record["decision"]


def main(args):
    if args.limit is not None and args.limit < 1:
        raise ValueError("limit 必须为正数")
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8-sig"))
    root, listing, out = [(args.config.parent / cfg[k]).resolve() for k in ("dataset", "list", "output")]
    classes = cfg["classes"]
    ratio = float(cfg["context_ratio"])
    if not isinstance(classes, dict) or not 1 <= ratio <= 5:
        raise ValueError("核对类别表、上下文倍率和独立输出路径")
    if not select_pseudo.output_allowed(root, out):
        raise ValueError("集内输出只允许 draft/clean-class/<run_id>，images、jsons-bbox、labels 及其他位置仍拒绝")
    prompt = (HERE / "prompt.md").read_text(encoding="utf8")
    state = out / "inputs.json"
    if args.action == "scan":
        if select_pseudo.main(argparse.Namespace(
                dataset=root, list=listing, output=out, source=str(cfg.get("source") or ""))):
            raise ValueError("先核对 issues.jsonl，修正后使用新目录")
    candidates = {}
    for item in rows(out / "candidates.jsonl"):
        if not classes or item["label"] in classes:
            candidates[identity(item)] = item
    if not candidates:
        raise ValueError("零候选，核对 description=pseudo、类别与清单，禁止自动放宽条件")
    files = snapshot(root, listing)
    inputs = dict(files=files, config=cfg, root=str(root), prompt=prompt,
                  candidates=digest(out / "candidates.jsonl"), listing=digest(listing))
    for item in candidates.values():
        image = Path(item["image"])
        label = image.parent.parent / "jsons-bbox" / image.with_suffix(".json").name
        if files[label.as_posix()] != item["sha256"]:
            raise ValueError("扫描期间标注已变化")
    if args.action == "scan":
        state.write_text(dump(inputs), encoding="utf8")
        print("待审核", len(candidates))
        return
    if json.loads(state.read_text(encoding="utf8")) != inputs:
        raise ValueError("输入、候选、配置或提示词变化，请重新扫描")
    log = out / "results.jsonl"
    done = {}
    if log.exists():
        for record in rows(log):
            key = record["id"]
            if key not in candidates or key in done or any(record.get(k) != v for k, v in candidates[key].items()) or record["decision"] not in ("keep", "reject", "unsure"):
                raise ValueError("结果与候选冲突")
            done[key] = record
    if args.action == "export":
        if not args.approved or len(done) != len(candidates):
            raise ValueError("需要完整审核和人工批准的 ID 清单")
        reviews = load_reviews(out / "reviews.jsonl", candidates)
        approved = set(args.approved.read_text(encoding="utf-8-sig").split())
        if any(key in reviews and reviews[key]["decision"] in ("keep", "unsure") for key in approved):
            raise ValueError("人工保留或存疑禁止进入删除清单")
        if not approved or not approved <= {k for k in done if verdict_of(k, done, reviews) == "reject"}:
            raise ValueError("清单只能包含已判误检的 ID")
        drops = {}
        for key in approved:
            item = candidates[key]
            image = Path(item["image"])
            label = image.parent.parent / "jsons-bbox" / image.with_suffix(".json").name
            drops.setdefault(label.as_posix(), set()).add(item["index"])
        stage = out / "copy.partial"
        if (out / "copy").exists():
            raise ValueError("副本已存在")
        stage.mkdir()
        for name, expected in files.items():
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, target)
            if digest(target) != expected:
                raise ValueError("复制期间源文件发生变化")
            if name in drops:
                doc = json.loads(target.read_text(encoding="utf-8-sig"))
                before = doc["shapes"]
                remove = drops[name]
                if any(not isinstance(i, int) or i < 0 or i >= len(before) for i in remove):
                    raise ValueError("获批框下标越界")
                kept = [v for i, v in enumerate(before) if i not in remove]
                if len(before) - len(remove) != len(kept):
                    raise ValueError("副本框数与获批移除数不一致")
                doc["shapes"] = kept
                target.write_text(dump(doc), encoding="utf8")
        (stage / "train.txt").write_text("".join("./" + n + "\n" for n in files
                                                   if Path(n).parent.name == "images"), encoding="utf8")
        (stage / "removed.json").write_text(dump(sorted(approved)), encoding="utf8")
        stage.rename(out / "copy")
        print("已移除", len(approved))
        return
    url = urlsplit(cfg["base_url"])
    if not args.allow_send or url.scheme not in ("http", "https") or not url.hostname or url.username or url.query or not cfg["model"]:
        raise ValueError("先确认模型和服务，获准发送后显式传 --allow-send")
    client = VLLMClient(cfg["base_url"], cfg["model"], timeout=90)
    before = len(done)
    attempts = 0
    with log.open("a", encoding="utf8") as stream, (out / "issues.jsonl").open("a", encoding="utf8") as issues:
        for key, item in candidates.items():
            if key in done:
                continue
            if args.limit and attempts >= args.limit:
                break
            attempts += 1
            label = item["label"]
            question = prompt + "\n类别 " + label + "\n定义 " + str(classes.get(label, label))
            try:
                result = review(client, root / item["image"], item, question, ratio)
            except Exception as exc:
                print(dump(dict(id=key, error=type(exc).__name__)), file=issues, flush=True)
                continue
            record = dict(item)
            record.update(result)
            record["id"] = key
            done[key] = record
            print(dump(done[key]), file=stream, flush=True)
    counts = Counter(v["decision"] for v in done.values())
    pending = len(candidates) - len(done)
    report = dict(total=len(candidates), pending=pending, **counts)
    (out / "review.json").write_text(dump(report), encoding="utf8")
    lines = ["# 类别审核", "", f"送审 {len(candidates)}，正检 {counts['keep']}，误检 {counts['reject']}，"
             f"待复核 {counts['unsure']}，未完成 {pending}。", "", "## 误检及待复核样本（前 100 项）", ""]
    for key, record in done.items():
        if record["decision"] != "keep" and len(lines) < 106:
            lines.append(f"- {record['decision']} · {key} · {record['label']}")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(dump(report))
    return int(attempts > len(done) - before or (pending and not args.limit))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("action", choices=("scan", "review", "export"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--allow-send", action="store_true")
    parser.add_argument("--approved", type=Path)
    try:
        raise SystemExit(main(parser.parse_args()))
    except (ValueError, KeyError, OSError, yaml.YAMLError) as error:
        raise SystemExit(str(error))
