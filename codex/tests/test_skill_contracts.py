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
        body = skill("standard-create-script")
        block = body.split(chr(34) * 3)[1]
        fields = [line.strip().split(":")[0] for line in block.strip().splitlines()]
        self.assertEqual(fields, ["# @Author", "# @Date", "# @Description", "# @Command"])
        self.assertIn("# @Author: Yullin", block)
        self.assertIn("修改已有脚本", body)

    def test_demo_baseline(self):
        demo = skill("standard-project-agentdemo")
        self.assertIn("standard-git-repo", demo)
        self.assertIn("至少一次提交", demo)
        self.assertIn("建槽不启动训练", demo)
