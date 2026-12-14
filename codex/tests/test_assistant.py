import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import assistant
from engine.server.util import local_env

ROOT = assistant.ROOT


class Workspace(unittest.TestCase):
    def setUp(self):
        (ROOT / ".tmp").mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=ROOT / ".tmp")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        override = patch.object(assistant, "ROOT", self.root)
        override.start()
        self.addCleanup(override.stop)
        for folder in ("images", "labels", "workarea"):
            (self.root / folder).mkdir()

    def test_init_preserves_map(self):
        shutil.copy(ROOT / "workarea/example.json", self.root / "workarea")
        path = assistant.init()
        for folder in ('customer', '.tmp', 'workarea/runs'):
            self.assertTrue((self.root / folder).is_dir())
        path.write_text('{"preferences":{"lang":"zh"}}')
        self.assertEqual(json.loads(assistant.init().read_text())["preferences"]["lang"], "zh")
        self.assertEqual(Path(local_env.workspace_root()), ROOT)

    def test_map_migration_and_render(self):
        legacy = self.root / "workarea/local/map.json"
        legacy.parent.mkdir()
        legacy.write_text('{"preferences": {"lang":"zh"}}', encoding="utf8")
        path = assistant.init()
        self.assertEqual(path.parent.name, "env-local")
        self.assertEqual(path.read_bytes(), legacy.read_bytes())
        assistant.show_maps(True)
        page = path.with_name("README.md")
        self.assertIn("# local", page.read_text(encoding="utf8"))
        page.write_text("manual", encoding="utf8")
        with self.assertRaises(ValueError):
            assistant.show_maps(True)
        self.assertEqual(page.read_text(encoding="utf8"), "manual")

    def test_map_refresh(self):
        from engine.map_refresh import refresh
        path = self.root / "workarea/env-local/map.json"
        path.parent.mkdir()
        path.write_text(json.dumps(dict(data_roots=[str(self.root / "images")],
            scan_groups={"datasets":["."]}, datasets=[{"path":"old","note":"keep","sources":["manual"]}])))
        (self.root / "images/new").mkdir()
        refresh(self.root, "local")
        new, old = json.loads(path.read_text(encoding="utf8"))["datasets"]
        self.assertEqual(new["path"], "new")
        self.assertEqual(old["note"], "keep")
        self.assertEqual(old["status"], "未找到")
        with self.assertRaises(ValueError):
            refresh(self.root, "../local")

    def test_ticket(self):
        path = assistant.ticket("demo", "audit")
        self.assertEqual(path.parent, self.root / 'customer')
        self.assertTrue((path / "todo.md").is_file())
        with self.assertRaises(FileExistsError):
            assistant.ticket("demo", "new")
        with self.assertRaises(ValueError):
            assistant.ticket("../demo", "audit")

    def test_invalid_boxes(self):
        (self.root / "images/a.jpg").touch()
        (self.root / "labels/a.txt").write_text(
            "0 .5 .5 1 1\n0 .1 .2 .8 .1\n1 .5 .5 1 1\n0 nan .5 .1 .1\n0 1 2")
        result = assistant.audit(self.root, 1)
        self.assertEqual((result["issues"], result["boxes"]), (4, 1))

    def test_pairs(self):
        for name in ("images/a.jpg", "images/b.jpg", "labels/b.txt", "labels/c.txt"):
            (self.root / name).touch()
        result = assistant.audit(self.root)
        self.assertEqual((result["empty"], result["issues"]), (1, 2))

    def test_probe_scope(self):
        util = ROOT / "engine/server/util"
        config = self.root / "services.json"
        config.write_text(json.dumps({"services": [
            {"id": k, "base_url": "http://" + k + ".invalid/v1"} for k in ("one", "two")]}))
        with patch.object(sys, "path", [str(util), *sys.path]), patch.dict(
            sys.modules, {"local_env": local_env}
        ), patch.object(local_env, "load_env_files"):
            import probe
            import servers_io
        with patch.object(servers_io, "SERVERS_PATH", str(config)), \
             patch.object(sys, "argv", ["probe", "--service", "two"]), \
             patch.object(probe, "probe_base_url", return_value=True) as check, \
             patch.object(probe, "probe_ultralytics_vlm") as other, \
             patch.object(probe, "probe_hostport") as sam:
            self.assertEqual(probe.main(), 0)
            check.assert_called_once_with("http://two.invalid/v1")
            other.assert_not_called()
            sam.assert_not_called()

    @unittest.skipUnless(importlib.util.find_spec("yaml") and importlib.util.find_spec("tqdm"), "optional conversion dependencies")
    def test_labelme_to_yolo(self):
        script = ROOT / "engine/tools/1-DataEngine/0-Data-Organize/util/convert_json2txt.py"
        folder = self.root / "jsons"
        folder.mkdir()
        (self.root / "images/a.png").touch()
        (self.root / "classes.yaml").write_text("names: [car]")
        (folder / "a.json").write_text(json.dumps(dict(imageWidth=100, imageHeight=80,
            shapes=[dict(label="car", shape_type="rectangle", points=[[25, 20], [75, 60]])])))
        subprocess.run([sys.executable, "-X", "utf8", script, "--dataset", self.root,
                        "--task", "detect", "--yaml", self.root / "classes.yaml"],
                       capture_output=True, check=True)
        self.assertEqual((self.root / "labels/a.txt").read_text().split(), ["0"] + ["0.5"] * 4)
        self.assertEqual(assistant.audit(self.root, 1)["issues"], 0)
