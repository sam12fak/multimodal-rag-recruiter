"""⚖️ Council of AI — Multi-LLM Resume Rating Debate Panel."""
import os
import sys
import time
import streamlit as st

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from resume_search.config import (
    RESUME_DIR, OLLAMA_BASE_URL,
    OLLAMA_MODEL, OLLAMA_STRATEGIST_MODEL, GROQ_MODEL,
)
from resume_search.parser import parse_resume
from resume_search.metadata_extractor import extract_metadata
from resume_search.multi_rater import rate_resume, PERSONAS

# ═══════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ═══════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Council of AI — Resume Rater",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded",
)

from resume_search.ui import apply_theme
apply_theme()

# ═══════════════════════════════════════════════════════════════════
# SESSION STATE
# ═══════════════════════════════════════════════════════════════════
for k in ["council_result", "compare_results"]:
    if k not in st.session_state:
        st.session_state[k] = None if k == "council_result" else []


# ═══════════════════════════════════════════════════════════════════
# HEADER
# ═══════════════════════════════════════════════════════════════════
st.title("⚖️ Council of AI")
st.markdown("###### Three LLM judges deliberate, debate, and deliver a final verdict on every resume")

with st.expander("ℹ️ **How to Use This Module**", expanded=False):
    st.markdown("""
    **Purpose:** Evaluate candidates using a multi-agent AI panel that reads, scores, and debates their qualifications.
    
    1. **Summon Council:** To evaluate a single candidate, enter the requirement in the *Council Session* tab, select their resume, and click *Convene*.
    2. **Debate Phases:** The AI Council operates in 3 Rounds: Independent Assessment, Debate/Response, and the Chairman's Final Verdict.
    3. **Compare Candidates:** Go to the *Compare Candidates* tab to run the Council on multiple resumes simultaneously, ranking them on a leaderboard.
    """)

# ═══════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown('<div style="font-size: 1.6rem; font-weight: 800; color: #f8fafc; margin-bottom: 16px;">🏛️ The Council</div>', unsafe_allow_html=True)
    st.markdown(f"""
| | Judge | Model |
|---|---|---|
| 🔵 | **The Analyst** | `{GROQ_MODEL}` |
| 🟣 | **The Strategist** | `{OLLAMA_STRATEGIST_MODEL}` |
| 🟠 | **The Mentor** | `{OLLAMA_MODEL}` |
| 👑 | **Chairman** | `{GROQ_MODEL}` |
""")
    st.divider()
    st.markdown('<div style="font-size: 1.3rem; font-weight: 700; color: #e2e8f0; margin-bottom: 12px;">🔄 Debate Protocol</div>', unsafe_allow_html=True)
    st.markdown("""
**Round 1** — Each judge independently reads the resume and scores it

**Round 2** — Each judge reads the others' views and RESPONDS: agrees, challenges, revises score

**Round 3** — The Chairman synthesizes the full debate into a final verdict
""")
    st.divider()
    st.markdown("🔵 Groq ✅")
    st.markdown(f"🟣 Qwen `{OLLAMA_STRATEGIST_MODEL}` — needs `ollama serve`")
    st.markdown(f"🟠 Ollama `{OLLAMA_MODEL}` — needs `ollama serve`")


# ═══════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════

def score_color(s: int) -> str:
    if s >= 75: return "#34d399"
    if s >= 55: return "#fbbf24"
    return "#f87171"


def render_r1_card(judge: str, a: dict):
    """Render initial assessment card."""
    import html as _html
    p = PERSONAS[judge]
    if not a.get("available"):
        st.markdown(f"""
<div class="unavailable-card">
    <div style="font-size:1.8rem">{p['icon']}</div>
    <div style="font-weight:700;margin:6px 0;">{p['name']}</div>
    <div>⚠️ Unavailable — {_html.escape(str(a.get('error',''))[:80])}</div>
</div>""", unsafe_allow_html=True)
        return

    sc = a["score"]
    col = score_color(sc)
    pts = "".join(
        f'<div class="key-point"><span style="color:{col}">▸</span> {_html.escape(str(pt))}</div>'
        for pt in a.get("key_points", [])[:3]
    )
    st.markdown(f"""
<div class="judge-card">
    <div class="judge-header" style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
        <span class="judge-icon" style="font-size: 2rem;">{p['icon']}</span>
        <div>
            <div class="judge-name" style="font-weight: 800; font-size: 1.6rem; color: #f8fafc;">{p['name']}</div>
            <div class="judge-model">{p['model']}</div>
        </div>
    </div>
    <div class="score-badge" style="color:{col};">{sc}<span style="font-size:1rem;color:#475569">/100</span></div>
    <div class="verdict-label">{_html.escape(str(a.get('verdict_label','')))}</div>
    <div class="summary-text">{_html.escape(str(a.get('summary','')))}</div>
    {pts}
</div>""", unsafe_allow_html=True)


