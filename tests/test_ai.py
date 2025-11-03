from fastapi.testclient import TestClient
from main import app
import pytest


def fake_generate_feedback(guide_text, comments, tone=None, level=None, **kwargs):
    # Accept extra params (tone, level) to match the real helper signature
    return {
        "summary": "fake summary",
        "tips": ["tip1", "tip2"],
        "improved_content": guide_text + "\n\n[IMPROVED BY FAKE AI]"
    }


def test_preview_uses_ai_mock(monkeypatch):
    client = TestClient(app)
    # create user and get token (reuse helper pattern)
    username = "aiuser"
    email = "ai@example.com"
    password = "pass123"
    client.post("/api/v1/auth/register", json={"username": username, "email": email, "password": password})
    resp = client.post("/api/v1/auth/login", data={"username": username, "password": password})
    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # create guide
    resp = client.post("/api/v1/guides/", json={"title": "G", "content": "original"}, headers=headers)
    assert resp.status_code == 200
    gid = resp.json()["id"]

    # patch AI helper imported into the router module
    import Api.v1.routers.guide_router as gr
    monkeypatch.setattr(gr, "generate_feedback_or_fallback", fake_generate_feedback)

    # call preview (empty payload uses defaults)
    r = client.post(f"/api/v1/guides/{gid}/preview", json={}, headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["summary"] == "fake summary"
    assert "IMPROVED BY FAKE AI" in body["improved_content"]
