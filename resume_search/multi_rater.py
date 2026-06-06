"""
Council of AI — Multi-LLM Resume Rating via Structured Debate.

Three LLM judges deliberate in three rounds:
  Round 1 — Initial Assessment : each judge reads the resume independently
  Round 2 — Council Debate     : each judge reads the other two's assessments,
                                  agrees / challenges / adds nuance
  Round 3 — Chairman Verdict   : Groq (as chairman) synthesizes the full debate
                                  into a final structured verdict

Personas:
  Groq   (llama-3.1-8b-instant) → "The Analyst"   — data-driven, technical focus
  Gemini (gemini-1.5-flash)     → "The Strategist" — big-picture, communication, fitment
  Ollama (gemma2:2b)            → "The Mentor"     — potential, culture, growth lens
"""
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from typing import Optional

from .llm_clients import call_groq, call_gemini
from .config import GROQ_MODEL, GEMINI_MODEL


# ─────────────────────────────────────────────────────────────────────
# Personas
# ─────────────────────────────────────────────────────────────────────
PERSONAS = {
    "groq":   {"name": "The Analyst",    "icon": "🔵", "model": GROQ_MODEL},
    "qwen": {"name": "The Strategist", "icon": "🟣", "model": "llama-3.3-70b-versatile"},
    "ollama": {"name": "The Mentor",     "icon": "🟠", "model": "llama-3.3-70b-versatile"},
}

_FALLBACK_ASSESSMENT = {
    "score": 0,
    "summary": "",
    "key_points": [],
    "available": False,
}


# ─────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────

def _parse_json_block(text: str) -> Optional[dict]:
    """Pull the first JSON object from any LLM response, with regex fallback."""
    
    def _sanitize_parsed(d: dict) -> dict:
        """Strip hallucinated nested JSON strings from parsed text fields."""
        for k, v in d.items():
            if isinstance(v, str):
                # If the string suspiciously looks like a nested JSON block prefix (e.g. `"{ "response": ...`)
                d[k] = re.sub(r'^(?:\{\s*)?(?:"[^"]+"\s*:\s*.*,\s*)?"\w+"\s*:\s*"?', '', v.strip().strip('"')).strip()
        return d

    try:
        s = text.find("{")
        e = text.rfind("}") + 1
        if s >= 0 and e > 0:
            json_str = text[s:e]
            try:
                return _sanitize_parsed(json.loads(json_str))
            except (json.JSONDecodeError, ValueError):
                # Try cleaning trailing commas
                json_str_clean = re.sub(r',\s*\}', '}', json_str)
                json_str_clean = re.sub(r',\s*\]', ']', json_str_clean)
                try:
                     return _sanitize_parsed(json.loads(json_str_clean))
                except:
                     pass
                
                # Try ast if json fails
                import ast
                try:
                    ast_str = json_str.replace('true', 'True').replace('false', 'False').replace('null', 'None')
                    val = ast.literal_eval(ast_str)
                    if isinstance(val, dict):
                        return _sanitize_parsed(val)
                except:
                    pass
    except Exception:
        pass

    # Fallback: brutal regex extraction for malformed JSON
    result = {}
    
    # Extract scores
    score_m = re.search(r'"?score"?\s*:\s*(\d+)', text, re.IGNORECASE)
    if score_m: result["score"] = int(score_m.group(1))
        
    rev_m = re.search(r'"?revised_score"?\s*:\s*(\d+)', text, re.IGNORECASE)
    if rev_m: result["revised_score"] = int(rev_m.group(1))

    fin_m = re.search(r'"?final_score"?\s*:\s*(\d+)', text, re.IGNORECASE)
    if fin_m: result["final_score"] = int(fin_m.group(1))
        
    # Extract texts - more robust regex allowing truncated endings
    sum_m = re.search(r'"?summary"?\s*:\s*"?(.*?)(?="\s*,\s*"\w+"\s*:|"\s*\}|"?\s*$)', text, re.IGNORECASE | re.DOTALL)
    if sum_m: result["summary"] = re.sub(r'^(?:\{\s*)?(?:"[^"]+"\s*:\s*.*,\s*)?"\w+"\s*:\s*"?', '', sum_m.group(1).strip().strip('"')).strip()

    resp_m = re.search(r'"?response"?\s*:\s*"?(.*?)(?="\s*,\s*"\w+"\s*:|"\s*\}|"?\s*$)', text, re.IGNORECASE | re.DOTALL)
    if resp_m: result["response"] = re.sub(r'^(?:\{\s*)?(?:"[^"]+"\s*:\s*.*,\s*)?"\w+"\s*:\s*"?', '', resp_m.group(1).strip().strip('"')).strip()

    st_m = re.search(r'"?final_stance"?\s*:\s*"?(.*?)(?="\s*,\s*"\w+"\s*:|"\s*\}|"?\s*$)', text, re.IGNORECASE | re.DOTALL)
    if st_m: result["final_stance"] = re.sub(r'^(?:\{\s*)?(?:"[^"]+"\s*:\s*.*,\s*)?"\w+"\s*:\s*"?', '', st_m.group(1).strip().strip('"')).strip()

    rec_m = re.search(r'"?recommendation"?\s*:\s*"?(.*?)(?="\s*,\s*"\w+"\s*:|"\s*\}|"?\s*$)', text, re.IGNORECASE | re.DOTALL)
    if rec_m: result["recommendation"] = re.sub(r'^(?:\{\s*)?(?:"[^"]+"\s*:\s*.*,\s*)?"\w+"\s*:\s*"?', '', rec_m.group(1).strip().strip('"')).strip()

    # If even the fallback regex failed to extract a summary, just use a clean slice without raw JSON brackets
    if "summary" not in result and "response" not in result:
        clean_text = re.sub(r'[\{\}\[\]"]', '', text)
        result["summary"] = clean_text[:300].strip() + ("..." if len(clean_text) > 300 else "")
        result["response"] = clean_text[:300].strip() + ("..." if len(clean_text) > 300 else "")

    return result if result else None


