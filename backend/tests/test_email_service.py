"""Password-reset email transport tests."""
from __future__ import annotations

import pytest

from app.core.config import settings
from app.services import email as email_service


def test_brevo_sends_reset_email_over_https(monkeypatch):
    captured = {}

    class FakeResponse:
        status_code = 201

    def fake_post(url, headers, json, timeout):
        captured.update(url=url, headers=headers, payload=json, timeout=timeout)
        return FakeResponse()

    monkeypatch.setattr(settings, "email_provider", "brevo")
    monkeypatch.setattr(settings, "brevo_api_key", "test-api-key")
    monkeypatch.setattr(settings, "email_from_email", "sender@example.com")
    monkeypatch.setattr(email_service.httpx, "post", fake_post)

    email_service.send_password_reset_email(
        "candidate@example.com", "https://app.example.com/reset-password?token=abc123"
    )

    assert captured["url"] == "https://api.brevo.com/v3/smtp/email"
    assert captured["headers"]["api-key"] == "test-api-key"
    assert captured["payload"]["sender"]["email"] == "sender@example.com"
    assert captured["payload"]["to"][0]["email"] == "candidate@example.com"
    assert "reset-password?token=abc123" in captured["payload"]["htmlContent"]
    assert "reset-password?token=abc123" in captured["payload"]["textContent"]


def test_brevo_error_raises_delivery_error(monkeypatch):
    class FakeResponse:
        status_code = 401

    monkeypatch.setattr(settings, "email_provider", "brevo")
    monkeypatch.setattr(settings, "brevo_api_key", "test-api-key")
    monkeypatch.setattr(settings, "email_from_email", "sender@example.com")
    monkeypatch.setattr(email_service.httpx, "post", lambda *a, **k: FakeResponse())

    with pytest.raises(email_service.EmailDeliveryError):
        email_service.send_password_reset_email("candidate@example.com", "https://app/reset-password?token=x")
