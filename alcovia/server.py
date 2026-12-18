"""The HTTP layer: three routes and nothing else.

POST /tools/<name>  run one tool
GET  /tools         the tool list a model reads
POST /reset         original data back, action log emptied

Every answer under /tools is HTTP 200 carrying the envelope, because the
envelope is the contract: a refusal is a normal answer with ok=false. Only a
malformed body (400) or a path this service does not serve (404) is a non-200.
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from . import errors

MAX_BODY_BYTES = 1_000_000


def _envelope_error(code, message):
    return {"ok": False, "error": {"code": code, "message": message}}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    service = None

    def _send(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY_BYTES:
            raise ValueError("request body is too large")
        raw = self.rfile.read(length) if length else b""
        if not raw.strip():
            return {}
        return json.loads(raw)

    def _path(self):
        return urlparse(self.path).path.rstrip("/") or "/"

    def do_GET(self):
        path = self._path()
        if path == "/tools":
            return self._send(200, self.service.tools())
        if path == "/health":
            return self._send(200, {"ok": True, "data": {"status": "ok"}})
        return self._send(
            404,
            _envelope_error(errors.NOT_FOUND, f"No route for GET {path}."),
        )

    def do_POST(self):
        path = self._path()
        if path == "/reset":
            return self._send(200, self.service.reset())
        if path.startswith("/tools/"):
            name = path[len("/tools/") :]
            try:
                payload = self._read_json()
            except (ValueError, UnicodeDecodeError):
                return self._send(
                    400,
                    _envelope_error(
                        errors.INVALID_REQUEST,
                        "The request body must be valid JSON with caller_id, role and args.",
                    ),
                )
            return self._send(200, self.service.call(name, payload))
        return self._send(
            404,
            _envelope_error(errors.NOT_FOUND, f"No route for POST {path}."),
        )

    def log_message(self, fmt, *args):
        """Quiet by default; the service's own output is the startup line."""


def make_server(service, host="127.0.0.1", port=8000):
    handler = type("BoundHandler", (Handler,), {"service": service})
    server = ThreadingHTTPServer((host, port), handler)
    server.daemon_threads = True
    return server
