"""
# @Author: Yullin
# @Date: 2026-12-22
# @Description: 隔离验证只读交接、冲突和复核证据。
# @Command: py -3 -m unittest tests.test_agent_handoff
"""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / ".agents/capabilities/management/agent_dispatch/handoff.py"


def task(key, **kwargs):
    return {"id": key, "owner": "worker", "output": key + ".txt",
            "depends": [], "resources": [], "state": "stopped", **kwargs}


class HandoffTests(unittest.TestCase):
    def setUp(self):
        temp = ROOT / ".tmp"
        temp.mkdir(exist_ok=True)
        folder = tempfile.TemporaryDirectory(prefix="交接 ", dir=temp)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def run_cli(self, rows, code=1):
        result = subprocess.run([sys.executable, "-X", "utf8", str(CLI), "--root", str(self.root), "-"],
                                input=json.dumps(rows), encoding="utf8", capture_output=True, timeout=15)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return json.loads(result.stderr if code == 2 else result.stdout)

    def test_recovery(self):
        a, b = task("甲"), task("乙", depends=["甲"])
        report = self.run_cli([b, a])
        self.assertEqual(report["counts"], {"ready": 1, "wait": 1})
        self.assertEqual(report, self.run_cli([b, a]))
        self.assertFalse(list(self.root.iterdir()))
        path = self.root / "甲.txt"
        path.write_bytes(b"ok")
        sha = hashlib.sha256(b"ok").hexdigest()
        a["review"] = {"reviewer": "Worker", "evidence": "核对原始输入", "passed": True, "sha256": sha}
        self.assertEqual(self.run_cli([b, a])["tasks"]["甲"]["action"], "review")
        a["review"]["reviewer"] = "independent"
        self.assertEqual(self.run_cli([b, a])["tasks"]["乙"]["action"], "ready")
        (self.root / "乙.txt").write_bytes(b"ok")
        b["review"] = dict(a["review"], inputs={"甲": sha})
        self.assertEqual(self.run_cli([b, a], 0)["counts"], {"accepted": 2})
        path.write_bytes(b"changed")
        self.assertEqual(self.run_cli([b, a])["counts"], {"review": 1, "wait": 1})
        a["review"]["sha256"] = hashlib.sha256(b"changed").hexdigest()
        self.assertEqual(self.run_cli([b, a])["tasks"]["乙"]["action"], "review")
        self.assertEqual(path.read_bytes(), b"changed")

    def test_resources(self):
        rows = [task("a", resources=["GPU0"]), task("b", resources=["gpu0"]), task("c")]
        self.assertEqual(self.run_cli(rows)["counts"], {"ready": 2, "wait": 1})
        rows[1]["state"] = "running"
        self.assertEqual(self.run_cli(rows)["counts"], {"monitor": 1, "ready": 1, "wait": 1})
        del rows[1]["state"]
        self.assertEqual(self.run_cli(rows)["counts"], {"hold": 1, "ready": 1, "wait": 1})
        rows[0]["state"] = "running"
        self.assertEqual(self.run_cli(rows)["counts"], {"hold": 2, "ready": 1})

    def test_invalid(self):
        for rows in ([], [task("a"), task("a")], [task("a", output="../逃逸")],
                     [task("a", output="C:/tmp")], [task("a"), task("b", output="A.txt/one")],
                     [task("a", depends=["z"])], [task("a", depends=["b"]), task("b", depends=["a"])]):
            with self.subTest(rows=rows):
                self.assertIn("error", self.run_cli(rows, 2))

    def test_help(self):
        result = subprocess.run([sys.executable, "-X", "utf8", str(CLI), "--help"],
                                capture_output=True, encoding="utf8", timeout=15)
        self.assertEqual(result.returncode, 0)
        self.assertIn("--root", result.stdout)
