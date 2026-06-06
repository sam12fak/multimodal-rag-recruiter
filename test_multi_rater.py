"""Smoke test for the Council of AI multi-rater (3-round debate protocol)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))

from resume_search.parser import parse_resume
from resume_search.multi_rater import rate_resume

RESUME_DIR = os.path.join(os.path.dirname(__file__), "resumes")
SAMPLE = next(
    (os.path.join(RESUME_DIR, f) for f in os.listdir(RESUME_DIR)
     if f.endswith((".txt", ".pdf", ".docx"))),
    None,
) if os.path.exists(RESUME_DIR) else None

QUERY = "Python developer with 3+ years NLP and machine learning experience"

def test():
    assert SAMPLE, f"No resumes in {RESUME_DIR}"
    print(f"\n[TEST] Resume: {SAMPLE}")
    parsed = parse_resume(SAMPLE)
    assert parsed["text"].strip(), "Empty text"
    print(f"[TEST] Parsed OK — {len(parsed['text'])} chars")

    result = rate_resume(parsed["text"], QUERY, "Test Candidate")

    # Structure check (new 3-round keys)
    for key in ("round1", "round2", "round3", "consensus_score", "panel_verdict"):
        assert key in result, f"Missing key: {key}"

    # Round 1 checks
    for judge in ("groq", "gemini", "ollama"):
        a = result["round1"].get(judge, {})
        if a.get("available"):
            sc = a["score"]
            assert 0 <= sc <= 100, f"{judge} R1 score out of range: {sc}"
            print(f"[R1] {judge}: score={sc} | {a.get('verdict_label','')}")
        else:
            print(f"[R1] {judge}: UNAVAILABLE — {a.get('error','')[:60]}")

    # Round 2 checks
    for judge in ("groq", "gemini", "ollama"):
        d = result["round2"].get(judge, {})
        if d.get("available"):
            rs = d.get("revised_score", 0)
            assert 0 <= rs <= 100, f"{judge} R2 revised score out of range: {rs}"
            print(f"[R2] {judge}: revised={rs} | {d.get('final_stance','')[:60]}")
        else:
            print(f"[R2] {judge}: did not debate")

    # Round 3 check
    r3 = result["round3"]
    print(f"\n[R3] CHAIRMAN:")
    print(f"     Final Score : {r3.get('final_score', result['consensus_score'])}")
    print(f"     Verdict     : {r3.get('verdict_emoji','')} {r3.get('panel_verdict', result['panel_verdict'])}")
    print(f"     Consensus   : {r3.get('council_consensus','')}")
    print(f"     Summary     : {r3.get('chairman_summary','')[:120]}")
    print(f"     Recommend   : {r3.get('recommendation','')[:100]}")

    cs = result["consensus_score"]
    assert 0 <= cs <= 100
    print(f"\n=== COUNCIL SMOKE TEST PASSED  ·  Score: {cs}  ·  {result['verdict_emoji']} {result['panel_verdict']} ===")

if __name__ == "__main__":
    test()
