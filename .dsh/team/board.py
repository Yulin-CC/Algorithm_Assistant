"""
# @Author: Yullin
# @Date: 2026-11-17
# @Description: 组长房间（DSH 版）。按项目登记在岗、留言、标记干完；listen 是门铃（有人 @你 或等的人 done 才退出），tick 是闹钟（有远程任务才挂，到点打 TICK 退出）
# @Command: py -3 .dsh/team/board.py read
# @Command: py -3 .dsh/team/board.py listen   （门铃，后台作业）
# @Command: py -3 .dsh/team/board.py tick     （闹钟，后台作业，默认 1 小时）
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
# DSH 每条会话有稳定的 DSH_SESSION_ID，不给 --id 时用它，不另编 id
DEFAULT_ID = os.environ.get("DSH_SESSION_ID") or ""
ONLINE = os.path.join(ROOT, "online.json")
ROOM = os.path.join(ROOT, "room.md")
LOCK = os.path.join(ROOT, ".room.lock")
STALE = timedelta(minutes=45)
KEEP = 200
WAIT_MAX = 2 * 60 * 60
WATCH_MAX = 12 * 60 * 60
POLL = 5
BEAT_EVERY = 20 * 60
# 一条会话同时只挂一条门铃；pid 活着就算还在响
BELL = os.path.join(ROOT, ".room.bell.json")
# 闹钟：有远程任务才挂，到点打 TICK 退出；默认 1 小时
TICK_EVERY = 60 * 60
TICK_POLL = 30


def resolve_id(args):
    return (getattr(args, "id", None) or DEFAULT_ID or "unknown").strip()


def now_text():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def parse_time(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M:%S")


def project_key(name):
    return (name or "").strip().casefold()


def split_resources(text):
    if not text:
        return []
    return [part.strip() for part in text.split(",") if part.strip()]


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
        return [line.rstrip("\n") for line in handle if line.strip()]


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


def sweep(leaders, lines):
    kept = []
    limit = datetime.now() - STALE
    for item in leaders:
        try:
            beat = parse_time(item.get("heartbeat") or "")
        except ValueError:
            beat = None
        if beat is not None and beat >= limit:
            kept.append(item)
            continue
        append_event(lines, item.get("project"), item.get("id"), "stale", "超时退出")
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


def match_leaders(leaders, target, exclude_id=""):
    """按 id 或项目名找在线的人；同名项目会返回多条，交给调用方拒绝。"""
    raw = (target or "").strip()
    if not raw:
        return []
    key = project_key(raw)
    hits = []
    for item in leaders:
        if exclude_id and item.get("id") == exclude_id:
            continue
        if item.get("id") == raw or project_key(item.get("project")) == key:
            hits.append(item)
    return hits


#-------------#
# 门铃单实例：同一会话只许挂一条 listen / watch
#-------------#
def pid_alive(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)  # QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        ctypes.windll.kernel32.CloseHandle(handle)
        return True
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _bell_read():
    if not os.path.isfile(BELL):
        return {}
    try:
        with open(BELL, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _bell_write(data):
    tmp = BELL + ".tmp"
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(tmp, BELL)


def _claim_key(agent_id, kind="bell"):
    return agent_id if kind == "bell" else f"{agent_id}#{kind}"


def bell_acquire(agent_id, kind="bell"):
    """抢本会话的一口钟（门铃 / 闹钟各一口）。进程还活着才算占用；死了就接管。"""
    key = _claim_key(agent_id, kind)
    with RoomLock():
        data = _bell_read()
        item = data.get(key) or {}
        if item and item.get("pid") != os.getpid() and pid_alive(item.get("pid")):
            return False
        data[key] = {"pid": os.getpid()}
        _bell_write(data)
    return True


def bell_release(agent_id, kind="bell"):
    key = _claim_key(agent_id, kind)
    with RoomLock():
        data = _bell_read()
        if (data.get(key) or {}).get("pid") == os.getpid():
            data.pop(key, None)
            _bell_write(data)


#-------------#
# 命令
#-------------#
def resolve_wait_for(leaders, wait_for):
    """wait_for 允许写项目名或 session id；能对上在线名单就统一成项目名，并把 id 一起带回去。

    对不上时保留原文：可能是对方还没 join，等它上线后按项目名仍能匹配。
    """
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


def cmd_join(args):
    project = args.project.strip()
    if not project:
        print("NEED project")
        return 1
    status = args.status
    wait_for_raw = (args.wait_for or "").strip()
    if status == "waiting" and not wait_for_raw:
        print("NEED wait-for")
        return 1
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        current = find_leader(leaders, resolve_id(args))
        wait_for, wait_for_id = resolve_wait_for(leaders, wait_for_raw)
        stamp = now_text()
        same_wait = (
            current
            and current.get("status") == "waiting"
            and status == "waiting"
            and project_key(current.get("project")) == project_key(project)
            and project_key(current.get("wait_for")) == project_key(wait_for)
        )
        since = current.get("since") if same_wait else stamp
        record = {
            "id": resolve_id(args),
            "project": project,
            "status": status,
            "task": " ".join((args.task or "").split()),
            "wait_for": wait_for if status == "waiting" else "",
            "wait_for_id": wait_for_id if status == "waiting" else "",
            "resources": split_resources(args.resources),
            "since": since,
            "last_read": stamp,
            "heartbeat": stamp,
        }
        if same_wait and current.get("hold_until"):
            record["hold_until"] = current["hold_until"]
        if current:
            leaders = [item for item in leaders if item.get("id") != resolve_id(args)]
        leaders.append(record)
        append_event(lines, project, resolve_id(args), "join", f"{status} {record['task']}".strip())
        save_leaders(leaders)
        save_lines(lines)
    print(f"JOINED {project} {status}")
    print("TIP 挂监听：py -3 .dsh/team/board.py listen   （后台作业；收到 @你 的 say 或对方 done 就退出并通知你）")
    print("    有远程任务再挂闹钟：py -3 .dsh/team/board.py tick   （默认 1 小时打 TICK；工单先写盯行）")
    if status == "waiting" and wait_for_raw != wait_for:
        suffix = f" (id={wait_for_id})" if wait_for_id else ""
        print(f"WAIT-FOR {wait_for_raw} -> {wait_for}{suffix}")
    elif status == "waiting" and wait_for_raw.startswith("session-"):
        print(f"WARN wait-for 是 session id，但现在不在线: {wait_for_raw}；等它上线后按项目名等更稳")
    return 0


def cmd_beat(args):
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        current = find_leader(leaders, resolve_id(args))
        if current:
            touch(current)
        save_leaders(leaders)
        save_lines(lines)
    print("BEAT" if current else "ABSENT")
    return 0


def cmd_say(args):
    text = " ".join(args.text.split())
    if not text:
        print("NEED text")
        return 1
    target = (args.to or "").strip()
    me = resolve_id(args)
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        if target and project_key(target) != "all":
            hits = match_leaders(leaders, target, exclude_id=me)
            if len(hits) > 1:
                save_leaders(leaders)
                save_lines(lines)
                print(f"AMBIGUOUS --to {target} 对上 {len(hits)} 个人，按名字喊会叫错，请改用 id：")
                for item in hits:
                    print(f"  {item.get('project')} | id={item.get('id')}")
                return 2
            if not hits:
                print(f"WARN --to {target} 现在不在线，留言仍写进房间，等它上线按名字仍能收到。")
        payload = f"to={target} {text}" if target else text
        current = find_leader(leaders, me)
        project = current.get("project") if current else "-"
        if current:
            touch(current)
        append_event(lines, project, me, "say", payload)
        save_leaders(leaders)
        save_lines(lines)
    print("SAID")
    return 0


def cmd_done(args):
    project = args.project.strip()
    if not project:
        print("NEED project")
        return 1
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        current = find_leader(leaders, resolve_id(args))
        if current:
            touch(current)
        append_event(lines, project, resolve_id(args), "done", "")
        save_leaders(leaders)
        save_lines(lines)
    print(f"DONE {project}")
    return 0


def cmd_leave(args):
    reason = " ".join((args.reason or "").split()) or "leave"
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        current = find_leader(leaders, resolve_id(args))
        if current:
            leaders = [item for item in leaders if item.get("id") != resolve_id(args)]
            append_event(lines, current.get("project"), resolve_id(args), "leave", reason)
        save_leaders(leaders)
        save_lines(lines)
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


def cmd_whoami(args):
    print(resolve_id(args))
    return 0


def say_targets(text):
    """say 的 to=xxx 前缀；没写就是广播。"""
    match = re.match(r"^to=(\S+)\s+", text or "")
    return match.group(1) if match else ""


def say_is_to(text, project, agent_id):
    target = say_targets(text)
    if not target:
        return True
    key = project_key(target)
    return key in (project_key(project), "all", project_key(agent_id))


def unread_events(lines, project, agent_id, after, kind="say"):
    found = []
    for line in lines:
        event = parse_event(line)
        if not event or event["time"] <= after:
            continue
        if kind and event["kind"] != kind:
            continue
        if event["kind"] == "say" and not say_is_to(event["text"], project, agent_id):
            continue
        found.append(event)
    return found


def cmd_read(args):
    with RoomLock():
        leaders = load_leaders()
        lines = load_lines()
        leaders, lines = sweep(leaders, lines)
        unread = 0
        latest = []
        if resolve_id(args):
            current = find_leader(leaders, resolve_id(args))
            if current:
                try:
                    since = parse_time(current.get("last_read") or current.get("since") or "")
                except ValueError:
                    since = datetime.now()
                events = unread_events(lines, current.get("project"), resolve_id(args), since)
                unread = len(events)
                latest = [event["raw"] for event in events[-3:]]
                current["last_read"] = now_text()
                touch(current)
        save_leaders(leaders)
        save_lines(lines)
        tail = lines[-40:]
    print("ONLINE")
    print("\n".join(format_online(leaders)))
    print(f"UNREAD {unread}" + (" (to-you)" if unread else ""))
    for raw in latest:
        print(f"  {raw}")
    print("ROOM")
    print("\n".join(tail) if tail else "(空)")
    return 0


def later_events(lines, project, kind, after):
    """按项目名或 session id 匹配事件；两者任一相等即算（wait 写 id 也不会永远等不到 done）。"""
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


def cmd_wait(args):
    project = args.project.strip()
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
            current = find_leader(leaders, resolve_id(args))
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


def addressed_to(event, agent_id, project=None):
    if not event or event["kind"] != "say" or event["id"] == agent_id:
        return False
    text = event["text"]
    match = re.match(r"^to=(\S+)\s+", text or "")
    if not match:
        return True
    target = match.group(1)
    key = project_key(target)
    return key in (project_key(agent_id), project_key(project or ""), "all")


def fresh_say(event, say_after, skip_equal, printed):
    if not event or event["raw"] in printed:
        return False
    if event["time"] < say_after:
        return False
    if skip_equal and event["time"] == say_after:
        return False
    return True


def listen_until(args, timeout, quiet="TIMEOUT", hold_say=False):
    interval = args.interval if args.interval is not None else POLL
    beat_every = args.beat if args.beat is not None else BEAT_EVERY
    if beat_every <= 0 or beat_every >= int(STALE.total_seconds()):
        print("NEED beat under 45 minutes")
        return 1
    deadline = time.time() + timeout
    next_beat = time.time()
    say_after = None
    skip_equal = True
    printed = set()
    while True:
        with RoomLock():
            leaders = load_leaders()
            lines = load_lines()
            leaders, lines = sweep(leaders, lines)
            current = find_leader(leaders, resolve_id(args))
            if not current:
                save_leaders(leaders)
                save_lines(lines)
                print("ABSENT", flush=True)
                return 1
            #-------------#
            # 门铃死了再挂，空档里的留言也要补：游标取 max(last_alarm, last_read, since)
            #-------------#
            if say_after is None:
                marks = [
                    current.get("last_alarm"),
                    current.get("last_read"),
                    current.get("since"),
                ]
                parsed = []
                for mark in marks:
                    try:
                        parsed.append(parse_time(mark or ""))
                    except ValueError:
                        pass
                say_after = max(parsed) if parsed else datetime.now()
            if time.time() >= next_beat:
                touch(current)
                next_beat = time.time() + beat_every
            says = []
            project_name = current.get("project") if current else ""
            for line in lines:
                event = parse_event(line)
                if not fresh_say(event, say_after, skip_equal, printed):
                    continue
                if addressed_to(event, resolve_id(args), project_name):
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
        if says:
            for event in says:
                print(f"SAY {event['raw']}", flush=True)
                printed.add(event["raw"])
            if not hold_say:
                return 0
            say_after = max(event["time"] for event in says)
            skip_equal = False
            if time.time() >= deadline:
                return 3
        if done:
            stamp = done[-1]["time"].strftime("%Y-%m-%d %H:%M:%S")
            print(f"READY project={wait_for} at {stamp}", flush=True)
            return 0
        if time.time() >= deadline:
            print(f"{quiet} listen still quiet", flush=True)
            return 3
        time.sleep(interval)


def cmd_listen(args):
    timeout = args.timeout if args.timeout is not None else WAIT_MAX
    me = resolve_id(args)
    if not bell_acquire(me):
        print(f"ALREADY 门铃还在响（id={me}），同时只挂一条。")
        return 1
    try:
        return listen_until(args, timeout, quiet="TIMEOUT")
    finally:
        bell_release(me)


def cmd_tick(args):
    """闹钟：有远程任务才挂。到点打 TICK 退出，用作业完成通知把人叫醒。"""
    timeout = args.timeout if args.timeout is not None else TICK_EVERY
    interval = args.interval if args.interval is not None else TICK_POLL
    beat_every = args.beat if args.beat is not None else BEAT_EVERY
    if timeout <= 0 or interval <= 0:
        print("NEED positive timeout and interval")
        return 1
    if beat_every <= 0 or beat_every >= int(STALE.total_seconds()):
        print("NEED beat under 45 minutes")
        return 1
    me = resolve_id(args)
    if not bell_acquire(me, "tick"):
        print(f"ALREADY 闹钟还在走（id={me}），同时只挂一条。")
        return 1
    try:
        deadline = time.time() + timeout
        next_beat = time.time()
        while True:
            with RoomLock():
                leaders = load_leaders()
                lines = load_lines()
                leaders, lines = sweep(leaders, lines)
                current = find_leader(leaders, me)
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
            left = deadline - time.time()
            if left <= 0:
                print(f"TICK {int(timeout)}s 到点", flush=True)
                return 0
            time.sleep(min(interval, max(1, left)))
    finally:
        bell_release(me, "tick")


def cmd_watch(args):
    cycle = args.timeout if args.timeout is not None else WAIT_MAX
    total = args.max if args.max is not None else WATCH_MAX
    if cycle <= 0 or total <= 0:
        print("NEED positive timeout and max")
        return 1
    me = resolve_id(args)
    if not bell_acquire(me):
        print(f"ALREADY 门铃还在响（id={me}），同时只挂一条。")
        return 1
    try:
        end = time.time() + total
        while True:
            left = end - time.time()
            if left <= 0:
                print("TIMEOUT watch still quiet", flush=True)
                return 3
            code = listen_until(
                args, max(1, int(min(cycle, left))), quiet="CHECK", hold_say=True
            )
            if code != 3:
                return code
            if time.time() >= end:
                print("TIMEOUT watch still quiet", flush=True)
                return 3
    finally:
        bell_release(me)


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

    beat = sub.add_parser("beat")
    beat.add_argument("--id", default=None)
    beat.set_defaults(func=cmd_beat)

    say = sub.add_parser("say")
    say.add_argument("--id", default=None)
    say.add_argument("--text", required=True)
    say.add_argument("--to", default="")
    say.set_defaults(func=cmd_say)

    who = sub.add_parser("whoami")
    who.set_defaults(func=cmd_whoami)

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
