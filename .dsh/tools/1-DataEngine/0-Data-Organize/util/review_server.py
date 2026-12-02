"""
# @Author: Yullin
# @Date: 2026-12-01
# @Description: 变化检测人审小服务：逐张看 review 三批图，F 键把「需人工标注」的对移进 manual/vismask/
# @Command: python util/review_server.py --root <review 根目录>
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import shutil
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

ROOT_DEFAULT = r"/path/to/data\1-ChangeDetect\1-BuildingChange\toclean\20261127\dsample_car\_work\review"


def _parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="变化检测人审小服务：逐张看 review 三批图，F 键标记需人工标注的对")
    p.add_argument("--root", default=ROOT_DEFAULT,
                   help="review 根目录，内含 1-fit/2-fixed/3-wrong（默认这台机器当前票的路径）")
    p.add_argument("--host", default="127.0.0.1", help="监听地址，默认只监听本机")
    p.add_argument("--port", type=int, default=8811, help="端口，默认 8811")
    return p.parse_args(argv)


ARGS = _parse_args()
ROOT = os.path.abspath(ARGS.root)
HOST = ARGS.host
PORT = ARGS.port
DIRS = ("1-fit", "2-fixed", "3-wrong")
MANUAL_DIR = os.path.join(ROOT, "manual", "vismask")
MARKED_CSV = os.path.join(MANUAL_DIR, "marked.csv")
MARKED_HEADER = ["name", "来源目录", "时间"]
NAME_RE = re.compile(r"^\d+_[^\\/:*?\"<>|]+\.jpg$")

PAGE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>review 人审</title>
<style>
  html,body{margin:0;height:100%;background:#15171a;color:#e6e6e6;
            font:14px/1.5 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
  #bar{display:flex;gap:12px;align-items:center;padding:10px 14px;background:#1e2126;
       border-bottom:1px solid #2c3037}
  select{background:#2a2e35;color:#e6e6e6;border:1px solid #3a3f47;border-radius:4px;
         padding:4px 8px;font-size:14px}
  #wrap{height:calc(100% - 96px);display:flex;align-items:center;justify-content:center;
        overflow:hidden;padding:8px}
  img{max-width:100%;max-height:100%;object-fit:contain;background:#000}
  #foot{height:56px;display:flex;gap:18px;align-items:center;justify-content:center;
        background:#1e2126;border-top:1px solid #2c3037;font-size:14px}
  kbd{background:#2a2e35;border:1px solid #3a3f47;border-bottom-width:2px;border-radius:4px;
      padding:1px 6px;font-family:inherit}
  #msg{color:#7fd67f;min-width:220px}
  .warn{color:#e0a03a}
</style>
</head>
<body>
<div id="bar">
  <label>目录 <select id="dir"></select></label>
  <span id="msg"></span>
</div>
<div id="wrap"><img id="pic" alt=""></div>
<div id="foot">
  <span id="stat">加载中…</span>
  <span><kbd>A</kbd> 上一张</span>
  <span><kbd>D</kbd> 下一张</span>
  <span><kbd>F</kbd> 需人工标注</span>
</div>
<script>
const DIRS = __DIRS__;
const sel = document.getElementById('dir');
const pic = document.getElementById('pic');
const stat = document.getElementById('stat');
const msg = document.getElementById('msg');
let files = [], idx = 0, dir = DIRS[0], busy = false;

for (const d of DIRS) {
  const o = document.createElement('option');
  o.value = d; o.textContent = d; sel.appendChild(o);
}

function setMsg(t, bad) {
  msg.textContent = t || '';
  msg.className = bad ? 'warn' : '';
  if (t) setTimeout(() => { if (msg.textContent === t) msg.textContent = ''; }, 4000);
}

function render() {
  if (!files.length) {
    pic.removeAttribute('src');
    stat.textContent = '0 / 0 · ' + dir + ' · A 上一张 / D 下一张 / F 需人工标注';
    return;
  }
  if (idx < 0) idx = 0;
  if (idx > files.length - 1) idx = files.length - 1;
  pic.src = '/img?dir=' + encodeURIComponent(dir) + '&name=' + encodeURIComponent(files[idx]);
  stat.textContent = '第 ' + (idx + 1) + ' / 共 ' + files.length + ' 张 · ' + dir
                   + ' · A 上一张 / D 下一张 / F 需人工标注';
}

async function load(d) {
  dir = d; sel.value = d;
  const r = await fetch('/api/list?dir=' + encodeURIComponent(d));
  const j = await r.json();
  files = j.files || [];
  idx = 0;
  if (j.error) setMsg(j.error, true);
  render();
}

function step(n) {
  if (!files.length) return;
  idx += n;
  if (idx < 0) idx = files.length - 1;
  if (idx > files.length - 1) idx = 0;
  render();
}

async function mark() {
  if (!files.length || busy) return;
  busy = true;
  const name = files[idx];
  try {
    const r = await fetch('/api/mark', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dir: dir, name: name })
    });
    const j = await r.json();
    if (!r.ok || !j.ok) { setMsg('标记失败：' + (j.error || r.status), true); return; }
    files.splice(idx, 1);
    if (idx > files.length - 1) idx = files.length - 1;
    setMsg('已移出：' + name + '（剩 ' + files.length + ' 张）');
    render();
  } catch (e) {
    setMsg('标记失败：' + e, true);
  } finally {
    busy = false;
  }
}

sel.addEventListener('change', () => load(sel.value));
document.addEventListener('keydown', (ev) => {
  if (ev.ctrlKey || ev.altKey || ev.metaKey) return;
  const k = ev.key.toLowerCase();
  if (k === 'a' || ev.key === 'ArrowLeft') { ev.preventDefault(); step(-1); }
  else if (k === 'd' || ev.key === 'ArrowRight') { ev.preventDefault(); step(1); }
  else if (k === 'f') { ev.preventDefault(); mark(); }
});
load(dir);
</script>
</body>
</html>
"""


