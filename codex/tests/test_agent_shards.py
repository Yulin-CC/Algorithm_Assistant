"""
# @Author: Yullin
# @Date: 2026-12-22
# @Description: 以隔离合成框验证分片、双审、重试和保护边界。
# @Command: py -3 -m unittest tests.test_agent_shards
"""
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / ".agents/capabilities/management/agent_dispatch/shards.py"
SPEC = importlib.util.spec_from_file_location("agent_shards", SCRIPT)
shards = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(shards)


class ShardTest(unittest.TestCase):
    def setUp(self):
        (ROOT / ".tmp").mkdir(exist_ok=True)
        directory = tempfile.TemporaryDirectory(dir=ROOT / ".tmp")
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name)
        self.data = self.path / "样例 数据"
        (self.data / "images").mkdir(parents=True)
        (self.data / "jsons-bbox").mkdir()
        self.listing = self.path / "train.txt"
        self.listing.write_text("images/a.png\nimages/b.png", encoding="utf8")
        for name in "ab":
            (self.data / f"images/{name}.png").write_bytes(b"placeholder")
            shape = dict(label="car", points=[[0, 1], [2, 3]], description="pseudo", shape_type="rectangle")
            boxes = [shape, dict(shape, description="gold"), dict(shape, flags={"human_class_confirmed": True}),
                     shape, shape]
            (self.data / f"jsons-bbox/{name}.json").write_text(json.dumps(dict(shapes=boxes)), encoding="utf8")
        self.batch = shards.plan(self.data, self.listing, 2)
        self.ids = [row["id"] for part in self.batch["shards"] for row in part]

    def review(self, name, decisions, keys=None):
        rows = [dict(id=k, decision=d) for k, d in zip(keys or self.ids, decisions)]
        path = self.path / f"{name}.json"
        path.write_text(json.dumps(dict(snapshot=self.batch["snapshot"], reviewer=name, rows=rows)), encoding="utf8")
        return path

    def cli(self, *args):
        return subprocess.run([sys.executable, "-B", str(SCRIPT), str(self.data), "--list", str(self.listing),
                               "--parts", "2", *args], capture_output=True)

    def test_stable_and_protected(self):
        self.assertEqual(len(set(self.ids)), 6)
        self.assertEqual(self.batch["protected"], 4)
        for part in self.batch["shards"]:
            self.assertEqual(len(part), 3)
            self.assertTrue(all(row["index"] not in (1, 2) for row in part))
        self.listing.write_text("images/b.png\nimages/a.png", encoding="utf8")
        self.assertEqual(shards.plan(self.data, self.listing, 2), self.batch)

    def test_routing(self):
        a = self.review("A", ["keep", "reject", "keep", "unsure", "failed", "reject"])
        b = self.review("B", ["keep", "reject", "reject", "keep", "keep"])
        report = shards.reconcile(self.batch, [a, b])
        self.assertEqual(report["agreement"], 2 / 3)
        self.assertEqual(report["keep"], self.ids[:1])
        self.assertEqual([row["decision"] for row in report["visual_rows"]], ["reject", "unsure", "unsure"])
        self.assertEqual([row["pending"] for row in report["retry"]], [{"a": "failed"}, {"b": "missing"}])
        self.assertEqual(self.cli("--reviews", a, b).returncode, 1)
        extra = []
        for name, index in (("A", 4), ("B", 5)):
            path = self.path / f"retry-{name}.json"
            rows = [dict(id=self.ids[index], decision="keep")]
            path.write_text(json.dumps(dict(reviewer=name, snapshot=self.batch["snapshot"], rows=rows)), encoding="utf8")
            extra.append(path)
        resumed = shards.reconcile(self.batch, [a, b, *extra])
        self.assertFalse(resumed["retry"])
        self.assertEqual(len(resumed["visual_rows"]), 4)

    def test_invalid_results(self):
        a = self.review("A", [])
        b = self.review("B", [])
        self.assertIsNone(shards.reconcile(self.batch, [a, b])["agreement"])
        for bad in ([a, a], [a, self.review("C", ["keep"], ["unknown"])],
                    [a, self.review("D", ["keep", "keep"], self.ids[:1] * 2)],
                    [a, self.review("E", ["remove"])]):
            with self.assertRaises(ValueError):
                shards.reconcile(self.batch, bad)
        (self.data / "images/a.png").write_bytes(b"changed")
        self.assertEqual(self.cli("--reviews", a, b).returncode, 2)

    def test_cli_safety(self):
        self.assertEqual(self.cli("--help").returncode, 0)
        output = self.path / "清单.json"
        self.assertEqual(self.cli("--output", output).returncode, 0)
        self.assertEqual(self.cli("--output", output).returncode, 2)
        self.assertEqual(json.loads(output.read_text(encoding="utf8")), self.batch)
        self.assertEqual(self.cli("--output", self.data / "bad.json").returncode, 2)
        a, b = [self.review(name, ["keep"] * 6) for name in ("A", "B")]
        self.assertEqual(self.cli("--reviews", a, b).returncode, 0)
        for text in ("", "images/a.png\nimages/a.png"):
            self.listing.write_text(text, encoding="utf8")
            self.assertEqual(self.cli().returncode, 2)
