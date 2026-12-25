"""
# @Author: Yullin
# @Date: 2026-12-21
# @Description: 本机框审阅和修订，原件只读，决定写到独立目录。
# @Command: py -3 visual_engine.py --dataset DATA --output OUT
"""
import argparse
import hashlib
import io
import json
import math
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image
from visual_page import PAGE


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def image_path(root, row):
    path = (root / row["image"]).resolve(strict=True)
    path.relative_to(root)
    if path.parent.name != "images" or path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".bmp", ".webp"):
        raise ValueError("图像路径无效")
    return path


def dataset_rows(root):
    for path in sorted((root / "images").iterdir()):
        if path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".bmp", ".webp"):
            continue
        label = (root / "jsons-bbox" / (path.stem + ".json")).resolve(strict=True)
        label.relative_to(root)
        shapes = json.loads(label.read_text(encoding="utf-8-sig"))["shapes"]
        for index, shape in enumerate(shapes):
            if shape.get("shape_type") != "rectangle":
                continue
            (a, b), (c, d) = shape["points"]
            yield dict(id=fingerprint([path.name, index, shape]), image="images/" + path.name,
                       label=shape["label"], index=index, xyxy=[min(a,c), min(b,d), max(a,c), max(b,d)],
                       decision="unsure", reason="人工检查")


class Review:
    def __init__(self, root, rows, output, source, demo=False):
        self.root = Path(root).resolve(strict=True)
        self.rows = {row["id"]: row for row in rows}
        if not rows or len(self.rows) != len(rows):
            raise ValueError("没有可审阅的矩形框或 ID 重复")
        self.demo = demo
        folder = Path(output).resolve()
        if folder.is_relative_to(self.root):
            raise ValueError("审阅输出必须位于数据集之外")
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "human.json"
        key = fingerprint([source, rows, demo])
        self.state = dict(source=key, revision=0, choices={}, complete=False)
        if self.path.exists():
            saved = json.loads(self.path.read_text(encoding="utf8"))
            if saved["source"] != key:
                raise ValueError("数据或审核结果已变，请换新审阅目录")
            self.state = saved
            self.validate()

    def check(self, key, choice):
        row = self.rows[key]
        action = choice["action"]
        if action == "remove" and row["decision"] != "reject":
            raise ValueError("仅可批准删除误检候选")
        if action not in ("keep", "remove", "revise"):
            raise ValueError("无效操作")
        if action == "revise":
            coords = choice["xyxy"]
            if not isinstance(coords, list) or not all(type(n) in (int, float) and math.isfinite(n) for n in coords):
                raise ValueError("坐标无效")
            a, b, c, d = coords
            with Image.open(image_path(self.root, row)) as im:
                if not (0 <= a < c <= im.width and 0 <= b < d <= im.height):
                    raise ValueError("请在图像范围内重画有效框")

    def validate(self):
        for key, choice in self.state["choices"].items():
            self.check(key, choice)
        if self.state["complete"] and self.state["choices"].keys() != self.rows.keys():
            raise ValueError("尚有待审项")

    def submit(self, endpoint, form):
        old = self.state
        if old["complete"] or form["revision"] != old["revision"]:
            raise ValueError("已完成或页面过期，请刷新")
        choices = old["choices"].copy()
        if endpoint == "/choice":
            key = form["id"]
            choice = dict(action=form["action"])
            if choice["action"] == "revise":
                choice["xyxy"] = form["xyxy"]
            self.check(key, choice)
            choices[key] = choice
        elif endpoint != "/finish" or choices.keys() != self.rows.keys():
            raise ValueError("请逐项完成审阅")
        state = dict(old, choices=choices, revision=old["revision"]+1, complete=endpoint == "/finish")
        lock = self.path.with_suffix(".lock")
        lock.touch(exist_ok=False)
        try:
            disk = json.loads(self.path.read_text(encoding="utf8")) if self.path.exists() else None
            if disk != old and (disk is not None or old["revision"]):
                raise ValueError("另一个会话已修改结果，请重新启动审阅")
            tmp = self.path.with_suffix(".partial")
            with tmp.open("x", encoding="utf8") as out:
                json.dump(state, out, ensure_ascii=False, indent=2)
            tmp.replace(self.path)
            self.state = state
        finally:
            lock.unlink()


def server(review):
    writes = threading.Lock()
    token = secrets.token_urlsafe(32)
    page = PAGE.replace("__REVIEW_TOKEN__", token)

    class Handler(BaseHTTPRequestHandler):
        def send(self, content, mime="application/json", status=200):
            if mime == "application/json":
                content = json.dumps(content).encode()
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(content)

        def dispatch(self):
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                return self.send_error(403)
            if self.command == "POST":
                if self.headers.get("X-Review") != token:
                    return self.send_error(403)
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 4096:
                    return self.send_error(400)
                form = json.loads(self.rfile.read(size))
                with writes:
                    review.submit(self.path, form)
            elif self.path == "/":
                return self.send(page.encode(), "text/html; charset=utf-8")
            elif self.path.startswith("/image/"):
                row = review.rows[self.path[7:]]
                with Image.open(image_path(review.root, row)) as im:
                    buf = io.BytesIO()
                    im.convert("RGB").save(buf, "PNG")
                return self.send(buf.getvalue(), "image/png")
            elif self.path != "/state":
                return self.send_error(404)
            self.send(dict(review.state, rows=list(review.rows.values()), demo=review.demo))

        def do_GET(self):
            try:
                self.dispatch()
            except (ValueError, OSError, TypeError, KeyError, OverflowError) as exc:
                self.send(dict(error=str(exc)), status=400)

        do_POST = do_GET

    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)


def serve(review, browser=True):
    with server(review) as http:
        url = f"http://127.0.0.1:{http.server_port}/"
        print(url, flush=True)
        if browser:
            webbrowser.open(url)
        http.serve_forever()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    root = args.dataset.resolve(strict=True)
    rows = list(dataset_rows(root))
    source = {}
    for row in rows:
        if row["image"] not in source:
            path = image_path(root, row)
            source[row["image"]] = [str(path), hashlib.sha256(path.read_bytes()).hexdigest()]
    serve(Review(root, rows, args.output, source), not args.no_browser)


if __name__ == "__main__":
    main()