def list_batch(name: str) -> list[str]:
    path = os.path.join(ROOT, name)
    if not os.path.isdir(path):
        return []
    return sorted(f for f in os.listdir(path) if f.lower().endswith(".jpg") and os.path.isfile(os.path.join(path, f)))


def safe_name(name: str) -> bool:
    return bool(name) and NAME_RE.match(name) is not None and os.path.basename(name) == name


def append_marked(name: str, source: str) -> None:
    os.makedirs(MANUAL_DIR, exist_ok=True)
    new = not os.path.isfile(MARKED_CSV)
    with open(MARKED_CSV, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(MARKED_HEADER)
        w.writerow([name, source, time.strftime("%Y-%m-%d %H:%M:%S")])


class Handler(BaseHTTPRequestHandler):
    server_version = "review-server/1.0"

    def log_message(self, fmt, *args):  # 安静一点
        sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: dict) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            body = PAGE.replace("__DIRS__", json.dumps(list(DIRS), ensure_ascii=False)).encode("utf-8")
            self._send(200, body, "text/html; charset=utf-8")
            return
        if u.path == "/api/list":
            d = (q.get("dir") or [""])[0]
            if d not in DIRS:
                self._json(400, {"files": [], "error": "dir 只能是 " + " / ".join(DIRS)})
                return
            self._json(200, {"dir": d, "files": list_batch(d)})
            return
        if u.path == "/img":
            d = (q.get("dir") or [""])[0]
            name = (q.get("name") or [""])[0]
            if d not in DIRS or not safe_name(name):
                self._json(400, {"error": "bad dir/name"})
                return
            p = os.path.join(ROOT, d, name)
            if not os.path.isfile(p):
                self._json(404, {"error": "not found"})
                return
            with open(p, "rb") as f:
                data = f.read()
            self._send(200, data, "image/jpeg")
            return
        self._json(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        if u.path != "/api/mark":
            self._json(404, {"error": "not found"})
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            payload = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except Exception as e:
            self._json(400, {"error": "bad json: %s" % e})
            return
        d = str(payload.get("dir") or "")
        name = str(payload.get("name") or "")
        if d not in DIRS or not safe_name(name):
            self._json(400, {"ok": False, "error": "bad dir/name"})
            return
        src = os.path.join(ROOT, d, name)
        dst = os.path.join(MANUAL_DIR, name)
        if not os.path.isfile(src):
            self._json(404, {"ok": False, "error": "源文件不在：%s/%s" % (d, name)})
            return
        if os.path.exists(dst):
            self._json(409, {"ok": False, "error": "目标已存在：%s" % name})
            return
        os.makedirs(MANUAL_DIR, exist_ok=True)
        shutil.move(src, dst)
        append_marked(name, d)
        self._json(200, {"ok": True, "name": name, "from": d, "to": MANUAL_DIR})


def main() -> int:
    if not os.path.isdir(ROOT):
        print("图根不存在：%s" % ROOT, file=sys.stderr)
        return 2
    os.makedirs(MANUAL_DIR, exist_ok=True)
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    print("review-server on http://%s:%d" % (HOST, PORT), flush=True)
    for d in DIRS:
        print("  %s: %d" % (d, len(list_batch(d))), flush=True)
    print("  manual/vismask: %d" % len([f for f in os.listdir(MANUAL_DIR) if f.lower().endswith(".jpg")]), flush=True)
    httpd.serve_forever()
    return 0


if __name__ == "__main__":
    sys.exit(main())
