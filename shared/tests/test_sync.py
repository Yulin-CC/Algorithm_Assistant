"""
# @Author: Yullin
# @Date: 2026-12-14
# @Description: 在独立目录模拟三仓升级、冲突和恢复，无需真实地图。
# @Command: py -3 -m unittest discover -s tests
"""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from tools import sync as s


class Trial(unittest.TestCase):
    def test_business_paths(self):
        path = self.center/'registry.json'
        for name in ('WORKFLOW', 'DETAILS', 'private'):
            files = ['engine/workflows/2-Annotation/box_relabel/' + name + '.md']
            s.put(path, s.encode({'business-workflows':dict(kind='code',files=files)}))
            if name == 'private':
                with self.assertRaises(ValueError):
                    s.component('business-workflows')
            else:
                self.assertEqual(s.component('business-workflows')['files'], files)

    def setUp(self):
        (Path(__file__).resolve().parents[1]/".tmp").mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.tmp')
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.center = root/'shared'
        self.source = root/'codex'
        self.repo = root/'cursor'
        override = patch.object(s,'CENTER',self.center)
        override.start()
        self.addCleanup(override.stop)
        self.files = ['engine/a.py','engine/b.py']
        s.put(self.center/'registry.json',s.encode({'demo':dict(kind='code',files=self.files)}))
        self.doc = self.center/'components/demo/UPDATE.md'
        s.put(self.doc,b'test')
        for path in self.files:
            s.put(self.repo/path,b'1')
            s.put(self.source/path,b'1')
        s.publish(self.source,'demo','1.0.0',self.doc)
        s.operate(self.repo,'accept','demo','1.0.0','ok')
        for path in self.files:
            s.put(self.source/path,b'2')
        s.publish(self.source,'demo','1.1.0',self.doc)

    def run_mode(self,mode):
        s.operate(self.repo,mode,'demo','1.1.0')

    def test_restore(self):
        self.run_mode('apply')
        self.assertEqual((self.repo/self.files[1]).read_bytes(),b'2')
        self.run_mode('rollback')
        self.assertEqual((self.repo/self.files[0]).read_bytes(),b'1')
        self.run_mode('apply')
        s.put(self.repo/self.files[1],b'3')
        with self.assertRaises(ValueError):
            self.run_mode('rollback')

    def test_local_fork(self):
        s.put(self.repo/self.files[1],b'custom')
        with self.assertRaises(ValueError):
            self.run_mode('apply')
        s.operate(self.repo,'accept','demo','1.0.0','custom')
        with self.assertRaises(ValueError):
            self.run_mode('apply')

    def test_integrity(self):
        with self.assertRaises(ValueError):
            s.publish(self.source,'demo','1.1.0',self.doc)
        s.put(self.center/'updates/demo/1.1.0/engine/a.py',b'bad')
        with self.assertRaises(ValueError):
            self.run_mode('apply')

    def test_atomic(self):
        with self.assertRaises(ValueError):
            s.transaction([(self.repo/self.files[0],b'1',b'2'),(self.repo/self.files[1],b'wrong',b'2')])
        self.assertEqual((self.repo/self.files[0]).read_bytes(),b'1')

    def test_feature(self):
        s.put(self.center/'registry.json',s.encode({'demo':dict(kind='feature',files=[])}))
        s.publish(self.source,'demo','2.0.0',self.doc)
        with self.assertRaises(ValueError):
            s.operate(self.repo,'apply','demo','2.0.0')
        s.operate(self.repo,'accept','demo','2.0.0','reviewed')

    def test_scope(self):
        for bad in ['workarea/.env','engine/../main.py','engine/server/config/a.py']:
            s.put(self.center/'registry.json',s.encode({'demo':dict(kind='code',files=[bad])}))
            with self.assertRaises(ValueError):
                s.component('demo')


    def test_platform_snapshot(self):
        path = 'standards/README.md'
        s.put(self.center/'registry.json',s.encode({'standards':dict(kind='code',files=[path])}))
        doc = self.center/'components/standards/UPDATE.md'
        s.put(doc,b'platform')
        for v in ('3.0.0', '3.1.0'):
            s.put(self.center/path, f'快照版本 `{v}`。'.encode())
            s.publish(self.source,'standards',v,doc)
        for repo, folder in ((self.repo,'.cursor'),(self.source,'.agents')):
            (repo/folder).mkdir()
            s.operate(repo,'install','standards','3.0.0')
            s.operate(repo,'accept','standards','3.0.0','ok')
            s.operate(repo,'apply','standards','3.1.0')
            self.assertEqual((repo/folder/path).read_bytes(), (self.center/path).read_bytes())
            s.operate(repo,'rollback','standards','3.1.0')
            self.assertIn('3.0.0',(repo/folder/path).read_text(encoding='utf8'))
            self.assertFalse((repo/path).exists())
            s.put(repo/path,b'duplicate')
            with self.assertRaises(ValueError):
                s.operate(repo,'check','standards')

    def test_standards_snapshot(self):
        path = 'standards/python/script.md'
        s.put(self.center/'registry.json',s.encode({'standards':dict(kind='code',files=[path,'standards/README.md'])}))
        doc = self.center/'components/standards/UPDATE.md'
        s.put(doc,b'notes')
        s.put(self.center/'standards/README.md','快照版本 `1.0.0`。'.encode())
        s.put(self.center/path,b'one')
        s.publish(self.source,'standards','1.0.0',doc)
        for mode in ('check','diff','install'):
            s.operate(self.repo,mode,'standards','1.0.0')
        self.assertEqual((self.repo/path).read_bytes(),b'one')
        with self.assertRaises(ValueError):
            s.operate(self.repo,'install','standards','1.0.0')
        s.put(self.repo/path,b'custom')
        with self.assertRaises(ValueError):
            s.operate(self.repo,'accept','standards','1.0.0','not equal')
        s.put(self.repo/path,b'one')
        s.operate(self.repo,'accept','standards','1.0.0','reviewed')
        s.put(self.center/path,b'two')
        with self.assertRaises(ValueError):
            s.publish(self.source,'standards','1.1.0',doc)
        s.put(self.center/'standards/README.md','快照版本 `1.1.0`。'.encode())
        s.publish(self.source,'standards','1.1.0',doc)
        s.operate(self.repo,'apply','standards','1.1.0')
        self.assertEqual((self.repo/path).read_bytes(),b'two')
        s.operate(self.repo,'rollback','standards','1.1.0')
        self.assertEqual((self.repo/path).read_bytes(),b'one')

    def test_card_scope(self):
        for path in ('standards/../x.md','standards/python/run.py','engine/workflows/x/private.md'):
            s.put(self.center/'registry.json',s.encode({'demo':dict(kind='code',files=[path])}))
            with self.assertRaises(ValueError):
                s.component('demo')
        paths=['engine/workflows/README.md','engine/workflows/demo/WORKFLOW.md']
        s.put(self.center/'registry.json',s.encode({'workflow-cards':dict(kind='code',files=paths)}))
        doc=self.center/'components/workflow-cards/UPDATE.md'
        s.put(doc,b'notes')
        for path in paths:
            s.put(self.source/path,b'card')
        s.publish(self.source,'workflow-cards','1.0.0',doc)
        s.put(self.repo/paths[0],b'local')
        s.operate(self.repo,'check','workflow-cards')
        with self.assertRaises(ValueError):
            s.operate(self.repo,'install','workflow-cards','1.0.0')
        self.assertEqual((self.repo/paths[0]).read_bytes(),b'local')
        self.assertFalse((self.repo/paths[1]).exists())
