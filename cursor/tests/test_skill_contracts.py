"""
# @Author: Yullin
# @Date: 2026-12-15
# @Description: 核对决策技能路由、规范快照、建槽约束与伪框筛选
# @Command: py -3 -m unittest discover -s tests
"""
import json
import re
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".cursor" / "skills"
ROUTES = ROOT / ".cursor" / "rules" / "algorithm-assistant.mdc"


def skill(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


class SkillContracts(unittest.TestCase):
    def test_routes_and_references(self):
        routes = ROUTES.read_text(encoding="utf-8")
        for folder in SKILLS.iterdir():
            if not folder.is_dir() or folder.name == "tool-remote_link":
                continue
            with self.subTest(name=folder.name):
                self.assertIn("| " + folder.name + " |", routes)
                body = skill(folder.name)
                self.assertIn("name: " + folder.name + "\n", body)
                self.assertNotIn("```", body)
                self.assertRegex(body, r"\]\([^)]*\.md\)")
                for link in re.findall(r"\]\(([^)#]+\.md)\)", body):
                    self.assertTrue((folder / link).resolve().is_file(), link)

    def test_header(self):
        self.assertIn(".cursor/standards/python/script.md", self.alias("standard-create_script"))
        body = (ROOT / ".cursor/standards/python/script.md").read_text(encoding="utf-8")
        block = body.split('"""')[1]
        fields = [line.strip().split(":")[0] for line in block.strip().splitlines()]
        self.assertEqual(fields, ["# @Author", "# @Date", "# @Description", "# @Command"])
        self.assertIn("# @Author: Yullin", block)
        self.assertIn("修改已有脚本", body)

    def test_demo_baseline(self):
        self.assertIn(".cursor/standards/project/agent-demo.md", self.alias("standard-project_agentdemo"))
        demo = (ROOT / ".cursor/standards/project/agent-demo.md").read_text(encoding="utf-8")
        self.assertIn("(git.md)", demo)
        self.assertIn(".cursor/standards/project/git.md", self.alias("standard-git_repo"))
        self.assertIn("至少一次提交", demo)
        self.assertIn("建槽不启动训练", demo)

    def test_indexes_and_links(self):
        for folder in (".cursor/standards", "engine/workflows"):
            base = ROOT / folder
            index = (base / "README.md").read_text(encoding="utf-8")
            for path in base.rglob("*.md"):
                if path.name == "WORKFLOW.md":
                    self.assertRegex(path.parent.name, r"^(annotation|dataset|experiment)-[a-z_]+$")
                    self.assertEqual(path.parent.parent, base)
                if path.name not in ("README.md", "DETAILS.md"):
                    self.assertIn(path.relative_to(base).as_posix(), index)
                content = path.read_text(encoding="utf-8")
                for link in re.findall(r"\]\(([^)#]+\.md)\)", content):
                    self.assertTrue((path.parent / link).is_file(), (path, link))

    def alias(self, name):
        lines = ROUTES.read_text(encoding="utf-8").splitlines()
        matches = [line for line in lines if line.startswith("| ") and line.split("|")[2].strip() == name]
        self.assertEqual(len(matches), 1, name)
        return matches[0]

    def test_routes_by_intent(self):
        for name, target in [
            ("vision-annotation", "engine/workflows/annotation-pseudo_label_verify/WORKFLOW.md"),
            ("tool-annotation", "engine/workflows/annotation-box_relabel/WORKFLOW.md"),
            ("agent-pyramidlabel", "engine/workflows/annotation-pyramid_label/WORKFLOW.md"),
            ("standard-dataset_merge", "engine/workflows/dataset-merge/WORKFLOW.md"),
            ("standard-project_agentdemo", ".cursor/capabilities/engineering/setup_demo/CAPABILITY.md"),
            ("agent-auto_demo", "engine/workflows/experiment-train_eval_infer/WORKFLOW.md"),
            ("agent-sync", ".cursor/capabilities/management/assistant_sync/CAPABILITY.md"),
        ]:
            route = skill(name) if name.startswith("vision-") else self.alias(name)
            self.assertIn(target, route)
        self.assertNotIn("box_relabel/", self.alias("agent-pyramidlabel"))
        self.assertNotIn("train_eval_infer/", self.alias("standard-project_agentdemo"))

    def test_direct_routes(self):
        routes = ROUTES.read_text(encoding="utf-8")
        for line in routes.splitlines():
            parts = line.split("|")
            if not line.startswith("| ") or len(parts) != 5:
                continue
            name = parts[2].strip()
            if name in {"Cursor 旧名", "—", "技能"}:
                continue
            if name.startswith("vision-") or name == "tool-remote_link":
                self.assertTrue((SKILLS / name / "SKILL.md").is_file(), name)
                continue
            self.assertFalse((SKILLS / name).exists(), name)
            self.assertRegex(line, r"\]\((\.cursor/standards|\.cursor/capabilities|engine/tools|engine/workflows)/")
        for link in re.findall(r"\]\(([^)#]+\.md)\)", routes):
            self.assertTrue((ROOT / link).is_file(), link)

    def test_standards_are_local(self):
        base = ROOT / ".cursor/standards"
        self.assertRegex((base / "README.md").read_text(encoding="utf8"), r"快照版本 `3\.0\.0`")
        for path in base.rglob("*.md"):
            for link in re.findall(r"\]\(([^)#]+\.md)\)", path.read_text(encoding="utf8")):
                target = (path.parent / link).resolve()
                self.assertTrue(target.is_relative_to(base.resolve()) and target.is_file(), link)

    def test_remote_helper_stays(self):
        self.assertTrue((SKILLS / "tool-remote_link" / "util" / "rssh.ps1").is_file())

    def test_select_pseudo_help_and_sample(self):
        import importlib.util
        script = ROOT / "engine/tools/1-DataEngine/0-Data-Organize/util/select_pseudo.py"
        spec = importlib.util.spec_from_file_location("select_pseudo", script)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "data"
            images = root / "2024" / "images"
            jsons = root / "2024" / "jsons-bbox"
            images.mkdir(parents=True)
            jsons.mkdir()
            (images / "a.jpg").write_bytes(b"x")
            doc = {
                "shapes": [
                    {"label": "gold", "shape_type": "rectangle", "points": [[1, 1], [3, 3]]},
                    {"label": "car", "description": "pseudo", "shape_type": "rectangle", "points": [[10, 10], [20, 20]]},
                ]
            }
            (jsons / "a.json").write_text(json.dumps(doc), encoding="utf8")
            listing = root / "list.txt"
            listing.write_text("2024/images/a.jpg\n2024/images/a.jpg\nmissing.jpg\n", encoding="utf8")
            out = Path(tmp) / "run"
            code = mod.main(Namespace(dataset=root, list=listing, output=out))
            self.assertEqual(code, 1)
            rows = [json.loads(line) for line in (out / "candidates.jsonl").read_text(encoding="utf8").splitlines()]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["label"], "car")
            summary = json.loads((out / "summary.json").read_text(encoding="utf8"))
            self.assertEqual(summary["protected"], 1)
            issues = [json.loads(line) for line in (out / "issues.jsonl").read_text(encoding="utf8").splitlines()]
            self.assertTrue(any(item.get("error") == "duplicate" for item in issues))
            self.assertTrue(any("missing.jpg" in item.get("image", "") for item in issues))
            with self.assertRaises(FileExistsError):
                mod.main(Namespace(dataset=root, list=listing, output=out))


if __name__ == "__main__":
    unittest.main()
