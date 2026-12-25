"""
# @Author: Yullin
# @Date: 2026-12-15
# @Description: 隔离验证类别清洗、断点续跑、金标保护和批准导出。
# @Command: python -m unittest discover -s tests
"""
import importlib.util
import json
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


class ReviewTest(unittest.TestCase):
    def test_roundtrip(self):
        spec = importlib.util.spec_from_file_location("clean", ROOT / "engine/workflows/clean-class/run.py")
        flow = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(flow)
        from PIL import Image
        (ROOT / ".tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp") as temp:
            base = Path(temp)
            for d in ("images", "jsons-bbox"):
                (base / "dataset" / d).mkdir(parents=True)
            Image.new("RGB", (40, 40)).save(base / "dataset/images/a.jpg")
            box = dict(label="car", description="pseudo", shape_type="rectangle", points=[[3, 3], [25, 25]])
            gold = dict(box, description="")
            source = base / "dataset/jsons-bbox/a.json"
            shapes = [gold, box, box, box, dict(box, label="bus")]
            original = json.dumps(dict(shapes=shapes))
            source.write_text(original)
            (base / "train.txt").write_text("images/a.jpg")
            config = dict(dataset="dataset", list="train.txt", output="run", classes={"car":"car"},
                          model="fixture", base_url="http://127.0.0.1/v1", context_ratio=1.5)
            args = Namespace(config=base/"config.yaml", action="scan", limit=None, approved=None, allow_send=False)
            args.config.write_text(json.dumps(config))
            flow.main(args)
            args.action = "review"
            with self.assertRaises(ValueError):
                flow.main(args)
            args.allow_send = True
            replies = ["bad"] + [json.dumps(dict(decision=d, reason="fixture")) for d in ("keep","reject","unsure")]
            with patch.object(flow.VLLMClient, "describe_image", side_effect=replies) as ask:
                args.limit = 2
                self.assertEqual(flow.main(args), 1)
                args.limit = None
                self.assertEqual(flow.main(args), 0)
                self.assertEqual(flow.main(args), 0)
                self.assertEqual(ask.call_count, 4)
            results = list(flow.rows(base / "run/results.jsonl"))
            args.action = "export"
            args.approved = base / "approved.txt"
            args.approved.write_text(results[0]["id"])
            with self.assertRaises(ValueError):
                flow.main(args)
            args.approved.write_text(results[1]["id"])
            source.write_text(original + " ")
            with self.assertRaises(ValueError):
                flow.main(args)
            source.write_text(original)
            flow.main(args)
            self.assertEqual(source.read_text(), original)
            copy = base / "run/copy/jsons-bbox/a.json"
            self.assertEqual(json.loads(copy.read_bytes())["shapes"], [gold, box, box, shapes[-1]])
            with self.assertRaises(ValueError):
                flow.main(args)


def load_flow():
    spec = importlib.util.spec_from_file_location("clean_rules", ROOT / "engine/workflows/clean-class/run.py")
    flow = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(flow)
    return flow


def rectangle(label, points, description="pseudo", shape_type="rectangle"):
    return dict(label=label, description=description, shape_type=shape_type, points=points)


