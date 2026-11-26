"""End-to-end authentication API tests."""
from __future__ import annotations

from app.database.session import SessionLocal
from app.models.entities import PasswordResetToken, RefreshToken, User, UserProfile


def _err(resp):
    return resp.json().get("error", {})


def test_register_creates_user_profile_and_tokens(client):
    resp = client.post(
        "/api/auth/register",
        json={"email": "New.User@Example.com", "password": "Strong1234", "full_name": "New User"},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"] and data["refresh_token"] and data["expires_in"] > 0
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == "new.user@example.com").one()
        assert user.password_hash.startswith("$argon2")
        assert "Strong1234" not in user.password_hash
        assert db.query(UserProfile).filter(UserProfile.user_id == user.id).one()
        assert db.query(RefreshToken).filter(RefreshToken.user_id == user.id).count() == 1


def test_register_rejects_duplicate_email(client, make_user):
    user = make_user(email="duplicate@example.com")
    resp = client.post(
        "/api/auth/register",
        json={"email": user["email"].upper(), "password": "Strong1234", "full_name": "Other"},
    )
    assert resp.status_code == 409
    assert _err(resp)["code"] == "email_exists"


def test_register_rejects_weak_password_and_short_name(client):
    resp = client.post(
        "/api/auth/register",
        json={"email": "weak@example.com", "password": "letters_only", "full_name": "A"},
    )
    assert resp.status_code == 422
    assert _err(resp)["code"] == "validation_error"


def test_login_success_and_failures(client, make_user):
    user = make_user(password="Login1234")
    ok = client.post("/api/auth/login", json={"email": user["email"], "password": "Login1234"})
    assert ok.status_code == 200 and ok.json()["access_token"]

    wrong = client.post("/api/auth/login", json={"email": user["email"], "password": "Wrong1234"})
    assert wrong.status_code == 401 and _err(wrong)["code"] == "invalid_credentials"
    unknown = client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "Wrong1234"})
    assert unknown.status_code == 401 and _err(unknown)["code"] == "invalid_credentials"


def test_protected_route_requires_valid_access_token(client, make_user):
    user = make_user()
    assert client.get("/api/users/me").status_code == 401
    assert client.get("/api/users/me", headers={"Authorization": "Bearer garbage.token"}).status_code == 401
    # A refresh token must not authenticate a normal API request.
    resp = client.get(
        "/api/users/me",
        headers={"Authorization": f"Bearer {user['tokens']['refresh_token']}"},
    )
    assert resp.status_code == 401


def test_refresh_rotates_token_and_revokes_old_one(client, make_user):
    user = make_user()
    old = user["tokens"]["refresh_token"]
    first = client.post("/api/auth/refresh", json={"refresh_token": old})
    assert first.status_code == 200
    new = first.json()["refresh_token"]
    assert new != old
    replay = client.post("/api/auth/refresh", json={"refresh_token": old})
    assert replay.status_code == 401 and _err(replay)["code"] == "invalid_refresh_token"
    assert client.post("/api/auth/refresh", json={"refresh_token": new}).status_code == 200


def test_logout_revokes_refresh_token(client, make_user):
    user = make_user()
    token = user["tokens"]["refresh_token"]
    assert client.post("/api/auth/logout", json={"refresh_token": token}).status_code == 200
    resp = client.post("/api/auth/refresh", json={"refresh_token": token})
    assert resp.status_code == 401


def test_forgot_and_reset_password_flow(client, make_user):
    user = make_user(password="Before1234")
    resp = client.post("/api/auth/forgot-password", json={"email": user["email"]})
    assert resp.status_code == 200
    assert "If this email is registered" in resp.json()["message"]
    reset_token = resp.headers.get("x-dev-reset-token")
    assert reset_token

    # Unknown email returns the same generic message and no token leak.
    unknown = client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert unknown.status_code == 200
    assert unknown.json() == resp.json()
    assert "x-dev-reset-token" not in unknown.headers

    reset = client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "After5678"},
    )
    assert reset.status_code == 200
    assert client.post(
        "/api/auth/login", json={"email": user["email"], "password": "Before1234"}
    ).status_code == 401
    assert client.post(
        "/api/auth/login", json={"email": user["email"], "password": "After5678"}
    ).status_code == 200
    # Single-use token and all pre-existing sessions revoked.
    assert client.post(
        "/api/auth/reset-password",
        json={"token": reset_token, "new_password": "Again9876"},
    ).status_code == 400
    assert client.post(
        "/api/auth/refresh", json={"refresh_token": user["tokens"]["refresh_token"]}
    ).status_code == 401
    with SessionLocal() as db:
        assert db.query(PasswordResetToken).filter(PasswordResetToken.used_at.isnot(None)).count() == 1


def test_forgot_password_sends_email_when_configured(client, make_user, monkeypatch):
    from app.api import auth as auth_module
    from app.core.config import settings

    sent = {}

    def fake_send(to_email, reset_url):
        sent["to"] = to_email
        sent["url"] = reset_url

    monkeypatch.setattr(settings, "smtp_user", "sender@example.com")
    monkeypatch.setattr(settings, "smtp_password", "app-password")
    monkeypatch.setattr(settings, "frontend_origin", "https://app.example.com")
    monkeypatch.setattr(auth_module, "send_password_reset_email", fake_send)
    user = make_user()

    resp = client.post("/api/auth/forgot-password", json={"email": user["email"]})
    assert resp.status_code == 200
    assert sent["to"] == user["email"]
    assert sent["url"].startswith("https://app.example.com/reset-password?token=")
    assert len(sent["url"].split("token=")[1]) > 20


def test_forgot_password_reports_unconfigured_email_in_production(client, monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "debug", False)
    monkeypatch.setattr(settings, "smtp_user", "")
    monkeypatch.setattr(settings, "smtp_password", "")
    resp = client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert resp.status_code == 503
    assert _err(resp)["code"] == "email_not_configured"


def test_forgot_password_surfaces_delivery_failure_in_debug(client, make_user, monkeypatch):
    from app.api import auth as auth_module
    from app.core.config import settings
    from app.services.email import EmailDeliveryError

    def fail(*args, **kwargs):
        raise EmailDeliveryError("boom")

    monkeypatch.setattr(settings, "smtp_user", "sender@example.com")
    monkeypatch.setattr(settings, "smtp_password", "app-password")
    monkeypatch.setattr(auth_module, "send_password_reset_email", fail)
    user = make_user()
    resp = client.post("/api/auth/forgot-password", json={"email": user["email"]})
    assert resp.status_code == 503
    assert _err(resp)["code"] == "email_delivery_failed"


def test_change_password_revokes_sessions(client, make_user):
    user = make_user(password="Original123")
    resp = client.post(
        "/api/users/me/password",
        json={"current_password": "Original123", "new_password": "Updated123"},
        headers=user["headers"],
    )
    assert resp.status_code == 200
    assert client.post(
        "/api/auth/refresh", json={"refresh_token": user["tokens"]["refresh_token"]}
    ).status_code == 401
    assert client.post(
        "/api/auth/login", json={"email": user["email"], "password": "Updated123"}
    ).status_code == 200