# ─────────────────────────────────────────────────────────────────────
# ROUND 1 — Independent Initial Assessments
# ─────────────────────────────────────────────────────────────────────

def _r1_groq(resume_text: str, query: str) -> dict:
    """The Analyst: technical depth and skills matching."""
    system = (
        "You are The Analyst — a rigorous technical recruiter on an AI evaluation council. "
        "You focus on hard skills, technology stack alignment, and measurable experience. "
        "Be concise, evidence-based, and direct."
    )
    prompt = f"""You are evaluating a resume as part of a Council of AI.

Job Requirement: "{query}"

Resume:
{resume_text[:3500]}

Provide your INITIAL assessment as The Analyst (technical lens).
Score 0–100 on technical fit only.

Return JSON only:
{{
  "score": <int 0-100>,
  "summary": "<2-3 sentence assessment>",
  "key_points": ["<point 1>", "<point 2>", "<point 3>"],
  "technical_verdict": "<Excellent|Strong|Partial|Weak>"
}}"""
    r = call_groq(prompt, system=system, temperature=0.25)
    if not r["ok"]:
        return {**_FALLBACK_ASSESSMENT, "error": r["error"], "judge": "groq"}
    parsed = _parse_json_block(r["text"]) or {}
    return {
        "score": max(0, min(100, int(parsed.get("score", 0)))),
        "summary": parsed.get("summary", r["text"][:300]),
        "key_points": parsed.get("key_points", []),
        "verdict_label": parsed.get("technical_verdict", ""),
        "available": True,
        "judge": "groq",
        "raw": r["text"],
    }


def _r1_qwen(resume_text: str, query: str) -> dict:
    """The Strategist: clarity, communication, and role fit."""
    system = (
        "You are The Strategist — an HR strategy expert on an AI evaluation council. "
        "You assess how clearly the candidate presents themselves, the quality of their "
        "narrative, quantified achievements, and overall role fitment."
    )
    prompt = f"""You are evaluating a resume as part of a Council of AI.

Job Requirement: "{query}"

Resume:
{resume_text[:3500]}

Provide your INITIAL assessment as The Strategist (communication & fitment lens).
Score 0–100 on presentation quality and role alignment.

Return JSON only:
{{
  "score": <int 0-100>,
  "summary": "<2-3 sentence assessment>",
  "key_points": ["<point 1>", "<point 2>", "<point 3>"],
  "fitment_verdict": "<Excellent|Strong|Partial|Weak>"
}}"""
    r = call_groq(prompt, system=system, temperature=0.25, model_name="llama-3.3-70b-versatile")
    if not r["ok"]:
        return {**_FALLBACK_ASSESSMENT, "error": r.get("error", ""), "judge": "qwen"}
    parsed = _parse_json_block(r["text"]) or {}
    return {
        "score": max(0, min(100, int(parsed.get("score", 0)))),
        "summary": parsed.get("summary", r["text"][:300]),
        "key_points": parsed.get("key_points", []),
        "verdict_label": parsed.get("fitment_verdict", ""),
        "available": True,
        "judge": "qwen",
        "raw": r["text"],
    }


