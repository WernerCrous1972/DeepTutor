"""POST /login pauses an account after repeated wrong passwords."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

from deeptutor.services.auth import TokenPayload


@pytest.fixture
def clock(monkeypatch):
    from deeptutor.api.routers import auth as auth_router

    now = [1000.0]
    monkeypatch.setattr(auth_router, "_login_clock", lambda: now[0])
    return now


@pytest.fixture
def client(monkeypatch, clock):
    from deeptutor.api.routers import auth as auth_router

    monkeypatch.setattr(auth_router, "AUTH_ENABLED", True)
    monkeypatch.setattr(auth_router, "POCKETBASE_ENABLED", False)
    monkeypatch.setattr(auth_router, "PRIVATE_LOGIN_HOSTS", frozenset())
    monkeypatch.setattr(auth_router, "_login_failures", {})
    monkeypatch.setattr(auth_router, "create_token", lambda *a: "token")
    monkeypatch.setattr(auth_router, "get_user_info", lambda u: {})
    monkeypatch.setattr(
        auth_router,
        "authenticate",
        lambda u, p: (
            TokenPayload(username=u, role="user", user_id="u1")
            if u in {"alice", "bob"} and p == "right-password"
            else None
        ),
    )
    app = FastAPI()
    app.include_router(auth_router.router)
    return TestClient(app)


def _login(client, username="alice", password="wrong"):
    return client.post("/login", json={"username": username, "password": password})


def _lock(client, username="alice"):
    for _ in range(5):
        assert _login(client, username).status_code == 401


def test_sixth_attempt_is_refused_even_with_the_right_password(client):
    _lock(client)
    resp = _login(client, password="right-password")
    assert resp.status_code == 429
    assert resp.headers["retry-after"] == "300"
    assert "5 minutes" in resp.json()["detail"]
    assert "set-cookie" not in resp.headers


def test_login_works_again_after_the_pause(client, clock):
    _lock(client)
    clock[0] += 301
    assert _login(client, password="right-password").status_code == 200


def test_refused_attempts_do_not_extend_the_pause(client, clock):
    _lock(client)
    clock[0] += 200
    assert _login(client).status_code == 429
    clock[0] += 101
    assert _login(client, password="right-password").status_code == 200


def test_success_clears_earlier_failures(client):
    for _ in range(4):
        _login(client)
    assert _login(client, password="right-password").status_code == 200
    for _ in range(4):
        assert _login(client).status_code == 401
    assert _login(client, password="right-password").status_code == 200


def test_accounts_are_limited_separately(client):
    _lock(client, "alice")
    assert _login(client, "bob", "right-password").status_code == 200


def test_unknown_usernames_are_limited_the_same_way(client):
    _lock(client, "nobody")
    assert _login(client, "nobody").status_code == 429


def test_made_up_usernames_do_not_fill_memory(client, monkeypatch):
    from deeptutor.api.routers import auth as auth_router

    monkeypatch.setattr(auth_router, "_LOGIN_TRACKED_MAX", 10)
    _lock(client, "alice")
    for i in range(30):
        _login(client, f"made-up-{i}")
    assert len(auth_router._login_failures) <= 10
    assert _login(client, "alice").status_code == 429
