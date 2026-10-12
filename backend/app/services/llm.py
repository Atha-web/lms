"""Provider-agnostic LLM client. With no provider configured (or on any provider error) callers get
None and must use their deterministic fallback, so the platform works offline and never hard-fails."""
import logging

import httpx

from ..config import settings

log = logging.getLogger(__name__)


def generate(system: str, prompt: str, temperature: float = 0.3, strong: bool = False) -> str | None:
    """strong=True routes to the stronger model (assessment evaluation); otherwise the cheap Flash tier."""
    try:
        if settings.llm_provider == "gemini" and settings.gemini_api_key:
            return _gemini(system, prompt, temperature)
        if settings.llm_provider == "anthropic" and settings.anthropic_api_key:
            return _anthropic(system, prompt, temperature, strong)
    except Exception as exc:  # network, quota, bad key
        log.warning("LLM call failed, using fallback: %s", exc)
    return None


def _gemini(system: str, prompt: str, temperature: float) -> str:
    r = httpx.post(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent",
        headers={"x-goog-api-key": settings.gemini_api_key},
        json={"systemInstruction": {"parts": [{"text": system}]},
              "contents": [{"role": "user", "parts": [{"text": prompt}]}],
              "generationConfig": {"temperature": temperature}},
        timeout=30)
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


def _anthropic(system: str, prompt: str, temperature: float, strong: bool) -> str:
    r = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": settings.anthropic_api_key, "anthropic-version": "2023-06-01"},
        json={"model": "claude-sonnet-5-5" if strong else "claude-haiku-5-5", "max_tokens": 1024,
              "temperature": temperature, "system": system,
              "messages": [{"role": "user", "content": prompt}]},
        timeout=30)
    r.raise_for_status()
    return r.json()["content"][0]["text"]
