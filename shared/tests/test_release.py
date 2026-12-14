"""
# @Author: Yullin
# @Date: 2026-12-14
# @Description: 在临时裸仓验证发布、标签、撤回及冲突保护，无外部网络操作。
# @Command: py -3 -m unittest discover -s tests
"""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools import release as r


class Release(unittest.TestCase):
    def setUp(self):
        folder=Path(__file__).resolve().parents[1]/".tmp"
        folder.mkdir(exist_ok=True)
        tmp=tempfile.TemporaryDirectory(dir=folder)
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.repo=self.base/"source"
        self.stage=self.base/"stage"
        self.remote=self.base/"public.git"
        self.repo.mkdir()
        r.git(self.repo,"init","-b","main")
        r.git(self.repo,"config","user.name","Trial")
        r.git(self.repo,"config","user.email","trial@example.invalid")
        r.git(self.repo,"config","core.autocrlf","false")
        (self.repo/"README.md").write_bytes(b"old\n")
        r.git(self.repo,"add","README.md")
        r.git(self.repo,"commit","-qm","init")
        r.git(self.repo,"clone","--bare",".",str(self.remote))
        r.git(self.repo,"remote","add","github",str(self.remote))
        self.index=r.baseline(self.repo)
        target=patch.object(r,"REMOTE",str(self.remote))
        target.start()
        self.addCleanup(target.stop)

    def candidate(self):
        with patch.object(r,"test_tree"):
            r.prepare(self.repo,self.index["base"],{"README.md":b"new\n"},self.stage,"docs")
        return r.baseline(self.stage)["base"]

    def test_publish_and_revert(self):
        head=self.candidate()
        r.publish(self.repo,self.stage,head,"v1.0.0")
        self.assertEqual(r.remote(self.repo)["refs/tags/v1.0.0^{}"],head)
        self.assertEqual(r.baseline(self.repo)["base"],head)
        r.git(self.repo,"revert","--no-edit",head)
        self.assertEqual((self.repo/"README.md").read_text(),"old\n")

    def test_changed_upstream(self):
        head=self.candidate()
        r.git(self.remote,"update-ref","-d","refs/heads/main")
        with self.assertRaises(ValueError):
            r.publish(self.repo,self.stage,head,None)

    def test_failed_tests(self):
        with patch.object(r,"test_tree",side_effect=ValueError("failed")), self.assertRaises(ValueError):
            r.prepare(self.repo,self.index["base"],{"README.md":b"new\n"},self.stage,"docs")
        with self.assertRaises(OSError):
            r.publish(self.repo,self.stage,r.baseline(self.stage)["base"],None)
        self.assertEqual(r.remote(self.repo)["refs/heads/main"],self.index["base"])

    def test_bad_paths(self):
        for name in ["../file.py","codex/customer/note.md","shared/status/a.md","dsh/workarea/link.md","codex/engine/server/config/x.py"]:
            with self.assertRaises(ValueError):
                r.validate(name)
        for sample in ["10."+"0.0.8","106."+"75.0.1","token="+repr("x"*16)]:
            with self.assertRaises(ValueError):
                r.inspect("README.md",sample.encode())

    def test_increment(self):
        root=self.base/"local"
        (root/"shared").mkdir(parents=True)
        (root/"README.md").write_bytes(b"old\r\n")
        bundle=self.base/"trial.zip"
        with self.assertRaises(ValueError):
            r.pack(root,self.index,["README.md"],bundle)
        (root/"shared/new.md").write_bytes(b"new")
        r.pack(root,self.index,["README.md","shared/new.md"],bundle)
        self.assertEqual(r.unpack(bundle,r.sha(bundle.read_bytes()))[1],{"shared/new.md":b"new"})
        with self.assertRaises(ValueError):
            r.unpack(bundle,"0"*64)
        with self.assertRaises(FileExistsError):
            r.pack(root,self.index,["shared/new.md"],bundle)

    def test_dirty(self):
        (self.repo/"README.md").write_text("edit")
        with self.assertRaises(ValueError):
            r.baseline(self.repo)
