"""Lightweight local HTTP endpoint for Context Monster.

Accepts token-usage updates via POST and returns current state via GET.
When a ``SessionManager`` is attached to the server instance, updates
are routed to the correct per-app session.
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from .state import load_state, reset_state, update_state


class ContextMonsterHandler(BaseHTTPRequestHandler):
    server_version = "ContextMonster/0.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        if getattr(self.server, "quiet", False):
            return
        super().log_message(fmt, *args)

    # -- helpers -----------------------------------------------------------

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        data = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(data)

    def _session_mgr(self) -> Any:
        return getattr(self.server, "session_manager", None)

    # -- HTTP verbs --------------------------------------------------------

    def do_OPTIONS(self) -> None:
        self._send_json(204, {})

    def do_GET(self) -> None:
        if self.path in {"/", "/health"}:
            self._send_json(200, {"ok": True, "service": "context-monster"})
            return
        if self.path in {"/usage", "/v1/usage"}:
            mgr = self._session_mgr()
            if mgr and mgr.active_app:
                self._send_json(200, mgr.load_session(mgr.active_app))
            else:
                self._send_json(200, load_state())
            return
        self._send_json(404, {"ok": False, "error": "not_found"})

    def do_POST(self) -> None:
        if self.path in {"/reset", "/v1/reset"}:
            self._send_json(200, reset_state())
            return
        if self.path not in {"/usage", "/v1/usage"}:
            self._send_json(404, {"ok": False, "error": "not_found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8") or "{}")

            mgr = self._session_mgr()
            app_name = payload.get("app")

            if mgr and app_name and mgr.is_tracked(app_name):
                # Route to a specific app session
                state = mgr.update_session(
                    app_name,
                    tokens=payload.get("tokens"),
                    limit=payload.get("limit"),
                    model_name=payload.get("model"),
                    source=payload.get("source", "http"),
                    exact=payload.get("exact", False),
                    task=payload.get("task"),
                )
            elif mgr and mgr.active_app:
                # Route to the currently active app session
                state = mgr.update_session(
                    mgr.active_app,
                    tokens=payload.get("tokens"),
                    limit=payload.get("limit"),
                    model_name=payload.get("model"),
                    source=payload.get("source", "http"),
                    exact=payload.get("exact", False),
                    task=payload.get("task"),
                )
            else:
                # Fallback to global state
                state = update_state(
                    tokens=payload.get("tokens"),
                    limit=payload.get("limit"),
                    model_name=payload.get("model"),
                    source=payload.get("source", "http"),
                    exact=payload.get("exact", False),
                    task=payload.get("task"),
                )

            self._send_json(200, {"ok": True, "state": state})
        except Exception as exc:
            self._send_json(400, {"ok": False, "error": str(exc)})


def make_server(port: int, quiet: bool = True) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), ContextMonsterHandler)
    server.quiet = quiet  # type: ignore[attr-defined]
    return server


def serve(port: int, quiet: bool = False) -> None:
    server = make_server(port, quiet=quiet)
    try:
        server.serve_forever()
    finally:
        server.server_close()
