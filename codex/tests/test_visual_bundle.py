"""
# @Author: Yullin
# @Date: 2026-12-21
# @Description: 验证视觉资源分端安装、改动保护及原字节回退。
# @Command: py -3 -m unittest discover -s tests
"""
import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path


class BundleTest(unittest.TestCase):
    def test_upgrade_and_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = Path(__file__).resolve().parents[1]/"engine/tools/2-VisualEngine/release"
            folder = base/"release"
            shutil.copytree(src,folder)
            spec = importlib.util.spec_from_file_location("bundle", folder/"bundle.py")
            b = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(b)
            for n in b.FILES:
                text = (folder/"templates"/(n+".in")).read_text(encoding="utf8")
                self.assertEqual(b.render(text,"assistant"), b.normalized((src.parent/"web"/n).read_bytes()))
            first,second = base/"one.zip",base/"two.zip"
            b.build("1.0.0", first)
            theme = folder/"templates/theme.css.in"
            theme.write_bytes(theme.read_bytes()+b"\n/* fixture */\n")
            b.build("1.0.1", second)
            def put(z,host):
                b.install(z,host,base/host,b.digest(z.read_bytes()),True)
            def snapshot():
                return {h:[(base/h/n).read_bytes() for n in (*b.FILES,b.PIN)] for h in b.HOSTS}
            for h in b.HOSTS:
                put(first,h)
            path = base/"platform/theme.css"
            path.write_bytes(path.read_bytes().replace(b"\n",b"\r\n",1))
            original = snapshot()
            for h in b.HOSTS:
                put(second,h)
                other = next(k for k in b.HOSTS if k!=h)
                self.assertNotEqual(snapshot()[h][2],original[h][2])
                self.assertEqual(snapshot()[other],original[other])
                put(first,h)
                self.assertEqual(snapshot(),original)
            path.write_bytes(b"local change")
            with self.assertRaises(ValueError):
                put(second,"platform")
            self.assertEqual(path.read_bytes(),b"local change")
