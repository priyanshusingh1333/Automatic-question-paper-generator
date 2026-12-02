from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
FAST_GROQ_MODEL = "openai/gpt-oss-20b"
SECONDARY_FALLBACK_MODEL = "qwen/qwen3.8-27b"

_ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def _read_env_file_value(key: str) -> str:
    if not _ENV_FILE.exists():
        return ""
    try:
        for raw_line in _ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == key:
                return v.strip().strip('"').strip("'")
    except Exception:
        return ""
    return ""


def get_groq_api_key() -> str:
    """Return GROQ_API_KEY from environment or local backend/.env file."""
    return (os.environ.get("GROQ_API_KEY") or _read_env_file_value("GROQ_API_KEY")).strip()


def get_groq_model() -> str:
    """Return configured Groq primary model name."""
    model = (os.environ.get("GROQ_MODEL") or _read_env_file_value("GROQ_MODEL")).strip()
    return model or DEFAULT_GROQ_MODEL


def extract_json_payload(raw_text: str) -> Any:
    """Parse JSON from model output, stripping optional markdown code fences."""
    cleaned = (raw_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        obj_start = cleaned.find("{")
        obj_end = cleaned.rfind("}")
        arr_start = cleaned.find("[")
        arr_end = cleaned.rfind("]")

        candidates = []
        if obj_start != -1 and obj_end > obj_start:
            candidates.append(cleaned[obj_start : obj_end + 1])
        if arr_start != -1 and arr_end > arr_start:
            candidates.append(cleaned[arr_start : arr_end + 1])

        for candidate in candidates:
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue
        raise


def groq_chat_json(
    system_prompt: str,
    user_prompt: str,
    model: Optional[str] = None,
    temperature: float = 0.2,
    max_tokens: int = 3600,
    timeout: float = 45.0,
) -> Any:
    """Call Groq Chat Completions API with JSON mode and automatic model fallback."""
    api_key = get_groq_api_key()
    if not api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    primary = (model or get_groq_model()).strip()
    models_to_try: List[str] = [primary]
    for fallback in (FAST_GROQ_MODEL, SECONDARY_FALLBACK_MODEL):
        if fallback not in models_to_try:
            models_to_try.append(fallback)

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    last_exc: Optional[Exception] = None
    with httpx.Client(timeout=timeout) as client:
        for idx, model_name in enumerate(models_to_try):
            payload: Dict[str, Any] = {
                "model": model_name,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            try:
                resp = client.post(GROQ_API_URL, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                choices = data.get("choices") or []
                if not choices:
                    raise RuntimeError("Groq returned empty choices.")
                content = str(choices[0].get("message", {}).get("content", "")).strip()
                if not content:
                    raise RuntimeError("Groq returned empty message content.")
                return extract_json_payload(content)
            except Exception as exc:
                last_exc = exc
                if idx < len(models_to_try) - 1:
                    continue
                raise

    if last_exc is not None:
        raise last_exc
    raise RuntimeError("Groq completion failed.")
