"""Transactional email delivery for password resets.

SMTP is provider-agnostic; Gmail (smtp.gmail.com:587, STARTTLS) is the default.
Credentials come from environment variables and are never written to logs or
source control.
"""
from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(Exception):
    """Raised when the configured mail server cannot accept the message."""


def _from_address() -> str:
    return settings.smtp_from_email or settings.smtp_user


def build_password_reset_message(to_email: str, reset_url: str) -> EmailMessage:
    """Build a plain-text + HTML reset message without embedding secrets in logs."""
    message = EmailMessage()
    message["Subject"] = "Reset your AI Career Assistant password"
    message["From"] = f"{settings.smtp_from_name} <{_from_address()}>"
    message["To"] = to_email
    message.set_content(
        "We received a request to reset your AI Career Assistant password.\n\n"
        f"Open this link within 30 minutes to choose a new password:\n{reset_url}\n\n"
        "If you did not request a password reset, you can safely ignore this email.\n"
    )
    message.add_alternative(
        "<div style='font-family:Arial,sans-serif;max-width:560px;margin:auto'>"
        "<h2>Reset your password</h2>"
        "<p>We received a request to reset your AI Career Assistant password.</p>"
        "<p><a href='" + reset_url + "'>Choose a new password</a></p>"
        "<p>This link expires in 30 minutes. If you did not request it, ignore this email.</p>"
        "</div>",
        subtype="html",
    )
    return message


def send_password_reset_email(to_email: str, reset_url: str) -> None:
    """Send the reset link. Raises EmailDeliveryError with no credential leakage."""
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
        logger.warning("Password reset email delivery failed (%s)", type(exc).__name__)
        raise EmailDeliveryError("Mail delivery failed") from exc
