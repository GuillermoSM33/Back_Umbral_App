import os
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_register_and_login():
    username = "testuser"
    email = "testuser@example.com"
    password = "testpass123"

    # Clean up if exists - this is a simple test and assumes isolated DB in dev
    resp = client.post("/api/v1/auth/register", json={"username": username, "email": email, "password": password})
    if resp.status_code == 400:
        # user already exists; continue to login
        assert "already exists" in resp.text
    else:
        assert resp.status_code in (200, 201)

    # Login with username
    resp = client.post("/api/v1/auth/login", data={"username": username, "password": password})
    assert resp.status_code == 200
    body = resp.json()
    assert "access_token" in body