def render_r2_card(judge: str, d: dict, r1_score: int):
    """Render debate response card."""
    import html as _html
    p = PERSONAS[judge]

    border_colors = {"groq": "#38bdf8", "qwen": "#a78bfa", "ollama": "#fb923c"}
    bc = border_colors.get(judge, "#6366f1")

    if not d.get("available"):
        st.markdown(f"""
<div class="debate-card" style="border-left-color:{bc};">
    <span style="color:{bc}">{p['icon']} {p['name']}</span>
    <div style="color:#475569;font-size:0.8rem;margin-top:6px;">⚠️ Did not respond</div>
</div>""", unsafe_allow_html=True)
        return

    rev = d.get("revised_score", r1_score)
    delta = rev - r1_score
    delta_str = f"{'▲' if delta > 0 else '▼' if delta < 0 else '—'} {abs(delta)}" if delta != 0 else "unchanged"
    delta_col = "#34d399" if delta > 0 else "#f87171" if delta < 0 else "#64748b"

    agrees = "".join(f'<span class="agree-tag">✓ agrees with {_html.escape(str(a))}</span>' for a in d.get("agrees_with", []))
    challenges = "".join(f'<span class="challenge-tag">✗ {_html.escape(str(c))}</span>' for c in d.get("challenges", [])[:2])

    st.markdown(f"""
<div class="debate-card" style="border-left-color:{bc};">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
        <span style="color:{bc}; font-weight: 900; font-size: 1.4rem;">{p['icon']} {p['name']}</span>
        <div>
            <span class="revised-score" style="color:{score_color(rev)}">{rev}/100</span>
            <span style="font-size:0.72rem;color:{delta_col};margin-left:6px;">{delta_str}</span>
        </div>
    </div>
    <div class="debate-text">"{_html.escape(str(d.get('response','')))[:500]}"</div>
    <div style="margin-top:8px;">{agrees}{challenges}</div>
    <div class="stance-text">→ {_html.escape(str(d.get('final_stance','')))}</div>
</div>""", unsafe_allow_html=True)


