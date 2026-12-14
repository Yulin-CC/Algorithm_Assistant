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
