"""
# @Author: Yullin
# @Date: 2026-12-21
# @Description: 在隔离目录验证清洗、人工决定、恢复与安全导出，不调用模型。
# @Command: py -3 -m unittest discover -s tests
"""
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine/tools/2-VisualEngine"))
import visual_engine as ve

spec = importlib.util.spec_from_file_location("clean_flow", ROOT / "engine/workflows/clean-class/run.py")
flow = importlib.util.module_from_spec(spec)
spec.loader.exec_module(flow)


def fixture(base, demo=False):
    root = base / "dataset"
    for folder in ("images", "jsons-bbox"):
        (root / folder).mkdir(parents=True)
    image = Image.new("RGB", (800, 480), "#b6b9bc")
    draw = ImageDraw.Draw(image)
    draw.line([(55, 50), (90, 132), (147, 150), (128, 205), (205, 251)], "#292d35", 6)
    draw.line([(147, 150), (177, 103), (221, 86)], "#292d35", 3)
    draw.rectangle((335, 45, 391, 230), fill="#fdf6d7")
    draw.line([(553, 155), (620, 210), (582, 246), (720, 366)], "#303338", 7)
    image.save(root / "images/road.png")
    boxes = [[[35,30],[245,270]], [[330,40],[410,240]], [[540,140],[655,260]], [[1,1],[8,8]]]
    shapes = [dict(label="crack", points=box, shape_type="rectangle",
                   description="pseudo" if i < 3 else "gold") for i, box in enumerate(boxes)]
    (root / "jsons-bbox/road.json").write_text(json.dumps(dict(shapes=shapes)), encoding="utf8")
    (base / "train.txt").write_text("images/road.png", encoding="utf8")
    cfg = dict(demo=demo, dataset="dataset", list="train.txt", output="run", classes={}, model="mock",
               base_url="http://127.0.0.1/v1", context_ratio=1.5)
    args = Namespace(config=base/"config.yaml", action="scan", limit=None, allow_send=True, approved=None)
    args.config.write_text(json.dumps(cfg), encoding="utf8")
    flow.main(args)
    args.action = "review"
    replies = [json.dumps(dict(decision=d, reason="模拟判定 · "+r)) for d,r in
               [("keep","裂缝纹理清晰"), ("reject","路面标线"), ("unsure","框可能不完整")]]
    with patch.object(flow.VLLMClient, "describe_image", side_effect=replies):
        if flow.main(args):
            raise RuntimeError("模拟审核未完成")
    args.action = "finalize"
    return args


