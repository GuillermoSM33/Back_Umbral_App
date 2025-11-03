import time
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def register_and_get_token(username: str, email: str, password: str):
    client.post("/api/v1/auth/register", json={"username": username, "email": email, "password": password})
    resp = client.post("/api/v1/auth/login", data={"username": username, "password": password})
    assert resp.status_code == 200
    return resp.json()["access_token"]


def test_events_pagination_and_create():
    token = register_and_get_token("evuser", "ev@example.com", "pass123")
    headers = {"Authorization": f"Bearer {token}"}
    # create event
    ev = {
        "title": "Test Event",
        "description": "desc",
        "start_date": "2025-11-01T00:00:00",
        "end_date": "2025-11-02T00:00:00",
    }
    resp = client.post("/api/v1/events/", json=ev, headers=headers)
    assert resp.status_code == 200
    # list with pagination
    resp = client.get("/api/v1/events/?limit=1&offset=0")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_guides_and_background_job():
    token = register_and_get_token("guser", "g@example.com", "pass123")
    headers = {"Authorization": f"Bearer {token}"}
    # create guide
    g = {"title": "Guide 1", "content": "Initial"}
    resp = client.post("/api/v1/guides/", json=g, headers=headers)
    assert resp.status_code == 200
    guide_id = resp.json()["id"]
    # add comment
    resp = client.post(f"/api/v1/guides/{guide_id}/comments", json={"content": "Nice tip"}, headers=headers)
    assert resp.status_code == 200
    # trigger generate
    resp = client.post("/api/v1/guides/generate", headers=headers)
    assert resp.status_code == 200
    job = resp.json()["job_id"]
    # poll job
    for _ in range(10):
        r = client.get(f"/api/v1/guides/jobs/{job}")
        assert r.status_code == 200
        if r.json().get("status") == "completed":
            break
        time.sleep(0.2)
    assert r.json().get("status") == "completed"


def test_notifications():
    token = register_and_get_token("nuser", "n@example.com", "pass123")
    headers = {"Authorization": f"Bearer {token}"}
    # send broadcast
    resp = client.post("/api/v1/notifications/send?title=Hello&body=World", headers=headers)
    assert resp.status_code == 200
    nid = resp.json()["id"]
    # list
    resp = client.get("/api/v1/notifications/", headers=headers)
    assert resp.status_code == 200
    # mark read
    resp = client.patch(f"/api/v1/notifications/{nid}/read", headers=headers)
    assert resp.status_code == 200
