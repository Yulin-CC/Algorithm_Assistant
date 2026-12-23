"""
# @Author: Yullin
# @Date: 2026-12-14
# @Description: 核对项目技能路由、脚本模板与建槽要求
# @Command: py -3 -m unittest discover -s tests
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents" / "skills"


def skill(name):
    return (SKILLS / name / "SKILL.md").read_text(encoding="utf-8")


class SkillContracts(unittest.TestCase):
    def test_native_dispatch(self):
        routes = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        card = ROOT / ".agents/capabilities/management/agent_dispatch/CAPABILITY.md"
        self.assertIn(card.relative_to(ROOT).as_posix(), routes)
        self.assertIn("cursor_dispatch/CAPABILITY.md", routes)
        body = card.read_text(encoding="utf-8")
        for role in ("explorer", "worker", "vision_reviewer"):
            self.assertIn(role, body)

    def test_native_agent_config(self):
        try:
            import tomllib
        except ImportError:
            self.skipTest("TOML 校验需要 Python 3.11+")
        base = ROOT / ".codex"
        config = tomllib.loads((base / "config.toml").read_text(encoding="utf-8"))
        self.assertEqual(config["agents"], {"max_depth": 1, "max_threads": 4})
        path = base / "agents/vision_reviewer.toml"
        agent = tomllib.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(agent["name"], path.stem)
        self.assertNotIn("sandbox_mode", agent)
        self.assertIn("只读", agent["developer_instructions"])
        self.assertTrue(agent["description"].strip())
        self.assertIn("agent_dispatch/CAPABILITY.md", agent["developer_instructions"])

    def test_routes_and_references(self):
        routes = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for folder in SKILLS.iterdir():
            if not folder.is_dir():
                continue
            with self.subTest(name=folder.name):
                self.assertIn("| " + folder.name + " |", routes)
                body = skill(folder.name)
                self.assertIn("name: " + folder.name + chr(10), body)
                for link in re.findall(r"[(](references/[^)]+)[)]", body):
                    self.assertTrue((folder / link).is_file(), link)

    def test_header(self):
        self.assertIn(".agents/standards/python/script.md", self.alias("standard-create-script"))
        body = (ROOT / ".agents/standards/python/script.md").read_text(encoding="utf-8")
        block = body.split(chr(34) * 3)[1]
        fields = [line.strip().split(":")[0] for line in block.strip().splitlines()]
        self.assertEqual(fields, ["# @Author", "# @Date", "# @Description", "# @Command"])
        self.assertIn("# @Author: Yullin", block)
        self.assertIn("修改已有脚本", body)

    def test_demo_baseline(self):
        self.assertIn(".agents/standards/project/agent-demo.md", self.alias("standard-project-agentdemo"))
        demo = (ROOT / ".agents/standards/project/agent-demo.md").read_text(encoding="utf-8")
        self.assertIn("(git.md)", demo)
        self.assertIn(".agents/standards/project/git.md", self.alias("standard-git-repo"))
        self.assertIn("至少一次提交", demo)
        self.assertIn("建槽不启动训练", demo)


    def test_architecture(self):
        for folder in (".agents/standards", "engine/workflows", ".agents", ".agents/capabilities"):
            base = ROOT / folder
            index = (base / "README.md").read_text(encoding="utf-8")
            for path in base.rglob("*.md"):
                if path.name in {"README.md", "SKILL.md", "DETAILS.md"}:
                    pass
                elif folder == ".agents" and "standards" in path.parts:
                    self.assertIn("standards/README.md", index)
                elif folder == ".agents" and "capabilities" in path.parts:
                    self.assertIn("capabilities/README.md", index)
                else:
                    self.assertIn(path.relative_to(base).as_posix(), index)
                content = path.read_text(encoding="utf-8")
                for link in re.findall(r"\]\(([^)#]+\.md)\)", content):
                    self.assertTrue((path.parent / link).is_file(), (path, link))
                if path.name == "SKILL.md":
                    self.assertNotIn("```", content)
                    self.assertRegex(content, r"\]\([^)]*\.md\)")

    def alias(self, name):
        lines = (ROOT / "AGENTS.md").read_text(encoding="utf-8").splitlines()
        matches = [line for line in lines if line.startswith("| ") and line.split("|")[2].strip() == name]
        self.assertEqual(len(matches), 1, name)
        return matches[0]

    def test_routes_by_intent(self):
        for name, target in [
            ("vision-data", "engine/workflows/organize-merge/WORKFLOW.md"),
            ("standard-dataset-merge", "engine/workflows/organize-merge/WORKFLOW.md"),
            ("standard-project-agentdemo", ".agents/capabilities/engineering/setup_demo/CAPABILITY.md"),
            ("agent-sync", ".agents/capabilities/management/assistant_sync/CAPABILITY.md"),
        ]:
            route = skill(name) if name.startswith("vision-") else self.alias(name)
            self.assertIn(target, route)

    def test_direct_routes(self):
        routes = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for line in routes.splitlines():
            if not line.startswith("| ") or len(line.split("|")) != 6:
                continue
            name = line.split("|")[2].strip()
            if name in {"Codex 旧名", "—"}:
                continue
            self.assertFalse((SKILLS / name).exists(), name)
            self.assertRegex(line, r"\]\((\.agents/standards|engine/workflows|engine/tools|\.agents/capabilities)/")
        for link in re.findall(r"\]\(([^)#]+\.md)\)", routes):
            self.assertTrue((ROOT / link).is_file(), link)


    def test_standards_are_local(self):
        base = ROOT / ".agents/standards"
        self.assertRegex((base / "README.md").read_text(encoding="utf8"), r"快照版本 `\d+\.\d+\.\d+`")
        for path in base.rglob("*.md"):
            for link in re.findall(r"\]\(([^)#]+\.md)\)", path.read_text(encoding="utf8")):
                target = (path.parent / link).resolve()
                self.assertTrue(target.is_relative_to(base.resolve()) and target.is_file(), link)