class VisualTest(unittest.TestCase):
    def test_human_overrides_model(self):
        from studio import Studio
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            args = fixture(base)
            out = base / "run"
            rows = list(flow.rows(out/"results.jsonl"))
            review = ve.Review(base/"dataset", rows, out/"visual", json.loads((out/"inputs.json").read_bytes()))
            studio = Studio(review)
            def call(op, **kwargs):
                return studio.handle("/review", dict(op=op, layer="bbox", **kwargs))
            items = call("list")["items"]
            call("save", items=items, revision=0, status="page", outcomes=["remove","keep","remove"])
            call("finish", revision=1)
            flow.main(args)
            self.assertEqual(json.loads((out/"copy/removed.json").read_bytes()),
                             sorted([rows[0]["id"], rows[2]["id"]]))
            self.assertEqual(len(json.loads((out/"copy/jsons-bbox/road.json").read_bytes())["shapes"]), 2)

    def test_studio_roundtrip(self):
        from studio import Studio
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            args = fixture(base)
            out = base / "run"
            def reopen():
                return Studio(ve.Review(base/"dataset", list(flow.rows(out/"results.jsonl")),
                                        out/"visual", json.loads((out/"inputs.json").read_bytes())))
            studio = reopen()
            def call(op, **kwargs):
                return studio.handle("/review", dict(op=op, layer="bbox", **kwargs))
            items = call("list")["items"]
            self.assertEqual([x["decision"] for x in items], ["keep","reject","unsure"])
            self.assertEqual(len(call("thumb", items=items, revision=0)), 3)
            with self.assertRaises(ValueError):
                call("save", items=items, revision=0, status="page", outcomes=["keep","remove","invalid"])
            self.assertFalse((out/"visual/human.json").exists())
            call("save", items=items[:2], revision=0, status="page", outcomes=["keep","remove"])
            with self.assertRaises(ValueError):
                call("finish", revision=1)
            studio = reopen()
            with self.assertRaises(ValueError):
                call("save", items=items, revision=0, status="keep")
            form = dict(op="load", name="images/road.png", layer="bbox")
            loaded = studio.handle("/edit", form)
            self.assertEqual(len(loaded["shapes"]), 3)
            loaded["shapes"][2]["points"] = [[530,130],[745,410]]
            write = dict(form, op="write", shapes=loaded["shapes"], rev=loaded["rev"])
            studio.handle("/edit", write)
            with self.assertRaises(ValueError):
                studio.handle("/edit", write)
            studio = reopen()
            self.assertEqual(call("list")["items"][2]["box"], [530,130,745,410])
            call("finish", revision=2)
            with self.assertRaises(ValueError):
                call("save", items=call("list")["items"], revision=3, status="pending")
            flow.main(args)
            shapes = json.loads((out/"copy/jsons-bbox/road.json").read_bytes())["shapes"]
            self.assertEqual([x["description"] for x in shapes], ["pseudo","pseudo","gold"])
            self.assertEqual(shapes[1]["points"], [[530,130],[745,410]])

    def test_report_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            args = fixture(base)
            args.action = "visual"
            (base/"run/review.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "清洗报告"):
                flow.main(args)

    def test_standalone(self):
        (ROOT / ".tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp") as tmp:
            base = Path(tmp)
            root = base / "data"
            (root / "images").mkdir(parents=True)
            self.assertEqual(list(ve.dataset_rows(root)), [])
            with self.assertRaises(ValueError):
                ve.Review(root, [], base/"out", {})
            (root / "jsons-bbox").mkdir()
            Image.new("RGB", (16, 16)).save(root/"images/a.png")
            shape = dict(label="test", shape_type="rectangle", points=[[9,9],[1,2]])
            (root/"jsons-bbox/a.json").write_text(json.dumps(dict(shapes=[shape])))
            rows = list(ve.dataset_rows(root))
            self.assertEqual(rows[0]["xyxy"], [1,2,9,9])
            with self.assertRaises(ValueError):
                ve.Review(root, rows, root/"out", {})
            review = ve.Review(root, rows, base/"out", {})
            review.submit("/choice", dict(id=rows[0]["id"], action="keep", revision=0))
            with self.assertRaises(ValueError):
                ve.Review(root, rows, base/"out", {"changed": True})

    def test_review(self):
        (ROOT / ".tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp") as tmp:
            base = Path(tmp)
            args = fixture(base)
            out = base/"run"
            original = base/"dataset/jsons-bbox/road.json"
            before = original.read_bytes()
            rows = list(flow.rows(out/"results.jsonl"))
            ids = [r["id"] for r in rows]

            def reopen():
                return ve.Review(base/"dataset", rows, out/"visual", json.loads((out/"inputs.json").read_bytes()))

            session = reopen()
            with self.assertRaises(ValueError):
                flow.main(args)
            for key in (ids[0], ids[2]):
                with self.assertRaises(ValueError):
                    session.submit("/choice", dict(id=key, action="invalid", revision=0))
            with self.assertRaises(ValueError):
                session.submit("/finish", dict(revision=0))
            session.submit("/choice", dict(id=ids[0], action="keep", revision=0))
            session = reopen()
            with self.assertRaises(ValueError):
                session.submit("/choice", dict(id=ids[1], action="remove", revision=0))
            session.submit("/choice", dict(id=ids[1], action="remove", revision=1))
            with self.assertRaises(ValueError):
                session.submit("/choice", dict(id=ids[2], action="revise", xyxy=[1,1,900,2], revision=2))
            session.submit("/choice", dict(id=ids[2], action="revise", xyxy=[530,130,745,410], revision=2))
            session.submit("/finish", dict(revision=3))
            with self.assertRaises(ValueError):
                session.submit("/choice", dict(id=ids[1], action="keep", revision=4))
            flow.main(args)
            shapes = json.loads((out/"copy/jsons-bbox/road.json").read_bytes())["shapes"]
            self.assertEqual(len(shapes), 3)
            self.assertEqual(shapes[-1], json.loads(before)["shapes"][-1])
            self.assertTrue(shapes[0]["flags"]["human_class_confirmed"])
            self.assertTrue(shapes[1]["flags"]["human_revised"])
            self.assertEqual(shapes[1]["points"], [[530,130],[745,410]])
            self.assertEqual(json.loads((out/"copy/removed.json").read_bytes()), [ids[1]])
            self.assertEqual(original.read_bytes(), before)
            with self.assertRaises(ValueError):
                flow.main(args)

class MetricsTest(unittest.TestCase):
    def test_local_metrics(self):
        from http.client import HTTPConnection
        from threading import Thread

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "检测 结果.json"
            original = b'{"B":{"P":0.75,"R":0}}'
            path.write_bytes(original)
            with ve.metrics_server([path]) as http:
                worker = Thread(target=http.serve_forever, args=(0.02,), daemon=True)
                worker.start()
                client = HTTPConnection("127.0.0.1", http.server_port, timeout=3)
                try:
                    for route in ("/", "/charts.js", "/viewer.js", "/web/theme.css", "/charts.css", "/reports.json"):
                        client.request("GET", route)
                        response = client.getresponse()
                        self.assertEqual(response.status, 200)
                        body = response.read()
                        self.assertTrue(body)
                    self.assertEqual(json.loads(body), {"demo": False, "files": [[path.name, json.loads(original)]]})
                    for method, route, status in [("GET", "/../visual_engine.py", 404), ("POST", "/", 501)]:
                        client.request(method, route)
                        self.assertEqual(client.getresponse().status, status)
                finally:
                    client.close()
                    http.shutdown()
                    worker.join()
            self.assertEqual(path.read_bytes(), original)
            path.write_text("NaN")
            with self.assertRaises(ValueError):
                ve.metrics_server([path])

    @unittest.skipUnless(shutil.which("node"), "需要 Node.js 验证图表计算")
    def test_metric_calculations(self):
        import subprocess
        subprocess.run(["node", str(ROOT / "tests/visual_metrics.cjs")], check=True)
