from __future__ import annotations

import base64
import json
import os
import re
from typing import Any, Dict, List, Optional

import httpx

DEFAULT_OLLAMA_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")

VISION_MODEL_HINTS = (
    "vl",
    "vision",
    "gemma3",
    "llava",
    "minicpm-v",
    "moondream",
    "bakllava",
    "llama3.2-vision",
    "mistral-small3.1",
)

PREFERRED_TEXT_MODELS = (
    "qwen2.5:3b",
    "qwen2.5vl:3b",
    "gemma3:4b",
    "llama3.2:3b",
    "qwen2.5:7b",
    "llama3.1:8b",
    "mistral",
)


def is_vision_model(model_name: str) -> bool:
    lower = model_name.lower()
    # gemma3:1b is text-only; 4b/12b/27b are multimodal
    if lower.startswith("gemma3:1b"):
        return False
    return any(hint in lower for hint in VISION_MODEL_HINTS)


def normalize_base_url(base_url: Optional[str], fallback: str = DEFAULT_OLLAMA_URL) -> str:
    url = (base_url or fallback or DEFAULT_OLLAMA_URL).strip().rstrip("/")
    if url and not url.startswith(("http://", "https://")):
        url = f"http://{url}"
    return url


def get_ollama_status(base_url: Optional[str] = None, timeout: float = 1.5) -> Dict[str, Any]:
    """Query local Ollama server for availability and installed models."""
    url = normalize_base_url(base_url)
    installed: List[str] = []
    running = False

    try:
        with httpx.Client(timeout=timeout) as client:
            resp = client.get(f"{url}/api/tags")
            if resp.status_code == 200:
                running = True
                data = resp.json()
                installed = [
                    str(m.get("name", "")).strip()
                    for m in data.get("models", [])
                    if m.get("name")
                ]
    except Exception:
        running = False

    vision_models = [m for m in installed if is_vision_model(m)]

    recommended_model: Optional[str] = None
    if installed:
        for pref in PREFERRED_TEXT_MODELS:
            match = next((m for m in installed if m.lower().startswith(pref)), None)
            if match:
                recommended_model = match
                break
        if not recommended_model:
            recommended_model = installed[0]

    recommended_vision_model = vision_models[0] if vision_models else None

    return {
        "ollama_running": running,
        "ollama_url": url,
        "installed_models": installed,
        "recommended_model": recommended_model,
        "vision_models": vision_models,
        "recommended_vision_model": recommended_vision_model,
        "gemini_env_configured": bool(os.environ.get("GEMINI_API_KEY", "").strip()),
    }


def extract_json_payload(raw_text: str) -> Any:
    """Parse JSON from LLM output, stripping optional markdown code fences."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try extracting the outermost JSON object or array
        arr_start = cleaned.find("[")
        arr_end = cleaned.rfind("]")
        obj_start = cleaned.find("{")
        obj_end = cleaned.rfind("}")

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


def ollama_vision_extract_text(
    image_bytes: bytes,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    timeout: float = 90.0,
) -> str:
    """Use a local Ollama vision model to transcribe course text from an image/page."""
    status = get_ollama_status(base_url, timeout=1.5)
    if not status["ollama_running"]:
        raise RuntimeError("Ollama is not running.")

    chosen_model = (model or "").strip()
    if not chosen_model or not is_vision_model(chosen_model):
        chosen_model = status["recommended_vision_model"] or ""
    if not chosen_model:
        raise RuntimeError("No vision-capable Ollama model is installed.")

    b64_image = base64.b64encode(image_bytes).decode("ascii")
    payload = {
        "model": chosen_model,
        "stream": False,
        "options": {"temperature": 0.1},
        "messages": [
            {
                "role": "user",
                "content": (
                    "Transcribe all readable educational/course text from this image accurately. "
                    "Preserve section headings, bullet points, definitions, and formulas as clean plain text. "
                    "Do not summarize or add commentary; output only the extracted text."
                ),
                "images": [b64_image],
            }
        ],
    }

    url = status["ollama_url"]
    with httpx.Client(timeout=timeout) as client:
        resp = client.post(f"{url}/api/chat", json=payload)
        resp.raise_for_status()
        data = resp.json()
        return str(data.get("message", {}).get("content", "")).strip()


def chat_json_completion(
    provider: str,
    base_url: Optional[str],
    model: str,
    system_prompt: str,
    user_prompt: str,
    api_key: Optional[str] = None,
    timeout: float = 150.0,
) -> str:
    """Call Ollama (/api/chat) or an OpenAI-compatible local server (/v1/chat/completions)."""
    url = normalize_base_url(base_url)

    if provider == "ollama":
        payload = {
            "model": model,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.25,
                "num_ctx": 4096,
                "num_predict": 2400,
            },
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(f"{url}/api/chat", json=payload)
            resp.raise_for_status()
            data = resp.json()
            return str(data.get("message", {}).get("content", "")).strip()

    if provider == "openai_compatible":
        endpoint = url if url.endswith("/v1") else f"{url}/v1"
        headers = {"Content-Type": "application/json"}
        if api_key and api_key.strip():
            headers["Authorization"] = f"Bearer {api_key.strip()}"
        payload = {
            "model": model or "local-model",
            "temperature": 0.3,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=timeout) as client:
            resp = client.post(f"{endpoint}/chat/completions", headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                raise RuntimeError("Local OpenAI-compatible server returned empty choices.")
            return str(choices[0].get("message", {}).get("content", "")).strip()

    raise ValueError(f"Unsupported local provider: {provider}")
