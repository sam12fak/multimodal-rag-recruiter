"""RAG pipeline: retrieve → build prompt → call LLM → parse response."""
import json
import re
import requests
import os
from typing import List, Dict
from . import retriever
from .config import GROQ_API_KEY, GROQ_MODEL, GROQ_API_URL, TOP_K, RESUME_DIR


def _call_groq(prompt: str) -> str:
    """Call Groq API for RAG generation."""
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }
    data = {
        "model": GROQ_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an AI recruiter assistant. You help find the best candidates "
                    "based on resume data. Always be specific and cite evidence from the "
                    "resume chunks provided. Return structured, actionable results."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    try:
        resp = requests.post(GROQ_API_URL, headers=headers, json=data, timeout=30)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except Exception as e:
        print(f"[rag_pipeline] Groq API error: {e}")
        return ""


def _clean_response(text: str) -> str:
    """Strip <think> tags and markdown fences."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```\w*\n?", "", text)
        text = re.sub(r"\n?```$", "", text)
    return text.strip()


def search_resumes(query: str, top_k: int = TOP_K, filters: dict = None, multi_rate: bool = False) -> dict:
    """
    End-to-end RAG search pipeline.

    1. Retrieve top matching chunks from FAISS
    2. Build context from retrieved chunks
    3. Send to Groq LLM for analysis
    4. Optionally run multi-LLM panel rating for each result
    5. Return structured results

    Args:
        multi_rate: If True, attach panel_rating (Groq+Gemini+Ollama) to each result.

    Returns:
        dict with keys: query, results (list), llm_analysis (str), total_found (int)
    """
    # Step 1: Retrieve
    retrieved = retriever.search(query, top_k=top_k, filters=filters)

    if not retrieved:
        return {
            "query": query,
            "results": [],
            "llm_analysis": "No matching resumes found. Try uploading resumes first or broadening your search query.",
            "total_found": 0,
        }

    # Step 2: Build context
    context_parts = []
    for i, res in enumerate(retrieved):
        chunk_texts = "\n".join(
            f"  [{c['section']}]: {c['text'][:500]}" for c in res["chunks"][:3]
        )
        context_parts.append(
            f"--- Resume {i+1}: {res['candidate_name']} (file: {res['filename']}, "
            f"match score: {res['best_score']:.2f}) ---\n{chunk_texts}"
        )

    context = "\n\n".join(context_parts)

    # Step 3: LLM prompt
    prompt = f"""Based on the following resume excerpts, answer the recruiter's query.

Query: "{query}"

Resume Data:
{context}

Instructions:
1. Analyze each candidate's fit for the query
2. Rank them from best to least match
3. For each candidate, provide:
   - Name
   - Key matching skills/experience
   - Estimated years of relevant experience
   - Brief summary of why they match
   - Match quality (Excellent / Good / Partial)
4. If a candidate doesn't match well, say so honestly

Return a clear, formatted response that a recruiter can quickly scan."""

    llm_response = _call_groq(prompt)
    llm_analysis = _clean_response(llm_response)

    # Step 4: Structure results
    results = []
    for res in retrieved:
        results.append({
            "candidate_name": res["candidate_name"],
            "filename": res["filename"],
            "match_score": round(res["best_score"], 3),
            "matched_sections": [
                {"section": c["section"], "text_preview": c["text"][:200], "score": round(c["score"], 3)}
                for c in res["chunks"][:3]
            ],
            "resume_link": f"/resumes/{res['filename']}",
        })

    # Step 5: Optional multi-LLM panel rating
    if multi_rate and results:
        try:
            from .multi_rater import rate_resume
            from .parser import parse_resume
            for r in results:
                fpath = os.path.join(RESUME_DIR, r["filename"])
                if os.path.exists(fpath):
                    parsed = parse_resume(fpath)
                    rating = rate_resume(parsed["text"], query, r["candidate_name"])
                    r["panel_rating"] = {
                        "consensus_score":  rating["consensus_score"],
                        "panel_verdict":    rating["panel_verdict"],
                        "verdict_emoji":    rating["verdict_emoji"],
                        "score_breakdown":  rating["score_breakdown"],
                    }
        except Exception as e:
            print(f"[rag_pipeline] multi_rate error: {e}")

    return {
        "query": query,
        "results": results,
        "llm_analysis": llm_analysis,
        "total_found": len(results),
    }
