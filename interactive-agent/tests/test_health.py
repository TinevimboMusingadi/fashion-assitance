"""Test health endpoint (no API key required). Run: pytest tests/ -v"""
import os
import sys

# Ensure we can import from parent (interactive-agent)
_parent = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _parent not in sys.path:
    sys.path.insert(0, _parent)
os.chdir(_parent)

# Set a dummy key so config load doesn't fail when .env is missing
os.environ.setdefault("GEMINI_API_KEY", "test-key-for-health-test")

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health_returns_200():
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data.get("status") == "ok"
    assert "gemini" in data
    assert "playwright" in data


def test_health_has_expected_keys():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json().get("status") == "ok"
