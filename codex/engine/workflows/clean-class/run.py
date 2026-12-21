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


def snapshot(root, listing):
    files = {}
    for name in listing.read_text(encoding="utf-8-sig").splitlines():
        if not name.strip():
            continue
        image = (root / name.strip()).resolve()
        label = image.parent.parent / "jsons-bbox" / image.with_suffix(".json").name
        for path in (image, label):
            path.resolve().relative_to(root)
            rel = path.relative_to(root).as_posix()
            if rel in files:
                raise ValueError("重复图像或共用标注文件 " + rel)
            files[rel] = digest(path)
    return files


def main(args):
    if args.limit is not None and args.limit < 1:
        raise ValueError("limit 必须为正数")
    cfg = yaml.safe_load(args.config.read_text(encoding="utf-8-sig"))
    root, listing, out = [(args.config.parent / cfg[k]).resolve() for k in ("dataset", "list", "output")]
    classes = cfg["classes"]
    ratio = float(cfg["context_ratio"])
    if not isinstance(classes, dict) or not 1 <= ratio <= 5 or out.is_relative_to(root):
        raise ValueError("核对类别表、上下文倍率和独立输出路径")
    prompt = (HERE / "prompt.md").read_text(encoding="utf8")
    state = out / "inputs.json"
    if args.action == "scan":
        if select_pseudo.main(argparse.Namespace(dataset=root, list=listing, output=out)):
            raise ValueError("先核对 issues.jsonl，修正后使用新目录")
    candidates = {}
    for item in rows(out / "candidates.jsonl"):
        if not classes or item["label"] in classes:
            key = hashlib.sha256(dump(item).encode()).hexdigest()
            candidates[key] = item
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
    visual = args.action in ("visual", "finalize")
    decisions = {}
    if visual:
        if len(done) != len(candidates):
            raise ValueError("先完成全部模型审核，未完成项不能进入最终复核")
        counts = Counter(row["decision"] for row in done.values())
        if (json.loads((out / "review.json").read_text(encoding="utf8")) !=
                dict(total=len(done), pending=0, **counts) or
                any(not isinstance(r.get("reason"), str) or not r["reason"].strip() for r in done.values())):
            raise ValueError("请核对清洗报告、逐框判定及理由")
        sys.path.insert(0, str(ENGINE / "tools/2-VisualEngine"))
        from visual_engine import Review, serve
        session = Review(root, list(done.values()), out / "visual", inputs, demo=cfg.get("demo") is True)
        if args.action == "visual":
            if getattr(args, "compact", False):
                serve(session, not args.no_browser)
            else:
                from studio import launch
                launch(session, not args.no_browser)
            return
        if session.state["complete"] is not True:
            raise ValueError("尚未人工确认完成")
        decisions = session.state["choices"]
        approved = {k for k, v in decisions.items() if v["action"] == "remove"}
    if args.action in ("export", "finalize"):
        if not visual:
            if not args.approved or len(done) != len(candidates):
                raise ValueError("需要完整审核和人工批准的 ID 清单")
            approved = set(args.approved.read_text(encoding="utf-8-sig").split())
            if not approved or not approved <= {k for k in done if done[k]["decision"] == "reject"}:
                raise ValueError("清单只能包含已判误检的 ID")
        edits = {}
        for key, choice in decisions.items():
            item = candidates[key]
            image = Path(item["image"])
            label = image.parent.parent / "jsons-bbox" / image.with_suffix(".json").name
            edits.setdefault(label.as_posix(), {})[item["index"]] = choice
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
            if name in drops or name in edits:
                doc = json.loads(target.read_text(encoding="utf-8-sig"))
                for index, choice in edits.get(name, {}).items():
                    shape = doc["shapes"][index]
                    if shape.get("description") != "pseudo":
                        raise ValueError("拒绝改写非伪框")
                    if choice["action"] == "remove":
                        continue
                    if shape.get("flags") is None:
                        shape["flags"] = {}
                    flags = shape.setdefault("flags", {})
                    if choice["action"] == "revise":
                        x, y, right, bottom = choice["xyxy"]
                        shape["points"] = [[x, y], [right, bottom]]
                        flags["human_revised"] = True
                    flags["human_class_confirmed"] = True
                doc["shapes"] = [v for i, v in enumerate(doc["shapes"]) if i not in drops.get(name, ())]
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
    evidence = out / "review"
    evidence.mkdir(exist_ok=True)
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
                result = review(client, root / item["image"], item, question, ratio, evidence / (key + ".jpg"))
            except Exception as exc:
                print(dump(dict(id=key, error=type(exc).__name__)), file=issues, flush=True)
                continue
            done[key] = dict(id=key, **item, **result)
            print(dump(done[key]), file=stream, flush=True)
    counts = Counter(v["decision"] for v in done.values())
    pending = len(candidates) - len(done)
    report = dict(total=len(candidates), pending=pending, **counts)
    (out / "review.json").write_text(dump(report), encoding="utf8")
    lines = ["# 类别审核", "", f"送审 {len(candidates)}，正检 {counts['keep']}，误检 {counts['reject']}，"
             f"待复核 {counts['unsure']}，未完成 {pending}。", "", "## 误检及待复核样本（前 100 项）", ""]
    for key, record in done.items():
        if record["decision"] != "keep" and len(lines) < 106:
            lines.append(f"- [{record['decision']} · {key}](review/{key}.jpg) · {record['label']}")
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(dump(report))
    return int(attempts > len(done) - before or (pending and not args.limit))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("action", choices=("scan", "review", "export", "visual", "finalize"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--allow-send", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--compact", action="store_true", help="使用旧版简易审阅界面")
    parser.add_argument("--approved", type=Path)
    try:
        raise SystemExit(main(parser.parse_args()))
    except (ValueError, KeyError, OSError, yaml.YAMLError) as error:
        raise SystemExit(str(error))