def _r1_ollama(resume_text: str, query: str) -> dict:
    """The Mentor: potential, growth, and culture fit."""
    system = (
        "You are The Mentor — a culture and growth expert on an AI evaluation council. "
        "You look beyond current skills for initiative, learning velocity, leadership signals, "
        "and long-term potential."
    )
    prompt = f"""You are evaluating a resume as part of a Council of AI.

Job Requirement: "{query}"

Resume:
{resume_text[:3500]}

Provide your INITIAL assessment as The Mentor (growth & culture lens).
Score 0–100 on potential and culture fit.

Return JSON only:
{{
  "score": <int 0-100>,
  "summary": "<2-3 sentence assessment>",
  "key_points": ["<point 1>", "<point 2>", "<point 3>"],
  "potential_verdict": "<Exceptional|High|Moderate|Limited>"
}}"""
    r = call_groq(prompt, system=system, temperature=0.25, model_name="llama-3.3-70b-versatile")
    if not r["ok"]:
        return {**_FALLBACK_ASSESSMENT, "error": r.get("error", ""), "judge": "ollama"}
    parsed = _parse_json_block(r["text"]) or {}
    return {
        "score": max(0, min(100, int(parsed.get("score", 0)))),
        "summary": parsed.get("summary", r["text"][:300]),
        "key_points": parsed.get("key_points", []),
        "verdict_label": parsed.get("potential_verdict", ""),
        "available": True,
        "judge": "ollama",
        "raw": r["text"],
    }


# ─────────────────────────────────────────────────────────────────────
# ROUND 2 — Council Debate (each sees others' assessments)
# ─────────────────────────────────────────────────────────────────────

def _council_context(assessments: dict, exclude: str) -> str:
    """Build a council briefing from the other two judges' assessments."""
    lines = []
    for judge, a in assessments.items():
        if judge == exclude or not a.get("available"):
            continue
        persona = PERSONAS[judge]
        pts = "\n".join(f"  • {p}" for p in a.get("key_points", [])[:3])
        lines.append(
            f"{persona['icon']} {persona['name']} (score: {a['score']}/100):\n"
            f"  {a['summary']}\n{pts}"
        )
    return "\n\n".join(lines) if lines else "No other assessments available yet."


def _r2_groq(resume_text: str, query: str, assessments: dict) -> dict:
    """The Analyst responds to the council after seeing others' views."""
    council = _council_context(assessments, exclude="groq")
    system = "You are The Analyst on an AI evaluation council. You have now read your fellow judges' assessments."
    prompt = f"""The Council has shared their assessments for: "{query}"

Other judges said:
{council}

Your original assessment: score={assessments['groq']['score']}, {assessments['groq']['summary']}

Now RESPOND to the council:
- Do you agree or challenge The Strategist's and The Mentor's views?
- Have you changed your score after hearing them?
- What is your final position as The Analyst?

Return JSON only:
{{
  "revised_score": <int 0-100>,
  "response": "<your debate response, 2-4 sentences, address other judges by name>",
  "agrees_with": ["<judge name if you agree>"],
  "challenges": ["<specific point you disagree with>"],
  "final_stance": "<one sentence>"
}}"""
    r = call_groq(prompt, system=system, temperature=0.3)
    if not r["ok"]:
        return {"revised_score": assessments["groq"]["score"], "response": "", "available": False}
    parsed = _parse_json_block(r["text"]) or {}
    return {
        "revised_score": max(0, min(100, int(parsed.get("revised_score", assessments["groq"]["score"])))),
        "response": parsed.get("response", r["text"][:400]),
        "agrees_with": parsed.get("agrees_with", []),
        "challenges": parsed.get("challenges", []),
        "final_stance": parsed.get("final_stance", ""),
        "available": True,
    }


def _r2_qwen(resume_text: str, query: str, assessments: dict) -> dict:
    """The Strategist responds to the council."""
    council = _council_context(assessments, exclude="qwen")
    system = "You are The Strategist on an AI evaluation council. You have now read your fellow judges' assessments."
    prompt = f"""The Council has shared their assessments for: "{query}"

Other judges said:
{council}

Your original assessment: score={assessments['qwen']['score']}, {assessments['qwen']['summary']}

Now RESPOND to the council:
- Do you agree or challenge The Analyst's and The Mentor's views?
- Have you changed your score after hearing them?
- What is your final position as The Strategist?

Return JSON ONLY, strictly following this exact format:
{{
  "revised_score": <int 0-100>,
  "response": "<your debate response, 2-4 sentences, address other judges by name>",
  "agrees_with": ["<judge name if you agree>"],
  "challenges": ["<specific point you disagree with>"],
  "final_stance": "<one sentence>"
}}"""
    r = call_groq(prompt, system=system, temperature=0.3, model_name="llama-3.3-70b-versatile")
    if not r["ok"]:
        return {"revised_score": assessments["qwen"]["score"], "response": "", "available": False}
    parsed = _parse_json_block(r["text"]) or {}
    return {
        "revised_score": max(0, min(100, int(parsed.get("revised_score", assessments["qwen"]["score"])))),
        "response": parsed.get("response", r["text"][:400]),
        "agrees_with": parsed.get("agrees_with", []),
        "challenges": parsed.get("challenges", []),
        "final_stance": parsed.get("final_stance", ""),
        "available": True,
    }


