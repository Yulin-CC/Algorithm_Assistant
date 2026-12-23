"""
# @Author: Yullin
# @Date: 2026-12-22
# @Description: 从独立评审的方案生成单变量实验表，复核同条件检测计数，只输出 JSON
# @Command: py -3 -X utf8 research.py plan.json [--results results.json]
"""
import argparse
import json
import math
from statistics import mean, pstdev
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(row, keys):
    require(isinstance(row, dict) and all(isinstance(row.get(k), str)
            and row[k].strip() for k in keys.split()), f"缺少非空文本字段，要求 {keys}")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def value_ok(v):
    return ((isinstance(v, str) and bool(v.strip())) or type(v) in (int, bool)
            or (type(v) is float and math.isfinite(v)))


def matrix(plan):
    fields(plan, "question")
    fixed = plan["fixed"]
    fields(fixed, "dataset split truth protocol code weights preprocess")
    require(all(value_ok(v) for v in fixed.values()), "固定条件须为有效标量")
    require(type(fixed.get("seed")) is int, "需要整数种子")
    for key in ("iou", "confidence"):
        require(type(fixed.get(key)) in (int, float) and 0 <= fixed[key] <= 1,
                f"{key} 须在 0 到 1 之间")
    base = plan["baseline"]
    require(isinstance(base, dict) and base and not base.keys() & fixed.keys()
            and all(k.strip() and value_ok(v) for k, v in base.items()), "基线为空、无效或覆盖固定条件")
    rows = {"baseline": {**fixed, **base}}
    proposals = plan["proposals"]
    require(isinstance(proposals, list) and len(proposals) >= 2, "至少两份方案")
    for item in proposals:
        fields(item, "id author hypothesis evidence factor reviewer objection falsifier decision")
        name, key, value = item["id"], item["factor"], item["value"]
        require(item["author"].strip().casefold() != item["reviewer"].strip().casefold(),
                f"{name} 不能自审")
        require(key in base and type(value) is type(base[key]) and value_ok(value)
                and value != base[key], f"{name} 必须改变一个同类型基线变量")
        require(set(item) == set("id author hypothesis evidence factor value reviewer objection falsifier decision".split()),
                f"{name} 包含未定义字段")
        row = {**fixed, **base, key: value}
        require(name not in rows and row not in rows.values(), f"{name} 重名或重复实验")
        rows[name] = row
    return rows


def metrics(row):
    fields(row, "source")
    tp, fp, fn = (row[k] for k in ("tp", "fp", "fn"))
    require(all(type(n) is int and n >= 0 for n in (tp, fp, fn)), "计数必须是非负整数")
    require(tp + fn > 0, "无正例，无法评估召回率")
    return {"P": tp / (tp + fp) if tp + fp else None,
            "R": tp / (tp + fn), "F1": 2 * tp / (2 * tp + fp + fn)}


def compare(rows, results):
    require(isinstance(results, dict) and results.keys() == rows.keys(), "实验 ID 缺失或多出")
    scores = {}
    for name, expected in rows.items():
        row = results[name]
        require(isinstance(row, dict) and row.get("status") == "complete", f"{name} 未完成")
        actual = row["config"]
        require(isinstance(actual, dict), f"{name} 配置无效")
        diff = sorted(k for k in expected.keys() | actual.keys()
                      if type(expected.get(k)) != type(actual.get(k)) or expected.get(k) != actual.get(k)
                      or k not in expected)
        require(not diff, f"{name} 配置不一致 {diff}")
        score = metrics(row)
        base = results["baseline"]
        require(row["tp"] + row["fn"] == base["tp"] + base["fn"], f"{name} 真值数量变化")
        scores[name] = {"source": row["source"], "metrics": score}
        ref = scores["baseline"]["metrics"]
        scores[name]["delta_pp"] = {k: None if v is None or ref[k] is None
                                    else round(100 * (v - ref[k]), 6) for k, v in score.items()}
    return scores


def paired(plan, results):
    seeds = plan["seeds"]
    require(isinstance(seeds, list) and len(seeds) >= 2 and all(type(s) is int for s in seeds)
            and len(set(seeds)) == len(seeds) and plan["fixed"]["seed"] in seeds,
            "种子列表须包含基线种子且至少有两个不同整数")
    runs = {str(seed): matrix({**plan, "fixed": {**plan["fixed"], "seed": seed}})
            for seed in seeds}
    report = {"runs": runs}
    if results is None:
        return report
    require(isinstance(results, dict) and runs.keys() == results.keys(), "种子缺失或多出")
    scores = {k: compare(rows, results[k]) for k, rows in runs.items()}
    require(len({r["baseline"]["tp"] + r["baseline"]["fn"] for r in results.values()}) == 1,
            "不同种子的真值数量不一致")
    summary = {}
    for name in next(iter(runs.values())):
        summary[name] = {}
        for metric in ("P", "R", "F1"):
            values = [row[name]["delta_pp"][metric] for row in scores.values()]
            summary[name][metric] = None if None in values else {
                "mean": mean(values), "std": pstdev(values)}
    return {**report, "comparison": scores, "paired_delta_pp": summary}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--paired", action="store_true", help="按 seeds 列表生成或核对多组配对实验")
    args = parser.parse_args()
    try:
        plan = read(args.plan)
        rows = matrix(plan)
        report = {"question": plan["question"], "reviews": plan["proposals"]}
        if args.paired:
            results = read(args.results) if args.results else None
            require(not args.results or results is not None, "结果不能为空")
            report.update(paired(plan, results))
        else:
            report["matrix"] = rows
            if args.results:
                report["comparison"] = compare(rows, read(args.results))
        print(json.dumps(report, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
