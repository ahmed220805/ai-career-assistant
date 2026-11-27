"""Transactional email delivery for password resets.

Two transports are supported:

* ``smtp`` — provider-agnostic SMTP (Gmail works with an App Password). Useful
  locally, but blocked by Render's free tier on ports 25/465/587.
* ``brevo`` — Brevo's HTTPS REST API on port 443, for free hosted deployments.

Credentials come from environment variables and are never written to logs or
source control.
"""
from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

SUBJECT = "Reset your AI Career Assistant password"


class EmailDeliveryError(Exception):
    """Raised when the configured mail provider cannot accept the message."""


def _from_address() -> str:
    return settings.email_from_email or settings.smtp_from_email or settings.smtp_user


def _content(reset_url: str) -> tuple[str, str]:
    text = (
        "We received a request to reset your AI Career Assistant password.\n\n"
        f"Open this link within 30 minutes to choose a new password:\n{reset_url}\n\n"
        "If you did not request a password reset, you can safely ignore this email.\n"
    )
    html = (
        "<div style='font-family:Arial,sans-serif;max-width:560px;margin:auto'>"
        "<h2>Reset your password</h2>"
        "<p>We received a request to reset your AI Career Assistant password.</p>"
        "<p><a href='" + reset_url + "'>Choose a new password</a></p>"
        "<p>This link expires in 30 minutes. If you did not request it, ignore this email.</p>"
        "</div>"
    )
    return text, html


def build_password_reset_message(to_email: str, reset_url: str) -> EmailMessage:
    """Build the SMTP message (plain text + HTML)."""
    text, html = _content(reset_url)
    message = EmailMessage()
    message["Subject"] = SUBJECT
    message["From"] = f"{settings.email_from_name} <{_from_address()}>"
    message["To"] = to_email
    message.set_content(text)
    message.add_alternative(html, subtype="html")
    return message


def _send_via_brevo(to_email: str, reset_url: str) -> None:
    text, html = _content(reset_url)
    try:
        response = httpx.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={
                "api-key": settings.brevo_api_key,
                "accept": "application/json",
                "content-type": "application/json",
            },
            json={
                "sender": {"name": settings.email_from_name, "email": _from_address()},
                "to": [{"email": to_email}],
                "subject": SUBJECT,
                "textContent": text,
                "htmlContent": html,
            },
            timeout=20.0,
        )
    except Exception as exc:
        logger.warning("Brevo reset email request failed (%s)", type(exc).__name__)
        raise EmailDeliveryError("Mail API request failed") from exc
    if response.status_code >= 400:
        # Log only the status; response bodies may echo request details.
        logger.warning("Brevo rejected the reset email (status %s)", response.status_code)
        raise EmailDeliveryError("Mail API rejected the message")


def _send_via_smtp(to_email: str, reset_url: str) -> None:
    message = build_password_reset_message(to_email, reset_url)
    context = ssl.create_default_context()
    try:
        if settings.smtp_use_ssl:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20, context=context) as server:
                server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(message)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
                if settings.smtp_use_tls:
                    server.starttls(context=context)
                server.login(settings.smtp_user, settings.smtp_password)
                server.send_message(message)
    except Exception as exc:
        # Log only the exception type; messages can echo server challenges or credentials.
        logger.warning("SMTP reset email delivery failed (%s)", type(exc).__name__)
        raise EmailDeliveryError("Mail delivery failed") from exc


def send_password_reset_email(to_email: str, reset_url: str) -> None:
    """Send the reset link using the configured provider."""
    if settings.email_provider.lower() == "brevo":
        _send_via_brevo(to_email, reset_url)
    else:
        _send_via_smtp(to_email, reset_url)
