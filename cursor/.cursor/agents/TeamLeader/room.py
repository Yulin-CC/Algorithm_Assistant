"""
# @Author: Yullin
# @Date: 2026-11-17
# @Description: 组长房间。按项目登记在岗、留言、标记干完。listen 是门铃，有人 @你 或等的人 done 才退出；tick 是闹钟，有远程任务才挂，到点退出
# @Command: py -3 .cursor/agents/TeamLeader/room.py join --id <AgentID> --project <项目>
# @Command: py -3 .cursor/agents/TeamLeader/room.py listen --id <AgentID>   （门铃，后台，不要在前台等）
# @Command: py -3 .cursor/agents/TeamLeader/room.py tick --id <AgentID>     （闹钟，后台，默认 1 小时）
"""

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta


#-------------#
# 路径与时限
#-------------#
ROOT = os.environ.get("TEAM_ROOM_DIR") or os.path.dirname(os.path.abspath(__file__))
ONLINE = os.path.join(ROOT, "online.json")
ROOM = os.path.join(ROOT, "room.md")
LOCK = os.path.join(ROOT, ".room.lock")
# 两口钟都停之后，再过这么久才从名单划掉。钟还在跳就不划。
STALE = timedelta(hours=2)
KEEP = 200
WAIT_MAX = 2 * 60 * 60
WATCH_MAX = 12 * 60 * 60
POLL = 5
BEAT_EVERY = 20 * 60
ALARM_TTL = 120
CLAIM_FRESH = 180
TICK_MAX = 60 * 60


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def now_mark():
    """游标用毫秒，避开「同一秒里已经看过的留言又被门铃响一次」。"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")


def parse_time(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M:%S")


def parse_mark(text):
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text or "", fmt)
        except ValueError:
            continue
    return None


def project_key(name):
    return (name or "").strip().casefold()


def split_resources(text):
    if not text:
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


def resolve_id(args):
    return (getattr(args, "id", None) or os.environ.get("TEAM_AGENT_ID") or "").strip()


#-------------#
# 文件锁与读写
#-------------#
class RoomLock:

    def __enter__(self):
        os.makedirs(ROOT, exist_ok=True)
        deadline = time.time() + 10
        while True:
            try:
                self.fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(self.fd, str(os.getpid()).encode())
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(LOCK) > 30:
                        os.remove(LOCK)
                        continue
                except OSError:
                    pass
                if time.time() > deadline:
                    raise SystemExit("room lock busy")
                time.sleep(0.05)

    def __exit__(self, exc_type, exc, tb):
        os.close(self.fd)
        try:
            os.remove(LOCK)
        except OSError:
            pass
        return False


def load_leaders():
    if not os.path.isfile(ONLINE):
        return []
    try:
        with open(ONLINE, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return []
    leaders = data.get("leaders") if isinstance(data, dict) else None
    return leaders if isinstance(leaders, list) else []


def save_leaders(leaders):
    tmp = ONLINE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump({"leaders": leaders}, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(tmp, ONLINE)


def load_lines():
    if not os.path.isfile(ROOM):
        return []
    with open(ROOM, encoding="utf-8") as handle:
        # 旧房间被写进过 \x00 填充，逐行剔掉，免得整行被当成有效留言
        return [text for text in (line.replace("\x00", "").rstrip("\n") for line in handle) if text.strip()]


def save_lines(lines):
    lines = lines[-KEEP:]
    with open(ROOM, "w", encoding="utf-8") as handle:
        if lines:
            handle.write("\n".join(lines) + "\n")


def append_event(lines, project, agent_id, kind, text):
    text = " ".join((text or "").split())
    lines.append(f"{now_text()} | {project or '-'} | {agent_id or '-'} | {kind} | {text}")
    return lines


def parse_event(line):
    parts = [part.strip() for part in line.split("|")]
    if len(parts) < 4:
        return None
    try:
        stamp = parse_time(parts[0])
    except ValueError:
        return None
    return {
        "time": stamp,
        "project": parts[1],
        "id": parts[2],
        "kind": parts[3],
        "text": parts[4] if len(parts) > 4 else "",
        "raw": line,
    }


def claim_alive(agent_id, kind):
    path = claim_path(agent_id, kind)
    try:
        return os.path.isfile(path) and time.time() - os.path.getmtime(path) < CLAIM_FRESH
    except OSError:
        return False


def clocks_alive(agent_id):
    return claim_alive(agent_id, "listen") or claim_alive(agent_id, "tick")


def sweep(leaders, lines):
    """门铃或闹钟还在跳就留名。两口都停了，心跳再过 STALE 才划掉。"""
    kept = []
    limit = datetime.now() - STALE
    for item in leaders:
        agent_id = item.get("id") or ""
        if clocks_alive(agent_id):
            kept.append(item)
            continue
        try:
            beat = parse_time(item.get("heartbeat") or "")
        except ValueError:
            beat = None
        if beat is not None and beat >= limit:
            kept.append(item)
            continue
        append_event(lines, item.get("project"), item.get("id"), "stale", "两口钟都停了")
    return kept, lines


def find_leader(leaders, agent_id):
    for item in leaders:
        if item.get("id") == agent_id:
            return item
    return None


def touch(item):
    item["heartbeat"] = now_text()


def online_same_project(leaders, project):
    key = project_key(project)
    return [item for item in leaders if project_key(item.get("project")) == key]


#-------------#
# 定向匹配：id 是电话号，项目名只是别名
#-------------#
def say_targets(text):
    match = re.match(r"^to=(\S+)\s+", text or "")
    return match.group(1) if match else ""


def match_leaders(leaders, target, exclude_id=""):
    raw = (target or "").strip()
    if not raw:
        return []
    exact = [item for item in leaders if item.get("id") == raw and item.get("id") != exclude_id]
    if exact:
        return exact
    key = project_key(raw)
    return [
        item
        for item in leaders
        if project_key(item.get("project")) == key and item.get("id") != exclude_id
    ]


def say_is_to(text, agent_id, project):
    """没写 to= 是广播；to=all 是广播；否则按 id 或项目名匹配。"""
    target = say_targets(text)
    if not target:
        return True
    if target == agent_id:
        return True
    if project_key(target) in ("all", project_key(project)):
        return True
    return False


def unread_events(lines, project, agent_id, after):
    found = []
    for line in lines:
        event = parse_event(line)
        if not event or event["time"] <= after:
            continue
        if event["kind"] != "say":
            continue
        if event["id"] == agent_id:
            continue
        if not say_is_to(event["text"], agent_id, project):
            continue
        found.append(event)
    return found


def resolve_wait_for(leaders, wait_for):
    raw = (wait_for or "").strip()
    if not raw:
        return "", ""
    for item in leaders:
        if item.get("id") == raw:
            return item.get("project") or raw, raw
    for item in leaders:
        if project_key(item.get("project")) == project_key(raw):
            return item.get("project") or raw, item.get("id") or ""
    return raw, ""


def later_events(lines, project, kind, after):
    """项目名或 session id 任一命中都算（wait 写 id 也不会永远等不到 done）。"""
    found = []
    key = project_key(project)
    for line in lines:
        event = parse_event(line)
        if not event or event["time"] <= after:
            continue
        if event["kind"] != kind:
            continue
        if project_key(event["project"]) == key or project_key(event["id"]) == key:
            found.append(event)
    return found


#-------------#
# 一人一闹钟
#-------------#
def claim_path(agent_id, kind="listen"):
    safe = re.sub(r"[^0-9A-Za-z._-]", "_", agent_id or "unknown")
    prefix = ".tick-" if kind == "tick" else ".alarm-"
    return os.path.join(ROOT, f"{prefix}{safe}")


class AlarmClaim:
    """同一口钟同时只留一个，免得两条都响把人叫两遍。门铃和闹钟各算一口。"""

    def __init__(self, agent_id, kind="listen"):
        self.kind = kind
        self.path = claim_path(agent_id, kind)
        self.acquired = False

    def acquire(self):
        try:
            if os.path.isfile(self.path) and time.time() - os.path.getmtime(self.path) < ALARM_TTL:
                return False
        except OSError:
            pass
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(str(os.getpid()))
        self.acquired = True
        return True

    def beat(self):
        if not self.acquired:
            return
        try:
            os.utime(self.path, None)
        except OSError:
            pass

    def release(self):
        if not self.acquired:
            return
        self.acquired = False
        try:
            os.remove(self.path)
        except OSError:
            pass


def clear_claim(agent_id):
    for kind in ("listen", "tick"):
        try:
            os.remove(claim_path(agent_id, kind))
        except OSError:
            pass


def check_beat(beat_every):
    if beat_every <= 0 or beat_every >= int(STALE.total_seconds()):
        print("NEED beat under roster grace")
        return False
    return True


#-------------#
# 命令
#-------------#
def cmd_join(args):
    project = args.project.strip()
    agent_id = resolve_id(args)
    if not agent_id:
        print("NEED --id（开场没注入 AgentID 就先不登记，不要另编）")
        return 1
    if not project:
        print("NEED project")
        return 1
    status = args.status
    wait_for_raw = (args.wait_for or "").strip()
    if status == "waiting" and not wait_for_raw:
        print("NEED wait-for")
        return 1
    stamp = now_text()
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        current = find_leader(leaders, agent_id)
        wait_for, wait_for_id = resolve_wait_for(leaders, wait_for_raw)
        same_wait = (
            current
            and current.get("status") == "waiting"
            and status == "waiting"
            and project_key(current.get("project")) == project_key(project)
            and project_key(current.get("wait_for")) == project_key(wait_for)
        )
        since = current.get("since") if same_wait else stamp
        record = {
            "id": agent_id,
            "project": project,
            "status": status,
            "task": " ".join((args.task or "").split()),
            "wait_for": wait_for if status == "waiting" else "",
            "wait_for_id": wait_for_id if status == "waiting" else "",
            "resources": split_resources(args.resources),
            "since": since,
            "last_read": now_mark(),
            "last_alarm": now_mark(),
            "heartbeat": stamp,
        }
        if same_wait and current.get("hold_until"):
            record["hold_until"] = current["hold_until"]
        if current:
            leaders = [item for item in leaders if item.get("id") != agent_id]
        leaders.append(record)
        append_event(lines, project, agent_id, "join", f"{status} {record['task']}".strip())
        twins = [
            item.get("id")
            for item in leaders
            if item.get("id") != agent_id and project_key(item.get("project")) == project_key(project)
        ]
        save_leaders(leaders)
        save_lines(lines)
    print(f"JOINED {project} {status}")
    if twins:
        print(f"WARN 项目名重复：{project} 还在 {' / '.join(twins)} 名下。")
        print("     按名字喊会失败，请改用 id 点名。")
    print("TIP 门铃（后台，安静不卸）：py -3 .cursor/agents/TeamLeader/room.py listen --id " + agent_id)
    print("    有 @你 的留言、或你等的人 done，它才退出。退出后先把门铃挂回去，再 read。")
    print("TIP 闹钟（有远程任务才挂）：py -3 .cursor/agents/TeamLeader/room.py tick --id " + agent_id)
    print("    默认 1 小时打 TICK。先把闹钟挂回去，再看留言板和工单盯行。没停不要对用户出声。")
    if status == "waiting" and wait_for_raw != wait_for:
        suffix = f" (id={wait_for_id})" if wait_for_id else ""
        print(f"WAIT-FOR {wait_for_raw} -> {wait_for}{suffix}")
    return 0


def cmd_whoami(args):
    agent_id = resolve_id(args)
    print(agent_id or "(未注入 AgentID)")
    return 0


def cmd_beat(args):
    agent_id = resolve_id(args)
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        current = find_leader(leaders, agent_id)
        if current:
            touch(current)
        save_leaders(leaders)
        save_lines(lines)
    print("BEAT" if current else "ABSENT")
    return 0


def cmd_say(args):
    agent_id = resolve_id(args)
    text = " ".join(args.text.split())
    if not agent_id:
        print("NEED --id")
        return 1
    if not text:
        print("NEED text")
        return 1
    target = (args.to or "").strip()
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        if target and project_key(target) != "all":
            hits = match_leaders(leaders, target, exclude_id=agent_id)
            if len(hits) > 1:
                print(f"AMBIGUOUS --to {target} 对上 {len(hits)} 个人，按名字喊会叫错，请改用 id：")
                for item in hits:
                    print(f"  {item.get('project')} | id={item.get('id')}")
                save_leaders(leaders)
                save_lines(lines)
                return 2
            if not hits:
                print(f"WARN --to {target} 现在不在线，留言仍写进房间，等它上线按名字仍能收到。")
        current = find_leader(leaders, agent_id)
        project = current.get("project") if current else "-"
        if current:
            touch(current)
        payload = f"to={target} {text}" if target else text
        append_event(lines, project, agent_id, "say", payload)
        save_leaders(leaders)
        save_lines(lines)
    print("SAID")
    return 0


def cmd_done(args):
    agent_id = resolve_id(args)
    project = args.project.strip()
    if not agent_id:
        print("NEED --id")
        return 1
    if not project:
        print("NEED project")
        return 1
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        current = find_leader(leaders, agent_id)
        if current:
            touch(current)
        append_event(lines, project, agent_id, "done", "")
        save_leaders(leaders)
        save_lines(lines)
    print(f"DONE {project}")
    return 0


def cmd_leave(args):
    agent_id = resolve_id(args)
    reason = " ".join((args.reason or "").split()) or "leave"
    if not agent_id:
        print("NEED --id")
        return 1
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        current = find_leader(leaders, agent_id)
        if current:
            leaders = [item for item in leaders if item.get("id") != agent_id]
            append_event(lines, current.get("project"), agent_id, "leave", reason)
        save_leaders(leaders)
        save_lines(lines)
    clear_claim(agent_id)
    print("LEFT" if current else "ABSENT")
    return 0


def format_online(leaders):
    if not leaders:
        return ["(空)"]
    rows = []
    for item in leaders:
        resources = ",".join(item.get("resources") or [])
        rows.append(
            f"{item.get('project')} | {item.get('status')} | id={item.get('id')} | "
            f"wait_for={item.get('wait_for') or '-'} | task={item.get('task') or '-'} | "
            f"resources={resources or '-'} | since={item.get('since')} | heartbeat={item.get('heartbeat')}"
        )
    return rows


def cmd_read(args):
    agent_id = resolve_id(args) or (args.id or "").strip()
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        unread = 0
        latest = []
        current = find_leader(leaders, agent_id) if agent_id else None
        if current:
            since = parse_mark(current.get("last_read") or current.get("since")) or datetime.now()
            events = unread_events(lines, current.get("project") or "", agent_id, since)
            unread = len(events)
            latest = [event["raw"] for event in events[-3:]]
            current["last_read"] = now_mark()
            current["last_alarm"] = now_mark()
            touch(current)
        save_leaders(leaders)
        save_lines(lines)
        tail = lines[-40:]
        waiting = current.get("wait_for") if current else ""
    print("ONLINE")
    print("\n".join(format_online(leaders)))
    print(f"UNREAD {unread}" + (" (to-you)" if unread else ""))
    for raw in latest:
        print(f"  {raw}")
    if waiting:
        print(f"WAIT_FOR {waiting}")
    print("ROOM")
    print("\n".join(tail) if tail else "(空)")
    return 0


def cmd_wait(args):
    agent_id = resolve_id(args)
    project = args.project.strip()
    if not agent_id:
        print("NEED --id")
        return 1
    if not project:
        print("NEED project")
        return 1
    timeout = args.timeout if args.timeout is not None else WAIT_MAX
    interval = args.interval if args.interval is not None else POLL
    deadline = time.time() + timeout
    while True:
        with RoomLock():
            leaders = load_leaders()
            lines = load_lines()
            leaders, lines = sweep(leaders, lines)
            current = find_leader(leaders, agent_id)
            if not current:
                save_leaders(leaders)
                save_lines(lines)
                print("ABSENT")
                return 1
            touch(current)
            try:
                after = parse_time(current.get("since") or "")
            except ValueError:
                after = datetime.now()
            done = later_events(lines, project, "done", after)
            hold_line = None
            if done and current.get("status") == "waiting":
                current["status"] = "working"
                current["wait_for"] = ""
                current["wait_for_id"] = ""
                current["hold_until"] = ""
            elif not done:
                try:
                    hold_after = parse_time(current.get("hold_until") or "")
                except ValueError:
                    hold_after = after
                if hold_after < after:
                    hold_after = after
                gone = later_events(lines, project, "leave", hold_after)
                gone += later_events(lines, project, "stale", hold_after)
                if gone and not online_same_project(leaders, project):
                    current["hold_until"] = gone[-1]["time"].strftime("%Y-%m-%d %H:%M:%S")
                    hold_line = gone[-1]["raw"]
            save_leaders(leaders)
            save_lines(lines)
        if done:
            print(f"READY project={project} at {done[-1]['time'].strftime('%Y-%m-%d %H:%M:%S')}")
            return 0
        if hold_line:
            print(f"HOLD project={project} left without done: {hold_line}")
            return 2
        if time.time() >= deadline:
            print(f"TIMEOUT project={project} still waiting")
            return 3
        time.sleep(interval)


def listen_loop(args, timeout, quiet="TIMEOUT listen still quiet", hold_say=False, claim=None):
    """timeout 为 None 时安静不退出（组长门铃）。运维盯进程要自己传入秒数。"""
    agent_id = resolve_id(args)
    interval = args.interval if args.interval is not None else POLL
    beat_every = args.beat if args.beat is not None else BEAT_EVERY
    if not check_beat(beat_every):
        return 1
    deadline = None if timeout is None else time.time() + timeout
    next_beat = time.time()
    say_after = None
    printed = set()
    own_claim = claim is None
    if own_claim:
        claim = AlarmClaim(agent_id)
        if not claim.acquire():
            print(f"ALREADY 门铃还在响（id={agent_id}），同时只挂一个。")
            return 1
    try:
        while True:
            with RoomLock():
                leaders = load_leaders()
                lines = load_lines()
                leaders, lines = sweep(leaders, lines)
                current = find_leader(leaders, agent_id)
                if not current:
                    save_leaders(leaders)
                    save_lines(lines)
                    print("ABSENT", flush=True)
                    return 1
                if say_after is None:
                    marks = [
                        current.get("last_alarm"),
                        current.get("last_read"),
                        current.get("since"),
                    ]
                    parseable = [mark for mark in (parse_mark(text) for text in marks) if mark]
                    say_after = max(parseable) if parseable else datetime.now()
                if time.time() >= next_beat:
                    touch(current)
                    next_beat = time.time() + beat_every
                says = []
                project_name = current.get("project") or ""
                for line in lines:
                    event = parse_event(line)
                    if not event or event["raw"] in printed:
                        continue
                    if event["time"] <= say_after:
                        continue
                    if event["kind"] != "say" or event["id"] == agent_id:
                        continue
                    if not say_is_to(event["text"], agent_id, project_name):
                        continue
                    says.append(event)
                done = []
                wait_for = (current.get("wait_for") or "").strip()
                if current.get("status") == "waiting" and wait_for:
                    try:
                        after = parse_time(current.get("since") or "")
                    except ValueError:
                        after = say_after
                    done = later_events(lines, wait_for, "done", after)
                if says:
                    current["last_alarm"] = max(event["time"] for event in says).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                save_leaders(leaders)
                save_lines(lines)
            claim.beat()
            if says:
                for event in says:
                    print(f"SAY {event['raw']}", flush=True)
                    printed.add(event["raw"])
                if not hold_say:
                    return 0
                say_after = max(event["time"] for event in says)
                if deadline is not None and time.time() >= deadline:
                    return 3
            if done:
                stamp = done[-1]["time"].strftime("%Y-%m-%d %H:%M:%S")
                print(f"READY project={wait_for} at {stamp}", flush=True)
                return 0
            if deadline is not None and time.time() >= deadline:
                print(quiet, flush=True)
                return 3
            time.sleep(interval)
    finally:
        if own_claim:
            claim.release()


def cmd_listen(args):
    return listen_loop(args, args.timeout)


def cmd_tick(args):
    """有远程任务才挂。到点打 TICK 就退出，不因留言退出。"""
    agent_id = resolve_id(args)
    interval = args.interval if args.interval is not None else POLL
    beat_every = args.beat if args.beat is not None else BEAT_EVERY
    timeout = args.timeout if args.timeout is not None else TICK_MAX
    if timeout <= 0:
        print("NEED positive timeout")
        return 1
    if not check_beat(beat_every):
        return 1
    claim = AlarmClaim(agent_id, "tick")
    if not claim.acquire():
        print(f"ALREADY 闹钟还在走（id={agent_id}），同时只挂一个。")
        return 1
    deadline = time.time() + timeout
    next_beat = time.time()
    try:
        while True:
            with RoomLock():
                leaders = load_leaders()
                lines = load_lines()
                leaders, lines = sweep(leaders, lines)
                current = find_leader(leaders, agent_id)
                if not current:
                    save_leaders(leaders)
                    save_lines(lines)
                    print("ABSENT", flush=True)
                    return 1
                if time.time() >= next_beat:
                    touch(current)
                    next_beat = time.time() + beat_every
                save_leaders(leaders)
                save_lines(lines)
            claim.beat()
            if time.time() >= deadline:
                print("TICK", flush=True)
                return 0
            time.sleep(min(interval, max(0.2, deadline - time.time())))
    finally:
        claim.release()


def cmd_watch(args):
    agent_id = resolve_id(args)
    cycle = args.timeout if args.timeout is not None else WAIT_MAX
    total = args.max if args.max is not None else WATCH_MAX
    if cycle <= 0 or total <= 0:
        print("NEED positive timeout and max")
        return 1
    claim = AlarmClaim(agent_id)
    if not claim.acquire():
        print(f"ALREADY 门铃还在响（id={agent_id}），同时只挂一个。")
        return 1
    end = time.time() + total
    try:
        while True:
            left = end - time.time()
            if left <= 0:
                print("TIMEOUT watch still quiet", flush=True)
                return 3
            code = listen_loop(
                args, max(1, int(min(cycle, left))), quiet="CHECK", hold_say=True, claim=claim
            )
            if code != 3:
                return code
            if time.time() >= end:
                print("TIMEOUT watch still quiet", flush=True)
                return 3
    finally:
        claim.release()


#-------------#
# 参数
#-------------#
def build_parser():
    parser = argparse.ArgumentParser(description="组长房间")
    sub = parser.add_subparsers(dest="cmd", required=True)

    join = sub.add_parser("join")
    join.add_argument("--id", default=None)
    join.add_argument("--project", required=True)
    join.add_argument("--task", default="")
    join.add_argument("--status", choices=("working", "waiting"), default="working")
    join.add_argument("--wait-for", default="")
    join.add_argument("--resources", default="")
    join.set_defaults(func=cmd_join)

    who = sub.add_parser("whoami")
    who.add_argument("--id", default=None)
    who.set_defaults(func=cmd_whoami)

    beat = sub.add_parser("beat")
    beat.add_argument("--id", default=None)
    beat.set_defaults(func=cmd_beat)

    say = sub.add_parser("say")
    say.add_argument("--id", default=None)
    say.add_argument("--text", required=True)
    say.add_argument("--to", default="")
    say.set_defaults(func=cmd_say)

    read = sub.add_parser("read")
    read.add_argument("--id", default="")
    read.set_defaults(func=cmd_read)

    done = sub.add_parser("done")
    done.add_argument("--id", default=None)
    done.add_argument("--project", required=True)
    done.set_defaults(func=cmd_done)

    wait = sub.add_parser("wait")
    wait.add_argument("--id", default=None)
    wait.add_argument("--project", required=True)
    wait.add_argument("--timeout", type=int)
    wait.add_argument("--interval", type=int)
    wait.set_defaults(func=cmd_wait)

    listen = sub.add_parser("listen")
    listen.add_argument("--id", default=None)
    listen.add_argument("--timeout", type=int)
    listen.add_argument("--interval", type=int)
    listen.add_argument("--beat", type=int)
    listen.set_defaults(func=cmd_listen)

    tick = sub.add_parser("tick")
    tick.add_argument("--id", default=None)
    tick.add_argument("--timeout", type=int)
    tick.add_argument("--interval", type=int)
    tick.add_argument("--beat", type=int)
    tick.set_defaults(func=cmd_tick)

    watch = sub.add_parser("watch")
    watch.add_argument("--id", default=None)
    watch.add_argument("--timeout", type=int)
    watch.add_argument("--max", type=int)
    watch.add_argument("--interval", type=int)
    watch.add_argument("--beat", type=int)
    watch.set_defaults(func=cmd_watch)

    leave = sub.add_parser("leave")
    leave.add_argument("--id", default=None)
    leave.add_argument("--reason", default="")
    leave.set_defaults(func=cmd_leave)
    return parser


def main():
    args = build_parser().parse_args()
    return args.func(args)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.exit(main() or 0)
