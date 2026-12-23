"""
# @Author: Yullin
# @Date: 2026-12-21
# @Description: 只读核对本机 VLLabel 类别清洗任务、逐框报告与审阅接口，输出审阅链接。
# @Command: py -3 check_platform.py DATASET TASK_ID --model MODEL
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler, Request


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def verify(plan, job, rows, page, model):
    if (plan["steps"] != ["clean"] or plan["auditModel"] != model
            or job["state"] != "已完成" or job["unresolved"] != 0
            or not (job["done"] == job["total"] == plan["affected"] > 0)):
        raise ValueError("任务、模型或进度不符，检查未判定项")
    if not page["report"] or not len(rows) == plan["candidates"] > 0:
        raise ValueError("审阅未加载报告或候选数量不符")
    live = {(x["name"], x["index"]): x for x in page["items"] if x.get("decision")}
    if len(live) != sum(bool(x.get("decision")) for x in page["items"]):
        raise ValueError("审阅结果重复")
    counts, statuses = Counter(), Counter()
    for row in rows:
        item = live.pop((Path(row["image"]).name, row["index"]), None)
        if (not item or row["image"] != "images/" + item["name"]
                or row["bbox"] != item["box"] or row["label"] != item["label"]
                or row["decision"] not in ("keep", "reject", "unsure")
                or not isinstance(row["reason"], str) or not row["reason"].strip()
                or row["reason"].startswith("未判定，请人工审阅")
                or any(row[k] != item[k] for k in ("decision", "reason"))
                or item["status"] not in ("keep", "remove", "pending")):
            raise ValueError("报告重复、判定无效或当前框与报告不一致")
        counts[row["decision"]] += 1
        statuses[item["status"]] += 1
    if live or any(counts[k] != job[k] for k in ("keep", "reject", "unsure")):
        raise ValueError("任务统计与逐框判定不一致")
    return dict(model=model, decisions=dict(counts), review=dict(statuses))


def check(root, task, model, port):
    base = f"http://127.0.0.1:{port}"
    client = build_opener(ProxyHandler({}), LocalOnly())
    with client.open(base + "/review", timeout=10) as response:
        token = re.search(rb"'X-Task':'([a-f0-9]+)'", response.read())
    if not token:
        raise ValueError("请核对本机 VLLabel 版本和端口")

    def post(route, **data):
        headers = {"X-Task": token[1].decode(), "Content-Type": "application/json"}
        req = Request(base + route, json.dumps(data).encode(), headers)
        with client.open(req, timeout=30) as response:
            return json.load(response)

    plan = next((p for p in post("/tasks") if p["id"] == task), None)
    if not plan or Path(plan["path"]).resolve() != root / "images":
        raise ValueError("任务与数据目录不匹配")
    run = plan["runId"]
    if not re.fullmatch("[a-f0-9]+", run) or plan["auditFile"] != f"draft/class-audit/{run}.jsonl":
        raise ValueError("报告路径不匹配")
    report = (root / plan["auditFile"]).resolve(strict=True)
    report.relative_to(root)
    with report.open(encoding="utf8") as stream:
        rows = [json.loads(line) for line in stream]
    cfg = dict(path=post("/register", path=str(root)), task=task, layer="bbox")
    job = post("/runs")[run]
    page = post("/review", op="list", **cfg)
    result = verify(plan, job, rows, page, model)
    result["url"] = base + "/review#" + quote(json.dumps(cfg, ensure_ascii=False, separators=(",", ":")), safe="")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("task")
    parser.add_argument("--model", required=True)
    parser.add_argument("--port", type=int, default=18789)
    parser.add_argument("--require-reviewed", action="store_true")
    args = parser.parse_args()
    try:
        result = check(args.dataset.resolve(strict=True), args.task, args.model, args.port)
        print(json.dumps(result, ensure_ascii=False))
        if args.require_reviewed and result["review"].get("pending"):
            parser.error("尚有未审目标")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
