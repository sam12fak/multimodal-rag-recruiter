"""LLM-based metadata extraction from resume text using Groq API."""
import json
import time
import requests
from .config import GROQ_API_KEY, GROQ_MODEL, GROQ_API_URL


def _call_groq(prompt: str) -> str:
    """Call Groq API and return raw text response."""
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    data = {
        "model": GROQ_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
    }
    try:
        resp = requests.post(GROQ_API_URL, headers=headers, json=data, timeout=30)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"[metadata_extractor] Groq API error: {e}")
        return ""


def _clean_json(text: str) -> str:
    """Strip markdown fences and <think> tags from LLM response."""
    # Remove <think>...</think>
    import re
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    # Remove markdown code fences
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```\w*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()


def extract_metadata(resume_text: str) -> dict:
    """
    Extract structured metadata from resume text using Groq LLM.

    Returns dict with keys:
        candidate_name, email, phone, skills (list),
        total_experience_years (int), education, current_role
    """
    prompt = f"""You are a resume parser. Extract the following fields from the resume text below.
Return ONLY a valid JSON object with these exact keys:
- "candidate_name": string (full name of the candidate)
- "email": string (email address, or "" if not found)
- "phone": string (phone number, or "" if not found)
- "skills": list of strings (technical and soft skills mentioned)
- "total_experience_years": integer (estimated total years of work experience, 0 if unclear)
- "education": string (highest degree and institution, or "" if not found)
- "current_role": string (most recent job title, or "" if not found)

Resume Text:
{resume_text[:4000]}

Return ONLY the JSON object. No explanation, no markdown."""

    raw = _call_groq(prompt)
    cleaned = _clean_json(raw)

    try:
        start = cleaned.find("{")
        end = cleaned.rfind("}") + 1
        if start != -1 and end > 0:
            result = json.loads(cleaned[start:end])
            # Normalize
            result.setdefault("candidate_name", "Unknown")
            result.setdefault("email", "")
            result.setdefault("phone", "")
            result.setdefault("skills", [])
            result.setdefault("total_experience_years", 0)
            result.setdefault("education", "")
            result.setdefault("current_role", "")
            # Ensure skills is a list
            if isinstance(result["skills"], str):
                result["skills"] = [s.strip() for s in result["skills"].split(",")]
            return result
    except (json.JSONDecodeError, ValueError) as e:
        print(f"[metadata_extractor] JSON parse error: {e}")

    # Fallback
    return {
        "candidate_name": "Unknown",
        "email": "",
        "phone": "",
        "skills": [],
        "total_experience_years": 0,
        "education": "",
        "current_role": "",
    }
