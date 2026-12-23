"""
# @Author: Yullin
# @Date: 2026-12-22
# @Description: 只读定位 Cursor 房间组长，按双方 ID 核对定向回执，输出 JSON。
# @Command: py -3 room_status.py --room PATH --project NAME
"""
import argparse
import json
import os
from pathlib import Path
import re
import time


def acknowledged(log, sender, leader, project, code):
    """只接受请求之后、同一项目和原收件人发回的独立 ACK 字段。"""
    seen = False
    for line in log.splitlines():
        fields = [s.strip() for s in line.split("|", 4)]
        if len(fields) != 5:
            continue
        _, name, author, kind, body = fields
        if author == leader and kind in {"leave", "stale", "join", "done"}:
            seen = False
        if kind != "say":
            continue
        words = body.split()
        if author == sender and words[:1] == ["to=" + leader] and code in words[1:]:
            seen = True
        if (seen and author == leader and name.casefold() == project.casefold()
                and words[:2] == ["to=" + sender, "ACK-" + code]):
            return True
    return False


def inspect_room(room, project, expected=None, code=None, sender=None):
    project = project.strip()
    if not project or (code and (not expected or not sender or sender == expected)):
        raise ValueError("项目不能为空，查回执须有原组长 ID 和本线程 ID")
    roster = (room / "online.json").read_bytes()
    leaders = json.loads(roster)["leaders"]
    matches = [row for row in leaders if row["project"].strip().casefold() == project.casefold()]
    if len(matches) != 1:
        return {"state": "ambiguous" if matches else "absent", "count": len(matches)}
    row = matches[0]
    leader = row["id"]
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", leader):
        raise ValueError("异常组长 ID")
    info = dict(leader=leader, status=row["status"], task=row.get("task", ""))
    alarm = room / (".alarm-" + leader)
    if expected and leader != expected:
        return dict(info, state="changed")
    if code:
        log = (room / "room.md").read_text(encoding="utf-8-sig")
        state = "ack" if acknowledged(log, sender, leader, project, code) else "pending"
    elif row["status"] != "working":
        state = "hold"
    elif alarm.is_file() and 0 <= time.time() - alarm.stat().st_mtime < 180:
        state = "listening"
    else:
        state = "no_listener"
    if roster != (room / "online.json").read_bytes():
        return {"state": "retry"}
    return dict(info, state=state)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--room", type=Path, required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--expect", help="原组长完整 ID，换人时停止")
    parser.add_argument("--ack", help="请求中独立的唯一编号，如 Q739")
    args = parser.parse_args()
    try:
        result = inspect_room(args.room, args.project, args.expect, args.ack,
                              os.getenv("CODEX_THREAD_ID"))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        result = {"state": "error", "reason": type(exc).__name__}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["state"] in {"listening", "ack"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
