"""Minimal HTTP callback server to capture OAuth code."""

from __future__ import annotations

from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Event, Thread
from urllib.parse import parse_qs, urlparse


class CallbackTimeoutError(RuntimeError):
    """Raised when auth callback is not received in time."""


@dataclass(slots=True)
class CallbackResult:
    code: str | None


class _CallbackRequestHandler(BaseHTTPRequestHandler):
    # Set by factory before handler is used.
    event: Event
    result: CallbackResult

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/callback":
            self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Not found")
            return

        params = parse_qs(parsed.query)
        code = params.get("code", [None])[0]
        self.result.code = code

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(
            b"<html><body><h2>Connexion reussie.</h2><p>Vous pouvez fermer cet onglet.</p></body></html>"
        )
        self.event.set()


class OAuthCallbackServer:
    def __init__(self, host: str, port: int) -> None:
        self._event = Event()
        self._result = CallbackResult(code=None)

        handler_cls = type(
            "CallbackHandler",
            (_CallbackRequestHandler,),
            {"event": self._event, "result": self._result},
        )
        self._server = HTTPServer((host, port), handler_cls)
        self._thread = Thread(target=self._server.serve_forever, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def wait_for_code(self, timeout: float) -> str:
        if not self._event.wait(timeout=timeout):
            raise CallbackTimeoutError("Timed out waiting for callback code")

        code = self._result.code
        if not code:
            raise CallbackTimeoutError("Callback received without authorization code")

        return code

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=2)
