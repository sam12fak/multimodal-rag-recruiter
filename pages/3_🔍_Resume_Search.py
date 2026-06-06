"""RAG Resume Search System — Streamlit UI"""
import os
import sys
import time
import pandas as pd
import streamlit as st
from datetime import datetime

# ── Ensure module is importable ──────────────────────────────────────
# Since we are in pages/ dir, we need to add the parent directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from resume_search.config import RESUME_DIR
from resume_search.parser import parse_resume
from resume_search.chunker import chunk_resume
from resume_search.metadata_extractor import extract_metadata
from resume_search.embeddings import (
    index_resume, delete_resume, get_all_indexed_resumes,
    get_stats, clear_database, get_collection,
)
from resume_search.rag_pipeline import search_resumes
from resume_search.sheets_client import get_all_jds_df
from resume_search.multi_rater import rate_resume

# ═════════════════════════════════════════════════════════════════════
# PAGE CONFIG & THEME
# ═════════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="Resume Search — RAG System",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

from resume_search.ui import apply_theme
apply_theme()

# ═════════════════════════════════════════════════════════════════════
# SESSION STATE
# ═════════════════════════════════════════════════════════════════════
if "search_results" not in st.session_state:
    st.session_state.search_results = None
if "upload_log" not in st.session_state:
    st.session_state.upload_log = []

# ═════════════════════════════════════════════════════════════════════
# HEADER
# ═════════════════════════════════════════════════════════════════════
st.title("🔍 Resume Search")
st.markdown("###### AI-Powered Resume Retrieval with RAG Pipeline")

with st.expander("ℹ️ **How to Use This Module**", expanded=False):
    st.markdown("""
    **Purpose:** Scrape your candidate database and find the best matches against your Active Job Descriptions using Semantic Search.
    
    1. **Index Database:** First, go to the **Upload Tab** to dump hundreds of Resumes (PDFs, DOCX). They are instantly localized into the Vector Database.
    2. **Automatic Fetch:** The Search tab automatically pulls whichever Job Descriptions you marked as 'Search=True' from the JD Manager.
    3. **Auto-Search:** Simply click Search. The system automatically converts the entire JD into a vector query and finds top matches.
    4. **Evaluate:** Found a good candidate? Click 'Dispatch to AI Council' to instantly send their resume to the multi-LLM debate panel.
    """)

# ═════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.header("⚙️ Settings")

    try:
        stats = get_stats()
        st.metric("Indexed Resumes", stats["total_resumes"])
        st.metric("Total Chunks", stats["total_chunks"])
    except Exception:
        st.metric("Indexed Resumes", 0)
        st.metric("Total Chunks", 0)

    st.divider()

    st.subheader("Search Options")
    top_k = st.slider("Results to show", 1, 20, 5)
    min_score = st.slider("Min match score", 0.0, 1.0, 0.1, 0.05)

    st.divider()
    st.info(
        "**How it works**\n\n"
        "1. Upload resumes (PDF/DOCX/TXT)\n"
        "2. System chunks & embeds them\n"
        "3. Search with natural language\n"
        "4. RAG pipeline finds best matches"
    )

# ═════════════════════════════════════════════════════════════════════
# TABS
# ═════════════════════════════════════════════════════════════════════
tab_search, tab_upload, tab_database = st.tabs(["🔍 Search", "📤 Upload", "🗄️ Database"])