def _r2_ollama(resume_text: str, query: str, assessments: dict) -> dict:
    """The Mentor responds to the council."""
    council = _council_context(assessments, exclude="ollama")
    system = "You are The Mentor on an AI evaluation council. You have now read your fellow judges' assessments."
    prompt = f"""The Council has shared their assessments for: "{query}"

Other judges said:
{council}

Your original assessment: score={assessments['ollama']['score']}, {assessments['ollama']['summary']}

Now RESPOND to the council:
- Do you agree or challenge The Analyst's and The Strategist's views?
- Have you changed your score after hearing them?
- What is your final position as The Mentor?

Return JSON only:
{{
  "revised_score": <int 0-100>,
  "response": "<your debate response, 2-4 sentences, address other judges by name>",
  "agrees_with": ["<judge name if you agree>"],
  "challenges": ["<specific point you disagree with>"],
  "final_stance": "<one sentence>"
}}"""
    r = call_groq(prompt, system=system, temperature=0.3, model_name="llama-3.3-70b-versatile")
    if not r["ok"]:
        return {"revised_score": assessments["ollama"]["score"], "response": "", "available": False}
    parsed = _parse_json_block(r["text"]) or {}
    return {
        "revised_score": max(0, min(100, int(parsed.get("revised_score", assessments["ollama"]["score"])))),
        "response": parsed.get("response", r["text"][:400]),
        "agrees_with": parsed.get("agrees_with", []),
        "challenges": parsed.get("challenges", []),
        "final_stance": parsed.get("final_stance", ""),
        "available": True,
    }


# ─────────────────────────────────────────────────────────────────────
# ROUND 3 — Chairman Verdict (Groq synthesizes everything)
# ─────────────────────────────────────────────────────────────────────

def _r3_chairman(
    query: str,
    candidate_name: str,
    assessments: dict,
    debates: dict,
) -> dict:
    """Groq acts as Chairman — reads all rounds and delivers the final verdict."""
    # Build full council transcript
    transcript_parts = []
    for judge, a in assessments.items():
        if not a.get("available"):
            continue
        p = PERSONAS[judge]
        d = debates.get(judge, {})
        transcript_parts.append(
            f"── {p['icon']} {p['name']} ──\n"
            f"Initial Score: {a['score']}/100\n"
            f"Assessment: {a['summary']}\n"
            f"Debate Response: {d.get('response', '(not available)')}\n"
            f"Revised Score: {d.get('revised_score', a['score'])}/100\n"
            f"Final Stance: {d.get('final_stance', '')}"
        )
    transcript = "\n\n".join(transcript_parts)

    system = (
        "You are the Chairman of the AI Evaluation Council. "
        "You have listened to all judges deliberate. "
        "Your role is to synthesize their debate into a final authoritative verdict. "
        "Be decisive, balanced, and recruiterly."
    )
    prompt = f"""You are the Chairman of the Council evaluating: {candidate_name}
Job Requirement: "{query}"

Full Council Transcript:
{transcript}

As Chairman, deliver the FINAL VERDICT by synthesizing all perspectives.

Return JSON only:
{{
  "final_score": <int 0-100, weighted synthesis of all revised scores>,
  "panel_verdict": "<Hire|Interview|Reject>",
  "council_consensus": "<Unanimous|Majority|Split>",
  "chairman_summary": "<3-4 sentences synthesizing the council debate>",
  "deciding_factors": ["<key factor 1>", "<key factor 2>", "<key factor 3>"],
  "dissenting_view": "<any notable disagreement between judges, or 'None'>",
  "recommendation": "<one actionable sentence for the hiring manager>"
}}"""

    r = call_groq(prompt, system=system, temperature=0.2)
    if not r["ok"]:
        # Fallback: simple average of revised scores
        scores = [
            debates.get(j, {}).get("revised_score", assessments.get(j, {}).get("score", 0))
            for j in ["groq", "qwen", "ollama"]
            if assessments.get(j, {}).get("available")
        ]
        avg = round(sum(scores) / len(scores), 1) if scores else 0
        return {
            "final_score": avg,
            "panel_verdict": "Hire" if avg >= 75 else "Interview" if avg >= 55 else "Reject",
            "council_consensus": "Unknown",
            "chairman_summary": "Chairman synthesis unavailable.",
            "deciding_factors": [],
            "dissenting_view": "None",
            "recommendation": "",
            "available": False,
        }

    parsed = _parse_json_block(r["text"]) or {}
    fs = max(0, min(100, int(parsed.get("final_score", 0))))
    verdict = parsed.get("panel_verdict", "Interview")
    if verdict not in ("Hire", "Interview", "Reject"):
        verdict = "Hire" if fs >= 75 else "Interview" if fs >= 55 else "Reject"

    emoji_map = {"Hire": "🟢", "Interview": "🟡", "Reject": "🔴"}
    return {
        "final_score": fs,
        "panel_verdict": verdict,
        "verdict_emoji": emoji_map.get(verdict, "🟡"),
        "council_consensus": parsed.get("council_consensus", ""),
        "chairman_summary": parsed.get("chairman_summary", ""),
        "deciding_factors": parsed.get("deciding_factors", []),
        "dissenting_view": parsed.get("dissenting_view", "None"),
        "recommendation": parsed.get("recommendation", ""),
        "available": True,
    }


