"""
# @Author: Yullin
# @Date: 2026-12-15
# @Description: 验证操作卡路由和伪标签筛选边界。
# @Command: py -3 -m unittest discover -s tests
"""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODE = ROOT / "engine/tools/1-DataEngine/0-Data-Organize/util/select_pseudo.py"


class WorkflowTests(unittest.TestCase):
    def test_links(self):
        base = ROOT / "engine/workflows"
        index = base / "README.md"
        for card in base.glob("*/WORKFLOW.md"):
            self.assertIn(card.relative_to(base).as_posix(), index.read_text(encoding="utf8"))
        for file in [*base.rglob("*.md"), *(ROOT / ".agents/skills").glob("*/SKILL.md")]:
            for path in re.findall(r"\]\(([^)#]+)\)", file.read_text(encoding="utf8")):
                if not path.startswith("http"):
                    self.assertTrue((file.parent / path).exists(), path)

    def test_selector(self):
        (ROOT / ".tmp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=ROOT / ".tmp") as temp:
            data = Path(temp) / "中文 样本"
            images = data / "2026/images"
            labels = data / "2026/jsons-bbox"
            for folder in (images, labels):
                folder.mkdir(parents=True)
            for name in "abc":
                (images / (name + ".jpg")).touch()
            gold = [{"description": ""}, {}, {"description": "Pseudo"}]
            target = dict(label="person", description="pseudo", shape_type="rectangle", points=[[3, 4], [1, 2]])
            for name, shapes in [("a", gold + [target]), ("b", gold)]:
                (labels / (name + ".json")).write_text(json.dumps(dict(shapes=shapes)))
            listing = data / "train.txt"

            def run(names, output, code):
                listing.write_text("".join(f"./2026/images/{n}.jpg\n" for n in names))
                out = Path(temp) / output
                result = subprocess.run([sys.executable, NODE, "--dataset", data, "--list", listing,
                                         "--output", out], capture_output=True)
                self.assertEqual(result.returncode, code, result.stderr)
                return out

            out = run("ab", "ok", 0)
            self.assertEqual(json.loads((out / "candidates.jsonl").read_bytes())["index"], 3)
            self.assertEqual(json.loads((out / "summary.json").read_bytes())["protected"], 6)
            run("a", "ok", 1)
            run("", "empty", 1)
            out = run("aacc", "bad", 1)
            stats = json.loads((out / "summary.json").read_bytes())
            self.assertEqual((stats["failed"], stats["skipped"], stats["candidates"]), (1, 2, 1))


    def test_knowledge_boundaries(self):
        base = ROOT / ".agents/capabilities"
        self.assertEqual(len(list(base.glob("*/*/CAPABILITY.md"))), 11)
        cards = ROOT / "engine/workflows"
        self.assertFalse(list(cards.glob("*/*/WORKFLOW.md")))
        self.assertEqual({p.parent.name for p in cards.glob("*/WORKFLOW.md")}, {"organize-merge", "clean-class"})
        for path in cards.glob("*/WORKFLOW.md"):
            self.assertRegex(path.parent.name, r"^(organize|annotate|clean)-[a-z_]+$")
            if "DETAILS.md" in path.read_text(encoding="utf8"):
                self.assertTrue(path.with_name("DETAILS.md").is_file(), path)
        for folder in ("1-DataEngine", "0-General/0-SmartImage"):
            guide = ROOT / "engine/tools" / folder / "GUIDE.md"
            for target in re.findall(r"\]\(([^)#]+)\)", guide.read_text(encoding="utf8")):
                self.assertTrue((guide.parent / target).is_file(), target)

    def test_environment_manual(self):
        base = ROOT / ".agents/capabilities/infrastructure"
        body = (base / "build_env/CAPABILITY.md").read_text(encoding="utf8")
        for fragment in ("NEED_TORCH", "PKGS", "nvidia-smi -L", "uv venv", "uv pip install --python",
                         "whl/cpu", "conda run", "python -m venv", "torch.cuda.is_available()",
                         "不要擅自改 CPU", "用户明确同意", "禁止 `uv cache clean`", "Scripts/python.exe", "bin/python"):
            self.assertIn(fragment, body)
        script = (base / "remote_transfer/util/rssh.ps1").read_text(encoding="utf-8-sig")
        self.assertNotIn("Stop-Process", script)
        self.assertIn("Mandatory=$true", script)
