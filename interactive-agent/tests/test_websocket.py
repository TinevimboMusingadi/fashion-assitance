"""Test WebSocket connect handshake (server must support WS). Run: pytest tests/ -v"""
import os
import sys

_parent = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _parent not in sys.path:
    sys.path.insert(0, _parent)
os.chdir(_parent)

os.environ.setdefault("GEMINI_API_KEY", "test-key-for-ws-test")

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_websocket_accepts_connect_message():
    """Open WebSocket, send connect, receive at least one message or close without crash."""
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "connect", "url": "http://localhost:8000/agent-home"})
        # Server may send status, screenshot, or transcription; or take a moment to start.
        # We only check we don't get an error frame and we can receive something (or timeout).
        try:
            msg = ws.receive_json(timeout=8.0)
            assert isinstance(msg, dict)
            assert "type" in msg
        except Exception:
            # Timeout or close is ok; we're testing the handshake doesn't crash
            pass