# ─────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────

def rate_resume(
    resume_text: str,
    query: str,
    candidate_name: str = "Unknown",
    on_round_complete=None,  # optional callback(round_num, data) for streaming UI updates
) -> dict:
    """
    Run the full Council of AI debate for a single resume.

    Returns:
        {
          candidate_name, query,
          round1: {groq, gemini, ollama},       # initial assessments
          round2: {groq, gemini, ollama},        # debate responses
          round3: chairman_verdict dict,
          rated_at
        }
    """
    # ── Round 1: Parallel initial assessments ─────────────────────
    round1 = {}
    r1_tasks = {
        "groq":   _r1_groq,
        "qwen": _r1_qwen,
        "ollama": _r1_ollama,
    }
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(fn, resume_text, query): name for name, fn in r1_tasks.items()}
        for fut in as_completed(futures):
            name = futures[fut]
            try:
                round1[name] = fut.result()
            except Exception as e:
                round1[name] = {**_FALLBACK_ASSESSMENT, "error": str(e), "judge": name}

    if on_round_complete:
        on_round_complete(1, round1)

    # ── Round 2: Debate — each judge responds to the others ────────
    # Must be sequential per judge (they read each other's R1 output)
    round2 = {}
    r2_tasks = {
        "groq":   _r2_groq,
        "qwen": _r2_qwen,
        "ollama": _r2_ollama,
    }
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {
            pool.submit(fn, resume_text, query, round1): name
            for name, fn in r2_tasks.items()
            if round1.get(name, {}).get("available", False)
        }
        for fut in as_completed(futures):
            name = futures[fut]
            try:
                round2[name] = fut.result()
            except Exception as e:
                round2[name] = {"revised_score": round1[name]["score"], "response": "", "available": False}

    for name in ["groq", "qwen", "ollama"]:
        if name not in round2:
            round2[name] = {
                "revised_score": round1.get(name, {}).get("score", 0),
                "response": "",
                "available": False,
            }

    if on_round_complete:
        on_round_complete(2, round2)

    # ── Round 3: Chairman verdict ──────────────────────────────────
    round3 = _r3_chairman(query, candidate_name, round1, round2)

    if on_round_complete:
        on_round_complete(3, round3)

    return {
        "candidate_name": candidate_name,
        "query": query,
        "round1": round1,
        "round2": round2,
        "round3": round3,
        # convenience aliases for backward compat with rag_pipeline
        "consensus_score":  round3["final_score"],
        "panel_verdict":    round3["panel_verdict"],
        "verdict_emoji":    round3.get("verdict_emoji", "🟡"),
        "judges_available": sum(1 for a in round1.values() if a.get("available")),
        "score_breakdown": {
            "groq":   round2.get("groq",   {}).get("revised_score", round1.get("groq",   {}).get("score", 0)),
            "qwen": round2.get("qwen", {}).get("revised_score", round1.get("qwen", {}).get("score", 0)),
            "ollama": round2.get("ollama", {}).get("revised_score", round1.get("ollama", {}).get("score", 0)),
        },
        "rated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
