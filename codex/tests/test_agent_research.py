"""
# @Author: Yullin
# @Date: 2026-12-22
# @Description: 校验独立评审及检测计数对照
# @Command: py -3 -m unittest discover -s tests
"""
import json
import runpy
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1] / ".agents/capabilities/management/agent_dispatch"
API = runpy.run_path(str(ROOT / "research.py"))


class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.plan = API["read"](ROOT / "research.example.json")
        self.rows = API["matrix"](self.plan)
        self.results = {name: dict(config=row.copy(), status="complete", source=name,
                                   tp=8, fp=2, fn=2) for name, row in self.rows.items()}

    def test_matrix_cli(self):
        for _ in range(2):
            report = subprocess.check_output([sys.executable, "-X", "utf8", ROOT / "research.py",
                                              ROOT / "research.example.json"])
            self.assertEqual(json.loads(report)["matrix"], self.rows)
        for row in list(self.rows.values())[1:]:
            self.assertEqual(sum(v != self.rows["baseline"][k] for k, v in row.items()), 1)

    def test_invalid_proposals(self):
        first = self.plan["proposals"][0]
        for change in (dict(author=first["reviewer"]), dict(value=None),
                       dict(id="baseline"), dict(factor="split"), dict(objection="")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                API["matrix"]({**self.plan, "proposals": [{**first, **change}, self.plan["proposals"][1]]})
        with self.assertRaises(ValueError):
            API["matrix"]({})

    def test_compare(self):
        self.results["crop"].update(tp=9, fp=3, fn=1)
        self.results["sample"].update(tp=0, fp=0, fn=10)
        report = API["compare"](self.rows, self.results)
        self.assertEqual(report["crop"]["delta_pp"]["R"], 10)
        self.assertEqual(report["crop"]["delta_pp"]["P"], -5)
        self.assertIsNone(report["sample"]["delta_pp"]["P"])

    def test_paired(self):
        runs = API["paired"](self.plan, None)["runs"]
        data = {k: {name: dict(self.results[name], config=row) for name, row in rows.items()}
                for k, rows in runs.items()}
        data["17"]["crop"].update(tp=5, fn=5)
        summary = API["paired"](self.plan, data)["paired_delta_pp"]
        self.assertEqual(summary["crop"]["R"]["mean"], -10)
        self.assertGreater(summary["crop"]["R"]["std"], 0)
        del data["27"]
        with self.assertRaises(ValueError):
            API["paired"](self.plan, data)

    def test_block_mismatch(self):
        row = self.results["crop"]
        for change in (dict(config={**row["config"], "iou": 0.123}), dict(status="partial"),
                       dict(fn=1), dict(tp=True), dict(fp=-1), dict(fn=0, tp=0)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                API["compare"](self.rows, {**self.results, "crop": {**row, **change}})
        with self.assertRaises(ValueError):
            API["compare"](self.rows, {})
