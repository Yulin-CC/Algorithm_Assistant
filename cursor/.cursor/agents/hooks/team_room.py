"""
# @Author: Yullin
# @Date: 2026-11-17
# @Description: 组长房间 hook。开场注入 AgentID，结束时退群（leave 顺手关掉门铃），不写 done
"""

import json
import os
import subprocess
import sys


def room_script():
    agents_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(agents_dir, "TeamLeader", "room.py")


def emit(text):
    json.dump({"additional_context": text}, sys.stdout, ensure_ascii=False)
    sys.stdout.write("\n")


def is_session_end(payload):
    if payload.get("hook_event_name") == "sessionEnd":
        return True
    return "duration_ms" in payload and "reason" in payload


def main():
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    session_id = str(payload.get("session_id") or payload.get("conversation_id") or "").strip()
    if is_session_end(payload):
        # 关对话 = 退群。leave 会顺手清掉门铃，不写 done：
        # 「这一轮结束」不等于「活交付了」，标 done 会让等的人以为可以接着下一道工序。
        if session_id:
            subprocess.run(
                [sys.executable, room_script(), "leave", "--id", session_id, "--reason", "sessionEnd"],
                check=False,
            )
        return
    if session_id:
        emit(
            f"组长房间：你的 AgentID 是 {session_id}（这就是你的电话号，别人按它找你）。"
            "登记、留言、挂门铃都用 py -3 .cursor/agents/TeamLeader/room.py，"
            "--id 必须用这个 id。没看到本句就先不登记，不要另编 id。"
            "接到活：join 之后挂一条后台 listen 当门铃；它只在有人 @你 或你等的人 done 时退出，安静不卸。"
            "退出后先把门铃挂回去，再 read。"
            "有远程任务再挂一条 tick（默认 1 小时）。TICK 之后先把闹钟挂回去，再看留言板和工单盯行；机器没停不要对用户出声。"
        )
        return
    emit("组长房间：这次没有注入 AgentID。本轮先不登记，不要另编 id。")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    try:
        main()
    except Exception:
        emit("组长房间：hook 失败，本轮先不登记。")
        sys.exit(0)
