"""
LLM Clients — isolated call functions for Groq, Gemini, and Ollama.
Each returns {"text": str, "ok": bool, "error": str}.
"""
import json
import re
import requests
from .config import (
    GROQ_API_KEY, GROQ_MODEL, GROQ_API_URL,
    GEMINI_API_KEY, GEMINI_MODEL,
    OLLAMA_BASE_URL, OLLAMA_MODEL,
)

_TIMEOUT = 45  # seconds per LLM call


# ─────────────────────────────────────────────────────────────────────
# Internal helper
# ─────────────────────────────────────────────────────────────────────

def _clean(text: str) -> str:
    """Strip <think> tags and markdown fences from any LLM response."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```\w*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()


# ─────────────────────────────────────────────────────────────────────
# Groq
# ─────────────────────────────────────────────────────────────────────

def call_groq(prompt: str, system: str = "", temperature: float = 0.2, model_name: str = None) -> dict:
    """Call Groq API (OpenAI-compatible endpoint)."""
    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    try:
        resp = requests.post(
            GROQ_API_URL,
            headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
            json={"model": model_name or GROQ_MODEL, "messages": messages, "temperature": temperature},
            timeout=_TIMEOUT,
        )
        resp.raise_for_status()
        text = resp.json()["choices"][0]["message"]["content"]
        return {"text": _clean(text), "ok": True, "error": ""}
    except Exception as e:
        return {"text": "", "ok": False, "error": str(e)}


# ─────────────────────────────────────────────────────────────────────
# Gemini
# ─────────────────────────────────────────────────────────────────────

def call_gemini(prompt: str, system: str = "", temperature: float = 0.2) -> dict:
    """
    Call Google Gemini via REST API (no SDK required).
    Uses the generateContent endpoint directly.
    """
    if not GEMINI_API_KEY:
        return {"text": "", "ok": False, "error": "GEMINI_API_KEY not set"}

    # Build contents — embed system prompt into user message for broad compatibility
    full_prompt = f"{system}\n\n{prompt}" if system else prompt
    contents = [{
        "role": "user",
        "parts": [{"text": full_prompt}]
    }]

    payload = {
        "contents": contents,
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": 1024,
        },
    }

    # Try v1beta first, then v1
    import time
    last_error = "Gemini API call failed"
    for api_version in ("v1beta", "v1"):
        url = (
            f"https://generativelanguage.googleapis.com/{api_version}/models/"
            f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
        )
        
        for attempt in range(3):
            try:
                resp = requests.post(url, json=payload, timeout=_TIMEOUT)
                if resp.status_code == 404:
                    last_error = f"404 Not Found for {api_version}"
                    break  # Try next API version, 404 won't change
                
                if resp.status_code == 503:
                    last_error = f"503 Service Unavailable: {resp.text[:200]}"
                    time.sleep(2 ** attempt)
                    continue  # Retry
                    
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return {"text": _clean(text), "ok": True, "error": ""}
            except requests.HTTPError as e:
                last_error = f"{e} | body: {resp.text[:200]}"
                break  # Don't retry on other HTTP errors
            except Exception as e:
                last_error = str(e)
                time.sleep(2 ** attempt)
                
    return {"text": "", "ok": False, "error": last_error}


# ─────────────────────────────────────────────────────────────────────
# Ollama (local)
# ─────────────────────────────────────────────────────────────────────

def call_ollama(prompt: str, system: str = "", temperature: float = 0.2, model_name: str = None) -> dict:
    """
    Call a local Ollama model via its REST API.
    Requires Ollama running at OLLAMA_BASE_URL (default: http://localhost:11434).
    """
    url = f"{OLLAMA_BASE_URL}/api/generate"

    full_prompt = f"{system}\n\n{prompt}" if system else prompt

    try:
        resp = requests.post(
            url,
            json={
                "model": model_name or OLLAMA_MODEL,
                "prompt": full_prompt,
                "stream": False,
                "options": {"temperature": temperature},
            },
            timeout=_TIMEOUT,
        )
        resp.raise_for_status()
        text = resp.json().get("response", "")
        return {"text": _clean(text), "ok": True, "error": ""}
    except Exception as e:
        return {"text": "", "ok": False, "error": str(e)}
