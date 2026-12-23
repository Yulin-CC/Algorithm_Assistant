"""
# @Author: Yullin
# @Date: 2026-12-22
# @Description: 临时房间验证换人、重名与定向回执，不联系真实组长。
# @Command: py -3 -m unittest discover -s tests -p test_cursor_room.py
"""
import json
import os
from pathlib import Path
import runpy
import tempfile
import unittest


inspect_room = runpy.run_path(str(Path(__file__).resolve().parents[1] /
    ".agents/capabilities/management/cursor_dispatch/room_status.py"))["inspect_room"]


class RoomTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.room = Path(folder.name)

    def roster(self, *ids, status="working"):
        rows = [dict(id=i, project="P", status=status) for i in ids]
        (self.room / "online.json").write_text(json.dumps(dict(leaders=rows)))

    def test_rotation(self):
        self.roster("A")
        (self.room / ".alarm-A").touch()
        self.assertEqual(inspect_room(self.room, "p")["state"], "listening")
        self.roster("A", "B")
        self.assertEqual(inspect_room(self.room, "P")["state"], "ambiguous")
        self.roster()
        self.assertEqual(inspect_room(self.room, "P")["state"], "absent")
        self.roster("B")
        (self.room / ".alarm-B").touch()
        self.assertEqual(inspect_room(self.room, "P", "A")["state"], "changed")
        self.assertEqual(inspect_room(self.room, "P")["leader"], "B")

    def test_no_listener(self):
        self.roster("A")
        (self.room / ".tick-A").touch()
        self.assertEqual(inspect_room(self.room, "P")["state"], "no_listener")
        bell = self.room / ".alarm-A"
        bell.touch()
        os.utime(bell, (1, 1))
        self.assertEqual(inspect_room(self.room, "P")["state"], "no_listener")
        self.roster("A", status="waiting")
        self.assertEqual(inspect_room(self.room, "P")["state"], "hold")

    def test_reply(self):
        self.roster("B")
        request = "1 | C | me | say | to=B Q1\n"
        reply = "2 | P | B | say | to=me ACK-Q1 ok\n"
        def check(log):
            (self.room / "room.md").write_text(log)
            return inspect_room(self.room, "P", "B", "Q1", "me")["state"]
        for log in [reply + request, request + reply.replace("B", "A"),
                    request + reply.replace("me", "other"), request + reply.replace("Q1", "Q12"),
                    request + "1 | P | B | leave | paused\n" + reply]:
            self.assertEqual(check(log), "pending")
        self.assertEqual(check(request + reply), "ack")