# ─────────────────────────────────────────────────────────────────────
# TAB 1: SEARCH
# ─────────────────────────────────────────────────────────────────────
with tab_search:
    st.write("Search for candidates using active Job Descriptions from Google Sheets.")

    # Fetch active JDs
    try:
        jds_df = get_all_jds_df()
        if not jds_df.empty and "Search" in jds_df.columns:
            active_jds = jds_df[jds_df["Search"].astype(str).str.strip().str.upper() == "T"]
        else:
            active_jds = pd.DataFrame()
    except Exception as e:
        active_jds = None
        st.error(f"Failed to fetch Google Sheets JDs: {e}")

    if active_jds is None or active_jds.empty:
        st.warning("⚠️ No active Job Descriptions found. Go to the JD Manager tab and set 'Search' to True for a JD.")
        query = ""
        jd_title = ""
    else:
        # Create a mapping of title -> full description
        jd_mapping = {row["Job Title"]: row["Job Description"] for _, row in active_jds.iterrows()}
        jd_title = st.selectbox(
            "Select an Active Job Campaign",
            options=list(jd_mapping.keys()),
            key="jd_selector",
        )
        query = jd_mapping[jd_title]
        with st.expander("📄 View Campaign Text"):
            st.write(query)

    col_btn, col_examples = st.columns([1, 3])
    with col_btn:
        search_clicked = st.button("🔍 Search", type="primary", use_container_width=True, disabled=not bool(query))
    with col_examples:
        st.caption("💡 The semantic search engine automatically uses the entire 500+ word JD to scrape the database.")

    if search_clicked and query.strip():
        with st.spinner("Searching resumes..."):
            start_time = time.time()
            results = search_resumes(query, top_k=top_k)
            elapsed = time.time() - start_time

        st.session_state.search_results = results

        if results["total_found"] == 0:
            st.warning("No matching resumes found. Try uploading resumes first or broadening your search.")
        else:
            st.success(f"Found **{results['total_found']}** matching candidate(s) in **{elapsed:.2f}s**")

            # ── LLM Analysis ─────────────────────────────────
            with st.expander("🤖 AI Analysis", expanded=True):
                st.markdown(results["llm_analysis"])

            # ── Result Cards ─────────────────────────────────
            st.subheader("Matching Candidates")

            for i, res in enumerate(results["results"]):
                score = res["match_score"]
                if score < min_score:
                    continue

                # Score badge
                if score >= 0.5:
                    score_class = "score-high"
                elif score >= 0.3:
                    score_class = "score-mid"
                else:
                    score_class = "score-low"

                with st.container():
                    st.markdown(f"""
<div class="result-card">
    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
        <h3 style="margin:0; color:#a5b4fc !important;">{'🥇' if i==0 else '🥈' if i==1 else '🥉' if i==2 else '📄'} {res['candidate_name']}</h3>
        <span class="score-badge {score_class}">Score: {score:.3f}</span>
    </div>
    <p style="color:#64748b !important; margin:4px 0; font-size:0.85rem;">📁 {res['filename']}</p>
</div>
""", unsafe_allow_html=True)

                    # Matched sections
                    for sec in res["matched_sections"]:
                        with st.expander(f"🔗 {sec['section']} (score: {sec['score']:.3f})"):
                            st.text(sec["text_preview"])

                    # Buttons for Download and Evaluate
                    resume_path = os.path.join(RESUME_DIR, res["filename"])
                    col_dl, col_eval = st.columns([1, 1])
                    if os.path.exists(resume_path):
                        with col_dl:
                            with open(resume_path, "rb") as f:
                                st.download_button(
                                    f"📥 Download",
                                    data=f.read(),
                                    file_name=res["filename"],
                                    key=f"dl_{i}",
                                    use_container_width=True
                                )
                        with col_eval:
                            eval_clicked = st.button("⚖️ Dispatch to AI Council", key=f"eval_{i}", use_container_width=True)
                            
                        # If Evaluate is clicked, run the Multi-LLM Rater
                        if eval_clicked:
                            st.divider()
                            st.markdown(f"**🤖 AI Council Verdict for {res['candidate_name']}**")
                            with st.spinner(f"Council is reviewing {res['candidate_name']} against '{jd_title}'..."):
                                try:
                                    parsed_res = parse_resume(resume_path)
                                    candidate_text = parsed_res["text"]
                                    rating = rate_resume(candidate_text, query, res["candidate_name"])
                                    
                                    # Output the aggregated consensus
                                    score = rating["consensus_score"]
                                    verdict = rating["panel_verdict"]
                                    
                                    if score >= 75:
                                        badge = f"🟢 **{verdict}** ({score:.1f}/100)"
                                    elif score >= 55:
                                        badge = f"🟡 **{verdict}** ({score:.1f}/100)"
                                    else:
                                        badge = f"🔴 **{verdict}** ({score:.1f}/100)"
                                        
                                    st.success(f"**Panel Consensus:** {badge}")
                                    
                                    # Detailed breakdown
                                    cols = st.columns(3)
                                    judges = [
                                        ("Groq (Tech)", rating["groq_rating"]),
                                        ("Gemini (Comms)", rating["gemini_rating"]),
                                        ("Ollama (Culture)", rating["ollama_rating"]),
                                    ]
                                    for idx, (judge_name, j_data) in enumerate(judges):
                                        with cols[idx]:
                                            if j_data.get("ok"):
                                                st.markdown(f"**{judge_name}:** {j_data.get('score', 0)}/100")
                                                st.caption(f"_{j_data.get('verdict', '')}_")
                                            else:
                                                st.markdown(f"**{judge_name}:** ⚠️ Unavailable")
                                                
                                except Exception as e:
                                    st.error(f"Failed to generate AI council verdict: {e}")

                    st.divider()

    elif search_clicked:
        st.warning("Please enter a search query.")