def write_case(base, images, classes=None):
    from PIL import Image
    for folder in ("images", "jsons-bbox"):
        (base / "dataset" / folder).mkdir(parents=True)
    lines = []
    sources = {}
    for name, shapes in images:
        Image.new("RGB", (40, 40)).save(base / "dataset/images" / name)
        lines.append("images/" + name)
        if shapes is None:
            continue
        path = base / "dataset/jsons-bbox" / (Path(name).stem + ".json")
        path.write_text(json.dumps(dict(shapes=shapes)), encoding="utf8")
        sources[name] = path.read_bytes()
    (base / "train.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
    config = dict(dataset="dataset", list="train.txt", output="run",
                  classes={"car": "car"} if classes is None else classes,
                  model="fixture", base_url="http://127.0.0.1/v1", context_ratio=1.5)
    (base / "config.yaml").write_text(json.dumps(config), encoding="utf8")
    return sources


def scan_args(base):
    return Namespace(config=base / "config.yaml", action="scan", limit=None, approved=None, allow_send=False)


def reply(decision):
    return json.dumps(dict(decision=decision, reason="fixture"))


def review_with(flow, args, side):
    args.action = "review"
    args.allow_send = True
    with patch.object(flow.VLLMClient, "describe_image", side_effect=list(side)) as ask:
        code = flow.main(args)
    return code, ask.call_count


class RuleTest(unittest.TestCase):
    def test_resume_appends_only(self):
        flow = load_flow()
        (ROOT / ".tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp") as temp:
            base = Path(temp)
            boxes = [rectangle("car", [[3, 3], [12, 12]]), rectangle("car", [[14, 4], [24, 16]]),
                     rectangle("car", [[8, 18], [20, 32]])]
            write_case(base, [("a.jpg", boxes)])
            flow.main(scan_args(base))
            args = scan_args(base)
            args.limit = 1
            code, calls = review_with(flow, args, [reply("keep"), reply("reject"), reply("unsure")])
            self.assertEqual(code, 0)
            self.assertEqual(calls, 1)
            log = base / "run/results.jsonl"
            first = log.read_bytes()
            self.assertEqual(len(list(flow.rows(log))), 1)
            args.limit = None
            code, calls = review_with(flow, args, [reply("reject"), reply("unsure")])
            self.assertEqual(code, 0)
            self.assertEqual(calls, 2)
            self.assertTrue(log.read_bytes().startswith(first))
            saved = log.read_bytes()
            code, calls = review_with(flow, args, [])
            self.assertEqual(code, 0)
            self.assertEqual(calls, 0)
            self.assertEqual(log.read_bytes(), saved)
            rows = list(flow.rows(log))
            self.assertEqual([row["decision"] for row in rows], ["keep", "reject", "unsure"])
            self.assertEqual(len({row["id"] for row in rows}), 3)

    def test_protected_shapes_survive_export(self):
        flow = load_flow()
        (ROOT / ".tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp") as temp:
            base = Path(temp)
            shapes = [
                rectangle("sign", [[1, 1], [5, 5]], "pesudo"),
                rectangle("car", [[2, 2], [8, 3], [4, 9]], "pseudo", "polygon"),
                rectangle("car", [[3, 3], [12, 12]]),
                rectangle("gold", [[6, 20], [12, 30]], ""),
                rectangle("car", [[14, 22], [20, 36]], "Pseudo"),
                rectangle("car", [[14, 4], [24, 16]]),
                rectangle("car", [[21, 21], [28, 28]], "pseudo "),
            ]
            sources = write_case(base, [("a.jpg", shapes)])
            flow.main(scan_args(base))
            picked = list(flow.rows(base / "run/candidates.jsonl"))
            self.assertEqual([item["shape_index"] for item in picked], [2, 5])
            self.assertTrue(all(item["description"] == "pseudo" for item in picked))
            args = scan_args(base)
            review_with(flow, args, [reply("reject"), reply("keep")])
            rows = list(flow.rows(base / "run/results.jsonl"))
            args.action = "export"
            args.allow_send = False
            args.approved = base / "approved.txt"
            args.approved.write_text(rows[0]["id"] + "\n", encoding="utf8")
            before = sources["a.jpg"]
            flow.main(args)
            self.assertEqual((base / "dataset/jsons-bbox/a.json").read_bytes(), before)
            copy = json.loads((base / "run/copy/jsons-bbox/a.json").read_text(encoding="utf8"))["shapes"]
            self.assertEqual(copy, [shapes[0], shapes[1], shapes[3], shapes[4], shapes[5], shapes[6]])
            self.assertEqual(len(shapes) - 1, len(copy))

    def test_failed_request_is_not_reject(self):
        flow = load_flow()
        (ROOT / ".tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp") as temp:
            base = Path(temp)
            boxes = [rectangle("car", [[3, 3], [12, 12]]), rectangle("car", [[14, 4], [24, 16]]),
                     rectangle("car", [[8, 18], [20, 32]])]
            write_case(base, [("a.jpg", boxes)])
            flow.main(scan_args(base))
            ids = [item["id"] for item in flow.rows(base / "run/candidates.jsonl")]
            args = scan_args(base)
            code, calls = review_with(flow, args, [RuntimeError("down"), json.dumps(dict(decision="reject")), reply("keep")])
            self.assertEqual(code, 1)
            self.assertEqual(calls, 3)
            done = list(flow.rows(base / "run/results.jsonl"))
            self.assertEqual([row["id"] for row in done], [ids[2]])
            self.assertEqual(done[0]["decision"], "keep")
            self.assertNotIn("reject", {row["decision"] for row in done})
            issues = list(flow.rows(base / "run/issues.jsonl"))
            failed = {item["id"] for item in issues if "id" in item}
            self.assertEqual(failed, {ids[0], ids[1]})
            self.assertTrue(all(item.get("decision") != "reject" for item in issues))
            report = json.loads((base / "run/review.json").read_text(encoding="utf8"))
            self.assertEqual(report["pending"], 2)
            self.assertNotIn("reject", report)
            saved = (base / "run/results.jsonl").read_bytes()
            code, calls = review_with(flow, args, [reply("unsure"), reply("reject")])
            self.assertEqual(code, 0)
            self.assertEqual(calls, 2)
            self.assertTrue((base / "run/results.jsonl").read_bytes().startswith(saved))
            rows = list(flow.rows(base / "run/results.jsonl"))
            by_id = {row["id"]: row["decision"] for row in rows}
            self.assertEqual(by_id, {ids[2]: "keep", ids[0]: "unsure", ids[1]: "reject"})

    def test_human_review_overrides_model(self):
        flow = load_flow()
        (ROOT / ".tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp") as temp:
            base = Path(temp)
            shapes = [
                rectangle("gold", [[1, 1], [4, 4]], ""),
                rectangle("car", [[3, 3], [12, 12]]),
                rectangle("car", [[14, 4], [24, 16]]),
                rectangle("car", [[8, 18], [20, 32]]),
            ]
            sources = write_case(base, [("a.jpg", shapes)])
            flow.main(scan_args(base))
            ids = [item["id"] for item in flow.rows(base / "run/candidates.jsonl")]
            args = scan_args(base)
            review_with(flow, args, [reply("reject"), reply("reject"), reply("keep")])
            log = (base / "run/results.jsonl").read_bytes()
            reviews = base / "run/reviews.jsonl"
            def line(key, decision, stamp):
                return json.dumps(dict(id=key, decision=decision, reviewer="human", timestamp=stamp), ensure_ascii=False)
            reviews.write_text(line(ids[0], "reject", "2026-12-15T19:00:00") + "\n", encoding="utf8")
            with reviews.open("a", encoding="utf8") as stream:
                stream.write(line(ids[0], "keep", "2026-12-15T19:05:00") + "\n")
                stream.write(line(ids[1], "unsure", "2026-12-15T19:06:00") + "\n")
                stream.write(line(ids[2], "reject", "2026-12-15T19:07:00") + "\n")
            args.action = "export"
            args.allow_send = False
            args.approved = base / "approved.txt"
            for blocked in (ids[0], ids[1]):
                args.approved.write_text(blocked + "\n", encoding="utf8")
                with self.assertRaises(ValueError) as caught:
                    flow.main(args)
                self.assertIn("人工", str(caught.exception))
                self.assertFalse((base / "run/copy").exists())
            self.assertEqual((base / "run/results.jsonl").read_bytes(), log)
            args.approved.write_text(ids[2] + "\n", encoding="utf8")
            flow.main(args)
            self.assertEqual((base / "dataset/jsons-bbox/a.json").read_bytes(), sources["a.jpg"])
            self.assertEqual((base / "run/results.jsonl").read_bytes(), log)
            copy = json.loads((base / "run/copy/jsons-bbox/a.json").read_text(encoding="utf8"))["shapes"]
            self.assertEqual(copy, shapes[:3])
            removed = json.loads((base / "run/copy/removed.json").read_text(encoding="utf8"))
            self.assertEqual(removed, [ids[2]])

    def test_export_uses_approved_reject_list(self):
        flow = load_flow()
        (ROOT / ".tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp") as temp:
            base = Path(temp)
            kept_pseudo = rectangle("car", [[14, 4], [24, 16]])
            drop_a = rectangle("car", [[3, 3], [12, 12]])
            drop_b = rectangle("car", [[8, 18], [20, 32]])
            gold = rectangle("pole", [[1, 1], [4, 6]], "describe")
            other = [rectangle("car", [[6, 6], [16, 16]]), rectangle("sign", [[18, 18], [30, 30]], "")]
            images = [
                ("a.jpg", [gold, drop_a, kept_pseudo, drop_b]),
                ("skip.jpg", None),
                ("c.jpg", other),
            ]
            sources = write_case(base, images)
            list_bytes = (base / "train.txt").read_bytes()
            flow.main(scan_args(base))
            issues = list(flow.rows(base / "run/issues.jsonl"))
            self.assertTrue(any(item.get("error") == "缺标注" and item.get("image") == "images/skip.jpg" for item in issues))
            self.assertFalse((base / "dataset/jsons-bbox/skip.json").exists())
            by_image = {}
            for item in flow.rows(base / "run/candidates.jsonl"):
                by_image.setdefault(item["image"], []).append(item)
            self.assertEqual(len(by_image["images/a.jpg"]), 3)
            self.assertEqual(len(by_image["images/c.jpg"]), 1)
            args = scan_args(base)
            review_with(flow, args, [reply("reject"), reply("keep"), reply("reject"), reply("reject")])
            rows = {row["id"]: row for row in flow.rows(base / "run/results.jsonl")}
            approved_ids = [by_image["images/a.jpg"][0]["id"], by_image["images/a.jpg"][2]["id"]]
            self.assertTrue(all(rows[key]["decision"] == "reject" for key in approved_ids))
            held = by_image["images/c.jpg"][0]["id"]
            self.assertEqual(rows[held]["decision"], "reject")
            args.action = "export"
            args.allow_send = False
            args.approved = base / "approved.txt"
            args.approved.write_text("\n".join(approved_ids) + "\n", encoding="utf8")
            raw_a = sources["a.jpg"]
            raw_c = sources["c.jpg"]
            flow.main(args)
            self.assertEqual((base / "dataset/jsons-bbox/a.json").read_bytes(), raw_a)
            self.assertEqual((base / "dataset/jsons-bbox/c.json").read_bytes(), raw_c)
            self.assertEqual((base / "train.txt").read_bytes(), list_bytes)
            self.assertFalse((base / "dataset/jsons-bbox/skip.json").exists())
            self.assertFalse((base / "run/copy/jsons-bbox/skip.json").exists())
            listing = (base / "run/copy/train.txt").read_text(encoding="utf8")
            self.assertIn("images/skip.jpg", listing)
            self.assertIn("images/a.jpg", listing)
            self.assertIn("images/c.jpg", listing)
            copy_a = json.loads((base / "run/copy/jsons-bbox/a.json").read_text(encoding="utf8"))["shapes"]
            copy_c = json.loads((base / "run/copy/jsons-bbox/c.json").read_text(encoding="utf8"))["shapes"]
            self.assertEqual(len(copy_a), 4 - 2)
            self.assertEqual(copy_a, [gold, kept_pseudo])
            self.assertEqual(len(copy_c), len(other))
            self.assertEqual(copy_c, other)
            self.assertEqual((base / "run/copy/jsons-bbox/c.json").read_bytes(), raw_c)
            removed = json.loads((base / "run/copy/removed.json").read_text(encoding="utf8"))
            self.assertEqual(removed, sorted(approved_ids))

    def test_fenced_json_parses_invalid_fence_stays_pending(self):
        spec = importlib.util.spec_from_file_location(
            "class_review_fence", ROOT / "engine/tools/0-General/0-SmartImage/qwen/util/class_review.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        fenced = "```json\n" + json.dumps(dict(decision="keep", reason="红框是车"), ensure_ascii=False) + "\n```"
        parsed = module.parse_verdict(fenced)
        self.assertEqual(parsed["decision"], "keep")
        self.assertEqual(parsed["reason"], "红框是车")
        self.assertEqual(parsed["raw"], fenced)
        self.assertEqual(module.parse_verdict("```\n" + reply("reject") + "\n```")["decision"], "reject")
        spaced = "``` json\n" + reply("keep") + "\n```"
        self.assertEqual(module.parse_verdict(spaced)["decision"], "keep")
        self.assertEqual(module.parse_verdict(reply("unsure"))["decision"], "unsure")
        mixed = "结论：reject\n理由：红框不是救护车\n" + json.dumps(
            dict(decision="reject", reason="红框不是救护车"), ensure_ascii=False)
        self.assertEqual(module.parse_verdict(mixed)["decision"], "reject")
        prose = "结论：unsure\n理由：目标过小，看不清特种标识"
        parsed_prose = module.parse_verdict(prose)
        self.assertEqual(parsed_prose["decision"], "unsure")
        self.assertIn("过小", parsed_prose["reason"])
        missing_brace = '"decision": "reject", "reason": "红框不是救护车"}'
        self.assertEqual(module.parse_verdict(missing_brace)["decision"], "reject")
        reason_outside = '{ "decision": "keep" }\n红框是卡车货箱'
        self.assertEqual(module.parse_verdict(reason_outside)["reason"], "红框是卡车货箱")
        for raw in (
            "```json\n" + json.dumps(dict(decision="accept", reason="不是三类")) + "\n```",
            "```json\n不是 JSON\n```",
            "```json\n" + json.dumps(dict(decision="keep", reason="  ")) + "\n```",
            "```json\n" + json.dumps(dict(decision="keep ")) + "\n```",
        ):
            with self.assertRaises((json.JSONDecodeError, ValueError)):
                module.parse_verdict(raw)
        flow = load_flow()
        (ROOT / ".tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp") as temp:
            base = Path(temp)
            boxes = [rectangle("car", [[3, 3], [12, 12]]), rectangle("car", [[14, 4], [24, 16]])]
            write_case(base, [("a.jpg", boxes)])
            flow.main(scan_args(base))
            ids = [item["id"] for item in flow.rows(base / "run/candidates.jsonl")]
            args = scan_args(base)
            illegal = "```json\n" + json.dumps(dict(decision="accept", reason="不是三类"), ensure_ascii=False) + "\n```"
            code, calls = review_with(flow, args, [fenced, illegal])
            self.assertEqual((code, calls), (1, 2))
            done = list(flow.rows(base / "run/results.jsonl"))
            self.assertEqual([(row["id"], row["decision"]) for row in done], [(ids[0], "keep")])
            self.assertNotIn("reject", {row["decision"] for row in done})
            issues = list(flow.rows(base / "run/issues.jsonl"))
            self.assertEqual(issues, [dict(id=ids[1], error="ValueError")])
            report = json.loads((base / "run/review.json").read_text(encoding="utf8"))
            self.assertEqual(report["pending"], 1)
            self.assertNotIn("reject", report)
