"""Vercel serverless function: POST /api/ask {"question": "..."} -> the assistant's reply as JSON."""
from __future__ import annotations
import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mf_assistant.assistant import Assistant  # noqa: E402
from mf_assistant.config import CHUNKS_FILE  # noqa: E402
from mf_assistant.retriever import Retriever  # noqa: E402

MAX_QUESTION_CHARS = 500
_bot: Assistant | None = None


def bot() -> Assistant:
    global _bot  # built once per warm instance, reused across requests
    if _bot is None:
        _bot = Assistant(Retriever.from_file(CHUNKS_FILE))
    return _bot


class handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: dict) -> None:
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            question = str(json.loads(self.rfile.read(length) or b"{}").get("question", "")).strip()
        except (ValueError, json.JSONDecodeError):
            return self._send(400, {"error": "Send JSON like {\"question\": \"...\"}"})
        if not question:
            return self._send(400, {"error": "Please type a question."})
        if len(question) > MAX_QUESTION_CHARS:
            return self._send(400, {"error": f"Please keep questions under {MAX_QUESTION_CHARS} characters."})
        r = bot().ask(question)  # questions are not logged or stored
        self._send(200, {"kind": r.kind, "answer": r.text, "source": r.url, "updated": r.updated})

    def do_GET(self):
        self._send(200, {"ok": True, "usage": "POST {\"question\": \"...\"} to this URL"})