# ─────────────────────────────────────────────────────────────────────
# TAB 2: UPLOAD
# ─────────────────────────────────────────────────────────────────────
with tab_upload:
    st.write("Upload resumes to index them for search. Supported formats: **PDF, DOCX, TXT**")

    uploaded_files = st.file_uploader(
        "Upload Resumes",
        type=["pdf", "docx", "doc", "txt"],
        accept_multiple_files=True,
        key="resume_uploader",
    )

    col_idx, col_preset, col_gdrive = st.columns([1, 1, 1])

    with col_idx:
        index_clicked = st.button("📥 Index Uploaded Resumes", type="primary", use_container_width=True)

    with col_preset:
        index_samples = st.button("📂 Index Sample Resumes", use_container_width=True)

    with col_gdrive:
        index_gdrive = st.button("☁️ Index G-Drive Resumes", use_container_width=True)

    if index_clicked and uploaded_files:
        progress = st.progress(0)
        status = st.empty()

        for i, uploaded_file in enumerate(uploaded_files):
            status.text(f"Processing {uploaded_file.name} ({i+1}/{len(uploaded_files)})...")

            # Save to disk
            save_path = os.path.join(RESUME_DIR, uploaded_file.name)
            with open(save_path, "wb") as f:
                f.write(uploaded_file.getbuffer())

            try:
                # Parse
                parsed = parse_resume(save_path)
                if not parsed["text"].strip():
                    st.warning(f"⚠️ No text extracted from {uploaded_file.name}. Skipping.")
                    continue

                # Extract metadata
                status.text(f"Extracting metadata from {uploaded_file.name}...")
                metadata = extract_metadata(parsed["text"])

                # Chunk
                chunks = chunk_resume(parsed["text"], parsed["filename"], metadata["candidate_name"])

                # Add metadata to chunks
                for chunk in chunks:
                    chunk["metadata"]["skills"] = ", ".join(metadata.get("skills", []))
                    chunk["metadata"]["experience_years"] = str(metadata.get("total_experience_years", 0))
                    chunk["metadata"]["education"] = metadata.get("education", "")
                    chunk["metadata"]["current_role"] = metadata.get("current_role", "")

                # Index
                status.text(f"Indexing {uploaded_file.name} ({len(chunks)} chunks)...")
                count = index_resume(chunks, parsed["file_hash"])

                st.session_state.upload_log.append({
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                    "filename": uploaded_file.name,
                    "candidate": metadata["candidate_name"],
                    "chunks": len(chunks),
                    "indexed": count,
                    "status": "✅ Indexed" if count > 0 else "⏭️ Already exists",
                })

            except Exception as e:
                st.error(f"❌ Error processing {uploaded_file.name}: {e}")
                st.session_state.upload_log.append({
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                    "filename": uploaded_file.name,
                    "candidate": "—",
                    "chunks": 0,
                    "indexed": 0,
                    "status": f"❌ Error: {e}",
                })

            progress.progress((i + 1) / len(uploaded_files))

        status.text("Done!")
        st.success(f"Processed {len(uploaded_files)} file(s).")

    # Index sample resumes from disk
    if index_samples:
        if not os.path.exists(RESUME_DIR):
            st.warning("No resumes/ folder found.")
        else:
            sample_files = [f for f in os.listdir(RESUME_DIR) if f.endswith((".txt", ".pdf", ".docx"))]
            if not sample_files:
                st.warning("No resume files found in resumes/ folder.")
            else:
                progress = st.progress(0)
                status = st.empty()

                for i, fname in enumerate(sample_files):
                    fpath = os.path.join(RESUME_DIR, fname)
                    status.text(f"Processing {fname} ({i+1}/{len(sample_files)})...")

                    try:
                        parsed = parse_resume(fpath)
                        if not parsed["text"].strip():
                            continue

                        metadata = extract_metadata(parsed["text"])
                        chunks = chunk_resume(parsed["text"], parsed["filename"], metadata["candidate_name"])

                        for chunk in chunks:
                            chunk["metadata"]["skills"] = ", ".join(metadata.get("skills", []))
                            chunk["metadata"]["experience_years"] = str(metadata.get("total_experience_years", 0))
                            chunk["metadata"]["education"] = metadata.get("education", "")
                            chunk["metadata"]["current_role"] = metadata.get("current_role", "")

                        count = index_resume(chunks, parsed["file_hash"])

                        st.session_state.upload_log.append({
                            "timestamp": datetime.now().strftime("%H:%M:%S"),
                            "filename": fname,
                            "candidate": metadata["candidate_name"],
                            "chunks": len(chunks),
                            "indexed": count,
                            "status": "✅ Indexed" if count > 0 else "⏭️ Already exists",
                        })

                    except Exception as e:
                        st.error(f"❌ Error: {fname}: {e}")

                    progress.progress((i + 1) / len(sample_files))

                status.text("Done!")
                st.success(f"Indexed {len(sample_files)} sample resume(s).")

    # Index resumes from G Drive
    if index_gdrive:
        gdrive_dir = r"G:\My Drive\Resumes"
        import shutil
        if not os.path.exists(gdrive_dir):
            st.warning(f"Google Drive folder not found at {gdrive_dir}")
        else:
            gdrive_files = [f for f in os.listdir(gdrive_dir) if f.endswith((".txt", ".pdf", ".docx", ".doc"))]
            if not gdrive_files:
                st.warning(f"No resume files found in {gdrive_dir}.")
            else:
                progress = st.progress(0)
                status = st.empty()

                for i, fname in enumerate(gdrive_files):
                    status.text(f"Processing {fname} ({i+1}/{len(gdrive_files)})...")

                    # Copy from G Drive to local RESUME_DIR
                    src_path = os.path.join(gdrive_dir, fname)
                    dest_path = os.path.join(RESUME_DIR, fname)
                    
                    try:
                        shutil.copy2(src_path, dest_path)
                    except Exception as e:
                        st.error(f"Error copying {fname}: {e}")
                        continue

                    try:
                        parsed = parse_resume(dest_path)
                        if not parsed["text"].strip():
                            continue

                        metadata = extract_metadata(parsed["text"])
                        chunks = chunk_resume(parsed["text"], parsed["filename"], metadata["candidate_name"])

                        for chunk in chunks:
                            chunk["metadata"]["skills"] = ", ".join(metadata.get("skills", []))
                            chunk["metadata"]["experience_years"] = str(metadata.get("total_experience_years", 0))
                            chunk["metadata"]["education"] = metadata.get("education", "")
                            chunk["metadata"]["current_role"] = metadata.get("current_role", "")

                        count = index_resume(chunks, parsed["file_hash"])

                        st.session_state.upload_log.append({
                            "timestamp": datetime.now().strftime("%H:%M:%S"),
                            "filename": fname,
                            "candidate": metadata["candidate_name"],
                            "chunks": len(chunks),
                            "indexed": count,
                            "status": "✅ Indexed" if count > 0 else "⏭️ Already exists",
                        })

                    except Exception as e:
                        st.error(f"❌ Error: {fname}: {e}")

                    progress.progress((i + 1) / len(gdrive_files))

                status.text("Done!")
                st.success(f"Indexed {len(gdrive_files)} resume(s) from G-Drive.")

    # Upload log
    if st.session_state.upload_log:
        st.subheader("Upload History")
        for entry in reversed(st.session_state.upload_log[-20:]):
            st.markdown(
                f"**{entry['timestamp']}** — `{entry['filename']}` → "
                f"{entry['candidate']} | {entry['chunks']} chunks | {entry['status']}"
            )


