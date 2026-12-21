"""
# @Author: Yullin
# @Date: 2026-12-21
# @Description: 本机审阅服务 HTTP 适配器：回环绑定、Host/Origin 校验与受限 GET/POST。
"""

from __future__ import annotations

import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable


_MAX_BODY = 8 * 1024 * 1024
_GET_PAGES = {"/review": "review.html", "/editor": "editor.html"}
_POST_ROUTES = {"/review", "/edit"}


def make_server(
    web: Path,
    handle: Callable[[str, dict[str, Any]], Any],
    port: int = 0,
) -> ThreadingHTTPServer:
    token = secrets.token_urlsafe(32)
    lock = threading.Lock()
    web_dir = Path(web)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def log_request(self, code: Any = "-", size: Any = "-") -> None:
            return

        def log_error(self, fmt: str, *args: Any) -> None:
            return

        def send_error(self, code: int, message: str | None = None, explain: str | None = None) -> None:
            self._json(code, {"error": "请求无效"})

        def do_GET(self) -> None:
            if not self._host_ok():
                self._json(403, {"error": "主机不被允许"})
                return
            if not self._origin_ok(required=False):
                self._json(403, {"error": "来源不被允许"})
                return
            path = self.path
            name = _GET_PAGES.get(path)
            if name is None:
                self._json(404, {"error": "页面不存在"})
                return
            try:
                html = (web_dir / name).read_text(encoding="utf-8")
                theme = (web_dir / "theme.css").read_text(encoding="utf-8")
            except OSError:
                self._json(404, {"error": "页面不存在"})
                return
            except UnicodeError:
                self._json(500, {"error": "页面无法读取"})
                return
            body = html.replace("/*__THEME__*/", theme).replace("__TOKEN__", token)
            self._bytes(200, "text/html; charset=utf-8", body.encode("utf-8"))

        def do_POST(self) -> None:
            if not self._host_ok():
                self._json(403, {"error": "主机不被允许"})
                return
            if not self._origin_ok(required=True):
                self._json(403, {"error": "来源不被允许"})
                return
            path = self.path
            if path not in _POST_ROUTES:
                self._json(404, {"error": "接口不存在"})
                return
            given = self.headers.get("X-Task", "")
            if not given or not secrets.compare_digest(given, token):
                self._json(403, {"error": "无权访问"})
                return
            raw = self._read_body()
            if raw is None:
                return
            try:
                form = json.loads(raw.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError):
                self._json(400, {"error": "请求体无效"})
                return
            if not isinstance(form, dict):
                self._json(400, {"error": "请求体无效"})
                return
            try:
                with lock:
                    result = handle(path, form)
                payload = json.dumps(result, ensure_ascii=False).encode("utf-8")
            except ValueError as exc:
                self._json(400, {"error": str(exc)})
                return
            except Exception:
                self._json(500, {"error": "处理失败"})
                return
            self._bytes(200, "application/json; charset=utf-8", payload)

        def _expected_host(self) -> str:
            return f"127.0.0.1:{self.server.server_port}"

        def _expected_origin(self) -> str:
            return f"http://{self._expected_host()}"

        def _host_ok(self) -> bool:
            host = (self.headers.get("Host") or "").strip()
            return host == self._expected_host()

        def _origin_ok(self, required: bool) -> bool:
            origin = (self.headers.get("Origin") or "").strip()
            if not origin:
                return not required
            return origin == self._expected_origin()

        def _read_body(self) -> bytes | None:
            length_raw = self.headers.get("Content-Length")
            if length_raw is None:
                self._json(400, {"error": "请求体无效"})
                return None
            try:
                length = int(length_raw)
            except ValueError:
                self._json(400, {"error": "请求体无效"})
                return None
            if length < 0:
                self._json(400, {"error": "请求体无效"})
                return None
            if length > _MAX_BODY:
                self._json(413, {"error": "请求体过大"})
                return None
            return self.rfile.read(length)

        def _json(self, code: int, obj: dict[str, str]) -> None:
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self._bytes(code, "application/json; charset=utf-8", raw)

        def _bytes(self, code: int, content_type: str, body: bytes) -> None:
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, private")
            self.send_header("Pragma", "no-cache")
            self.send_header("Expires", "0")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Connection", "close")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)