def render_chairman(r3: dict):
    """Render the chairman's final verdict."""
    if not r3.get("available", True):
        st.warning("Chairman synthesis unavailable.")
        return

    import html as _html

    fs = r3["final_score"]
    col = score_color(fs)
    ve = r3.get("verdict_emoji", "🟡")
    vt = r3["panel_verdict"]

    consensus_map = {
        "Unanimous": "🟢 Unanimous",
        "Majority": "🟡 Majority",
        "Split": "🔴 Split Decision",
    }
    consensus_label = consensus_map.get(r3.get("council_consensus", ""), r3.get("council_consensus", ""))

    # ── Score + Verdict header ─────────────────────────
    st.markdown(f"""
<div class="chairman-box">
    <div style="text-align:center;margin-bottom:20px;">
        <div style="font-size:0.8rem;color:#64748b;text-transform:uppercase;letter-spacing:0.12em;margin-bottom:10px;">
            👑 Chairman's Final Verdict
        </div>
        <div class="chairman-score">{fs}</div>
        <div class="verdict-big" style="color:{col};margin:8px 0;">{ve} {vt}</div>
        <span class="consensus-tag">{consensus_label}</span>
    </div>
</div>""", unsafe_allow_html=True)

    # ── Chairman summary ──────────────────────────────
    summary = _html.escape(r3.get("chairman_summary", ""))
    if summary:
        st.markdown(f"""
<div style="font-size:0.88rem;color:#cbd5e1;line-height:1.75;margin-bottom:16px;
     padding:14px;background:rgba(99,102,241,0.05);border-radius:12px;
     border-left:3px solid rgba(99,102,241,0.4);">
    {summary}
</div>""", unsafe_allow_html=True)

    # ── Deciding factors ──────────────────────────────
    factors = r3.get("deciding_factors", [])
    if factors:
        factors_html = "".join(
            f'<div class="deciding-factor"><span style="color:{col}">◆</span> {_html.escape(str(f))}</div>'
            for f in factors
        )
        st.markdown(f"""
<div style="margin-bottom:12px;">
    <div style="font-size:0.75rem;text-transform:uppercase;letter-spacing:0.1em;color:#64748b;margin-bottom:8px;">
        Deciding Factors
    </div>
    {factors_html}
</div>""", unsafe_allow_html=True)

    # ── Dissenting view ───────────────────────────────
    dissent = r3.get("dissenting_view", "None")
    if dissent and dissent.lower() not in ("none", ""):
        st.markdown(f"""
<div style="margin-top:14px;padding:10px 14px;background:rgba(248,113,113,0.07);
     border-radius:10px;font-size:0.8rem;color:#f87171;border:1px solid rgba(248,113,113,0.15);">
    ⚖️ Dissent: {_html.escape(dissent)}
</div>""", unsafe_allow_html=True)

    # ── Recommendation ────────────────────────────────
    rec = r3.get("recommendation", "")
    if rec:
        st.markdown(f"""
<div class="recommendation-box">💡 {_html.escape(rec)}</div>""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════
# TABS
# ═══════════════════════════════════════════════════════════════════
tab_council, tab_compare = st.tabs(["🏛️ Council Session", "📊 Compare Candidates"])

# ────────────────────────────────────────────────────────────────
# TAB 1: SINGLE COUNCIL SESSION
# ────────────────────────────────────────────────────────────────
with tab_council:
    st.write("The council will debate a resume through three rounds before delivering a verdict.")

    query = st.text_area(
        "Job Requirement",
        placeholder='e.g. "Senior Python developer with NLP, FastAPI, and cloud deployment experience"',
        height=85, key="council_query",
    )

    src = st.radio("Resume source", ["📂 From folder", "📤 Upload"], horizontal=True)

    resume_text = ""
    candidate_name = "Unknown"

    if src == "📂 From folder":
        files = [f for f in os.listdir(RESUME_DIR) if f.endswith((".pdf", ".docx", ".txt"))] \
            if os.path.exists(RESUME_DIR) else []
        if files:
            chosen = st.selectbox("Select resume", files, key="council_pick")
            if chosen:
                try:
                    parsed = parse_resume(os.path.join(RESUME_DIR, chosen))
                    resume_text = parsed["text"]
                    meta = extract_metadata(resume_text)
                    candidate_name = meta.get("candidate_name", chosen)
                    st.caption(f"👤 **{candidate_name}** · {len(resume_text)} chars")
                except Exception as e:
                    st.error(str(e))
        else:
            st.info("No resumes found. Upload one or index via the Resume Search page.")
    else:
        uf = st.file_uploader("Upload", type=["pdf", "docx", "txt"], key="council_upload")
        if uf:
            sp = os.path.join(RESUME_DIR, uf.name)
            with open(sp, "wb") as f: f.write(uf.getbuffer())
            try:
                parsed = parse_resume(sp)
                resume_text = parsed["text"]
                meta = extract_metadata(resume_text)
                candidate_name = meta.get("candidate_name", uf.name)
                st.caption(f"👤 **{candidate_name}** · {len(resume_text)} chars")
            except Exception as e:
                st.error(str(e))

    convene_btn = st.button(
        "🏛️ Convene the Council",
        type="primary",
        disabled=not (resume_text and query.strip()),
    )

    if convene_btn and resume_text and query.strip():
        st.session_state.council_result = None
        with st.spinner("⚡ Round 1 — Judges reading the resume…"):
            t0 = time.time()
            result = rate_resume(resume_text, query.strip(), candidate_name)
            elapsed = time.time() - t0
        st.session_state.council_result = result
        st.success(f"Council concluded in **{elapsed:.1f}s** · {result['judges_available']}/3 judges present")

    # ── Render debate ─────────────────────────────────────────────
    res = st.session_state.council_result
    if res:
        st.markdown(f'<div style="font-size: 2rem; font-weight: 800; color: #f8fafc; border-bottom: 2px solid #334155; padding-bottom: 15px; margin-bottom: 8px; margin-top: 24px;">📋 Council Dossier: {res["candidate_name"]}</div>', unsafe_allow_html=True)
        st.caption(f"_{res['query']}_  ·  {res['rated_at']}")

        # ── Round 1 ──────────────────────────────────
        st.markdown("""
<div class="round-header">
    <span class="round-num">Round 1</span>
    <span style="color:#94a3b8;font-size:0.9rem;">Independent Assessments — each judge reads the resume in isolation</span>
</div>""", unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3)
        with c1: render_r1_card("groq", res["round1"]["groq"])
        with c2: render_r1_card("qwen", res["round1"]["qwen"])
        with c3: render_r1_card("ollama", res["round1"]["ollama"])

        # ── Round 2 ──────────────────────────────────
        st.markdown("""
<div class="round-header">
    <span class="round-num">Round 2</span>
    <span style="color:#94a3b8;font-size:0.9rem;">Council Debate — judges respond to each other, agree or challenge, revise their scores</span>
</div>""", unsafe_allow_html=True)

        d1, d2, d3 = st.columns(3)
        with d1:
            render_r2_card("groq", res["round2"].get("groq", {}), res["round1"]["groq"].get("score", 0))
        with d2:
            render_r2_card("qwen", res["round2"].get("qwen", {}), res["round1"]["qwen"].get("score", 0))
        with d3:
            render_r2_card("ollama", res["round2"].get("ollama", {}), res["round1"]["ollama"].get("score", 0))

        # ── Round 3 ──────────────────────────────────
        st.markdown("""
<div class="round-header">
    <span class="round-num">Round 3</span>
    <span style="color:#94a3b8;font-size:0.9rem;">Chairman's Verdict — synthesizes the full debate into a final ruling</span>
</div>""", unsafe_allow_html=True)

        render_chairman(res["round3"])

# ────────────────────────────────────────────────────────────────
# TAB 2: COMPARE MULTIPLE CANDIDATES
# ────────────────────────────────────────────────────────────────
with tab_compare:
    st.write("Run the full council debate for multiple candidates and compare verdicts.")

    cq = st.text_area(
        "Job Requirement",
        placeholder='e.g. "DevOps engineer with Kubernetes + CI/CD + 3+ years cloud experience"',
        height=85, key="compare_query2",
    )

    all_files = [f for f in os.listdir(RESUME_DIR) if f.endswith((".pdf", ".docx", ".txt"))] \
        if os.path.exists(RESUME_DIR) else []
    selected = st.multiselect("Select candidates to compare", all_files, key="compare_sel2")

    run_btn = st.button(
        f"🏛️ Convene for {len(selected)} Candidate(s)",
        type="primary",
        disabled=not (selected and cq.strip()),
    )

    if run_btn and selected and cq.strip():
        compare_results = []
        prog = st.progress(0)
        status = st.empty()
        for i, fname in enumerate(selected):
            status.text(f"Council reviewing: {fname} ({i+1}/{len(selected)})…")
            try:
                parsed = parse_resume(os.path.join(RESUME_DIR, fname))
                if not parsed["text"].strip(): continue
                meta = extract_metadata(parsed["text"])
                cname = meta.get("candidate_name", fname)
                r = rate_resume(parsed["text"], cq.strip(), cname)
                compare_results.append(r)
            except Exception as e:
                st.error(f"Error with {fname}: {e}")
            prog.progress((i + 1) / len(selected))
        status.text("Council adjourned.")
        compare_results.sort(key=lambda x: x["consensus_score"], reverse=True)
        st.session_state.compare_results = compare_results

    if st.session_state.compare_results:
        st.markdown('<div style="font-size: 1.8rem; font-weight: 800; color: #f8fafc; margin: 30px 0 20px 0;">📊 Council Comparison</div>', unsafe_allow_html=True)
        import pandas as pd
        medals = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]
        rows = []
        for i, r in enumerate(st.session_state.compare_results):
            sb = r["score_breakdown"]
            r3 = r.get("round3", {})
            rows.append({
                "": medals[min(i, len(medals)-1)],
                "Candidate": r["candidate_name"],
                "Final Score": r["consensus_score"],
                "Verdict": f"{r['verdict_emoji']} {r['panel_verdict']}",
                "Consensus": r3.get("council_consensus", "—"),
                "🔵 Analyst": sb["groq"],
                "🟣 Strategist": sb["qwen"],
                "🟠 Mentor": sb["ollama"],
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

        st.markdown('<div style="font-size: 1.8rem; font-weight: 800; color: #f8fafc; margin: 40px 0 20px 0;">📜 Full Council Transcripts</div>', unsafe_allow_html=True)
        for r in st.session_state.compare_results:
            with st.expander(
                f"{r.get('verdict_emoji','🟡')} {r['candidate_name']} — "
                f"Score: {r['consensus_score']} · {r['panel_verdict']}"
            ):
                c1, c2, c3 = st.columns(3)
                with c1: render_r1_card("groq", r["round1"]["groq"])
                with c2: render_r1_card("qwen", r["round1"].get("qwen", {}))
                with c3: render_r1_card("ollama", r["round1"].get("ollama", {}))
                st.markdown('<div style="font-size: 1.4rem; font-weight: 700; color: #f8fafc; margin: 24px 0 16px 0;">🗣️ Debate Round</div>', unsafe_allow_html=True)
                d1, d2, d3 = st.columns(3)
                with d1: render_r2_card("groq", r["round2"].get("groq", {}), r["round1"]["groq"].get("score", 0))
                with d2: render_r2_card("qwen", r["round2"].get("qwen", {}), r["round1"].get("qwen", {}).get("score", 0))
                with d3: render_r2_card("ollama", r["round2"].get("ollama", {}), r["round1"].get("ollama", {}).get("score", 0))
                render_chairman(r.get("round3", {}))