# ─────────────────────────────────────────────────────────────────────
# TAB 3: DATABASE
# ─────────────────────────────────────────────────────────────────────
with tab_database:
    st.write("Manage the vector database of indexed resumes.")

    try:
        stats = get_stats()
    except Exception:
        stats = {"total_resumes": 0, "total_chunks": 0, "collection_name": "resume_chunks"}

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Resumes", stats["total_resumes"])
    with col2:
        st.metric("Total Chunks", stats["total_chunks"])
    with col3:
        st.metric("Collection", stats["collection_name"])

    st.divider()

    # List all indexed resumes
    st.subheader("Indexed Resumes")

    try:
        resumes = get_all_indexed_resumes()
    except Exception:
        resumes = []

    if resumes:
        for res in resumes:
            col_info, col_action = st.columns([4, 1])
            with col_info:
                st.markdown(
                    f"**{res['candidate_name']}** — `{res['filename']}` — "
                    f"{res['chunk_count']} chunks"
                )
            with col_action:
                if st.button("🗑️ Delete", key=f"del_{res['filename']}"):
                    deleted = delete_resume(res["filename"])
                    st.success(f"Deleted {deleted} chunks for {res['filename']}")
                    st.rerun()
    else:
        st.info("No resumes indexed yet. Go to the **Upload** tab to add resumes.")

    st.divider()

    # Danger zone
    st.subheader("⚠️ Danger Zone")
    col_clear, col_confirm = st.columns([1, 3])
    with col_clear:
        if st.button("🗑️ Clear Entire Database", type="secondary"):
            st.session_state["confirm_clear"] = True

    if st.session_state.get("confirm_clear"):
        st.warning("This will delete ALL indexed resume data. This cannot be undone.")
        col_yes, col_no = st.columns(2)
        with col_yes:
            if st.button("✅ Yes, clear everything"):
                clear_database()
                st.session_state["confirm_clear"] = False
                st.success("Database cleared.")
                st.rerun()
        with col_no:
            if st.button("❌ Cancel"):
                st.session_state["confirm_clear"] = False
                st.rerun()
