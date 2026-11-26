"""LLM integration with environment-based keys and a deterministic local fallback.

Supported providers:
  * openai  - any OpenAI-compatible /v1/chat/completions endpoint
  * ollama  - local Ollama /api/chat endpoint (no API key)
  * local   - no external calls; callers use their own deterministic logic

No credentials are ever hardcoded. If a configured provider is unavailable the
service degrades gracefully so the rest of the application keeps working.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class AIService:
    def __init__(self) -> None:
        self.provider = settings.llm_provider.lower()
        self.available = self.provider in {"openai", "ollama"} and (
            bool(settings.llm_api_key) or self.provider == "ollama"
        )

    def status(self) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "model": settings.llm_model,
            "external_ai_enabled": self.available,
            "fallback": "deterministic local NLP engine",
        }

    async def generate_json(self, system: str, user: str, max_tokens: int = 1800) -> dict[str, Any] | list | None:
        """Ask the configured LLM for JSON. Returns None when unavailable/failed."""
        if not self.available:
            return None
        try:
            if self.provider == "ollama":
                url = settings.llm_base_url.rstrip("/") + "/api/chat"
                payload = {
                    "model": settings.llm_model,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                    "stream": False,
                    "format": "json",
                }
                headers = {}
            else:
                url = settings.llm_base_url.rstrip("/") + "/chat/completions"
                payload = {
                    "model": settings.llm_model,
                    "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                    "temperature": 0.2,
                    "max_tokens": max_tokens,
                    "response_format": {"type": "json_object"},
                }
                headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                body = resp.json()
            if self.provider == "ollama":
                content = body.get("message", {}).get("content", "")
            else:
                content = body.get("choices", [{}])[0].get("message", {}).get("content", "")
            return self._parse_json(content)
        except Exception as exc:
            logger.warning("LLM call failed, using local engine: %s", exc)
            return None

    @staticmethod
    def _parse_json(content: str) -> dict[str, Any] | list | None:
        if not content:
            return None
        text = content.strip()
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"[\[{].*[\]}]", text, re.S)
            if match:
                try:
                    return json.loads(match.group(0))
                except json.JSONDecodeError:
                    return None
        return None

    async def generate_text(self, system: str, user: str, max_tokens: int = 500) -> str | None:
        if not self.available:
            return None
        try:
            if self.provider == "ollama":
                url = settings.llm_base_url.rstrip("/") + "/api/chat"
                payload = {"model": settings.llm_model, "messages": [
                    {"role": "system", "content": system}, {"role": "user", "content": user}], "stream": False}
                headers = {}
            else:
                url = settings.llm_base_url.rstrip("/") + "/chat/completions"
                payload = {"model": settings.llm_model, "messages": [
                    {"role": "system", "content": system}, {"role": "user", "content": user}],
                    "temperature": 0.3, "max_tokens": max_tokens}
                headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
            async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                body = resp.json()
            if self.provider == "ollama":
                return body.get("message", {}).get("content", "").strip()
            return body.get("choices", [{}])[0].get("message", {}).get("content", "").strip()
        except Exception as exc:
            logger.warning("LLM text call failed: %s", exc)
            return None


ai_service = AIService()

SYSTEM_ANALYST = (
    "You are a strict ATS resume analyst. Return only valid JSON. Never invent candidate qualifications. "
    "Base every statement on the provided resume and job description text."
)
SYSTEM_CAREER = (
    "You are a senior career advisor. Return only valid JSON. Never invent user experience or credentials. "
    "Recommend only skills, courses, certifications and projects that fit the supplied profile."
)
SYSTEM_EDITOR = (
    "You are an expert resume editor and ATS specialist. Return only valid JSON. "
    "Rewrite using only facts present in the source text; never add experience, employers, dates, "
    "certifications or achievements that are not provided."
)
SYSTEM_INTERVIEW = (
    "You are a technical interviewer and career coach. Return only valid JSON. "
    "Questions and guidance must reference the candidate's actual skills and the supplied job description."
)
