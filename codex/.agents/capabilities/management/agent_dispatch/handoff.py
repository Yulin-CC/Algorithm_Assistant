"""
# @Author: Yullin
# @Date: 2026-12-22
# @Description: 只读核对任务依赖、执行状态、独占资源和交付文件，在标准输出给出恢复建议。
# @Command: py -3 -X utf8 .agents/capabilities/management/agent_dispatch/handoff.py --root .tmp tasks.json
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from graphlib import TopologicalSorter
from pathlib import Path, PureWindowsPath


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("JSON 字段重复")
    return obj


def name(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("标识须为无首尾空格的非空字符串")
    return value


def names(values):
    if not isinstance(values, list) or len(set(map(name, values))) != len(values):
        raise ValueError("需要无重复的字符串列表")
    return values


def output_path(root, value):
    parts = name(value).replace("\\", "/").split("/")
    if any(part in ("", ".", "..") or ":" in part or part.endswith((" ", "."))
           or PureWindowsPath(part).is_reserved() for part in parts):
        raise ValueError(f"需使用根目录下的普通相对路径 {value}")
    path = root
    for part in parts:
        path = path / part
        if path.is_symlink() or path.resolve() != path:
            raise ValueError(f"不接受重定向路径 {value}")
        if path != root.joinpath(*parts) and path.exists() and not path.is_dir():
            raise ValueError(f"上级目录被文件占用 {value}")
    return path


def normalize(rows, root):
    if not isinstance(rows, list) or not rows:
        raise ValueError("任务清单应为非空数组")
    jobs = {}
    paths = {}
    fields = {"id", "owner", "output", "depends", "resources", "state", "review"}
    for row in rows:
        if not isinstance(row, dict) or set(row) - fields:
            raise ValueError("任务格式或字段无效")
        key = name(row["id"])
        if key in jobs:
            raise ValueError(f"任务重复 {key}")
        path = output_path(root, row["output"])
        parts = tuple(p.casefold() for p in path.relative_to(root).parts)
        for other, prior in paths.items():
            n = min(len(parts), len(prior))
            if parts[:n] == prior[:n]:
                raise ValueError(f"独占写路径冲突 {other} / {key}")
        paths[key] = parts
        state = row.get("state", "unknown")
        if state not in ("running", "unknown", "stopped"):
            raise ValueError(f"状态无效 {key}")
        jobs[key] = dict(path=path, owner=name(row["owner"]), state=state,
                         resources=names(row["resources"]), depends=names(row["depends"]),
                         review=row.get("review"))
    for key, job in jobs.items():
        if set(job["depends"]) - jobs.keys():
            raise ValueError(f"依赖不存在 {key}")
    return jobs


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()


def inspect_file(job, upstream):
    path = job["path"]
    try:
        info = path.stat()
    except FileNotFoundError:
        return {"action": "ready"}
    if not path.is_file() or info.st_nlink != 1:
        return {"action": "hold", "reason": "产物非独立普通文件"}
    actual = digest(path)
    result = {"action": "review", "sha256": actual}
    review = job["review"]
    if not isinstance(review, dict):
        return result
    reviewer = name(review.get("reviewer"))
    evidence = name(review.get("evidence"))
    if (reviewer.casefold() != job["owner"].casefold() and review.get("passed") is True
            and review.get("sha256") == actual and review.get("inputs", {}) == upstream):
        result.update(action="accepted", reviewer=reviewer, evidence=evidence)
    return result


def check(rows, root):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("产物根必须是目录")
    jobs = normalize(rows, root)
    order = TopologicalSorter({k: v["depends"] for k, v in jobs.items()}).static_order()
    results, busy = {}, {}
    for key, job in jobs.items():
        if job["state"] != "stopped":
            for resource in job["resources"]:
                busy.setdefault(resource.casefold(), []).append(key)
    for key in order:
        job = jobs[key]
        deps = job["depends"]
        pending = [dep for dep in deps if results[dep]["action"] != "accepted"]
        conflicts = {r: [i for i in busy.get(r.casefold(), []) if i != key] for r in job["resources"]}
        conflicts = {r: ids for r, ids in conflicts.items() if ids}
        if job["state"] != "stopped":
            action = "monitor" if job["state"] == "running" and not conflicts and not pending else "hold"
            result = dict(action=action, state=job["state"], conflicts=conflicts, pending=pending)
        elif pending:
            result = dict(action="wait", pending=pending)
        else:
            result = inspect_file(job, {dep: results[dep]["sha256"] for dep in deps})
            if result["action"] == "ready":
                if conflicts:
                    result = dict(action="wait", conflicts=conflicts)
                else:
                    for resource in job["resources"]:
                        busy[resource.casefold()] = [key]
        results[key] = result
    return {"counts": dict(Counter(v["action"] for v in results.values())), "tasks": results}


def parse_args():
    parser = argparse.ArgumentParser(description="只读检查交接，输出 JSON，不派工、不改文件")
    parser.add_argument("manifest", help="UTF-8 JSON 清单，- 表示标准输入")
    parser.add_argument("--root", required=True, type=Path, help="允许核对的本地产物目录")
    return parser.parse_args()


def main(args):
    try:
        data = sys.stdin.buffer.read() if args.manifest == "-" else Path(args.manifest).read_bytes()
        report = check(json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_fields), args.root)
    except (KeyError, ValueError, RuntimeError, OSError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(set(report["counts"]) != {"accepted"})


if __name__ == "__main__":
    sys.exit(main(parse_args()))
