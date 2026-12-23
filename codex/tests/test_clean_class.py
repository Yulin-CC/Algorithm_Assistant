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
    def test_platform_review(self):
        spec = importlib.util.spec_from_file_location("platform_check", ROOT / "engine/workflows/clean-class/check_platform.py")
        check = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(check)
        plan = dict(steps=["clean"], auditModel="test", affected=1, candidates=1)
        job = dict(state="已完成", unresolved=0, done=1, total=1, keep=0, reject=0, unsure=1)
        row = dict(image="images/a.jpg", index=0, label="plane", bbox=[1,2,3,4], decision="unsure", reason="遮挡")
        item = dict(row, name="a.jpg", box=row["bbox"], status="pending")
        page = dict(items=[item], report=True)
        def verify(p=plan, j=job, rows=None, view=page):
            return check.verify(p, j, [row] if rows is None else rows, view, "test")
        self.assertEqual(verify()["review"], {"pending": 1})
        self.assertEqual(verify(view=dict(page, items=[dict(item, status="keep")]))["decisions"], {"unsure": 1})
        for case in [dict(rows=[]), dict(j=dict(job, unresolved=1)), dict(p=dict(plan, auditModel="other")),
                     dict(j=dict(job, keep=1)), dict(view=dict(page, report=False)),
                     dict(view=dict(page, items=[dict(item, box=[0,2,3,4])])),
                     dict(p=dict(plan, candidates=2), rows=[row, row]), dict(rows=[dict(row, reason="")])]:
            with self.subTest(case=case), self.assertRaises(ValueError):
                verify(**case)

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
            verified = dict(box, flags={"human_class_confirmed": True})
            shapes = [gold, box, box, box, verified, dict(box, label="bus")]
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
            replies[-1] = "```json\n" + replies[-1] + "\n```"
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
            self.assertEqual(json.loads(copy.read_bytes())["shapes"], [gold, box, box, verified, shapes[-1]])
            with self.assertRaises(ValueError):
                flow.main(args)
