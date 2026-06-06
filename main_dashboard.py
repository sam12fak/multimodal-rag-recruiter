import streamlit as st

st.set_page_config(
    page_title="AI HR Suite | Workspace",
    page_icon="💼",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    from resume_search.ui import apply_theme
    apply_theme()
except ImportError:
    pass

st.markdown("""
<style>
/* Modern Premium Theme */
.stApp {
    background-color: #0f172a;
    color: #f8fafc;
}

.hero-section {
    text-align: center;
    padding: 4rem 1rem;
    background: radial-gradient(circle at 50% -20%, rgba(99, 102, 241, 0.15) 0%, rgba(15, 23, 42, 0) 60%);
    margin-bottom: 2rem;
    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.hero-title {
    font-size: 3.5rem;
    font-weight: 800;
    background: linear-gradient(135deg, #818cf8 0%, #c084fc 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 1rem;
}

.hero-subtitle {
    font-size: 1.25rem;
    color: #94a3b8;
    max-width: 600px;
    margin: 0 auto;
}

.card-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 1.5rem;
    padding: 1rem;
}

.feature-card {
    background: rgba(30, 41, 59, 0.4);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.05);
    border-radius: 20px;
    padding: 2rem;
    transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);
    height: 100%;
    display: flex;
    flex-direction: column;
}

.feature-card:hover {
    border-color: rgba(99, 102, 241, 0.3);
    box-shadow: 0 20px 40px -10px rgba(99, 102, 241, 0.1), inset 0 0 0 1px rgba(255, 255, 255, 0.1);
    transform: translateY(-5px);
    background: rgba(30, 41, 59, 0.7);
}

.feature-icon {
    font-size: 2.5rem;
    margin-bottom: 1rem;
    background: rgba(255,255,255,0.05);
    width: 60px;
    height: 60px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 14px;
}

.feature-title {
    color: #f8fafc;
    font-size: 1.25rem;
    font-weight: 600;
    margin-bottom: 0.75rem;
    display: flex;
    align-items: center;
    gap: 0.5rem;
}

.feature-desc {
    color: #94a3b8;
    font-size: 0.95rem;
    line-height: 1.6;
    flex-grow: 1;
}

.badge {
    font-size: 0.75rem;
    font-weight: 600;
    padding: 0.25rem 0.75rem;
    border-radius: 999px;
    letter-spacing: 0.05em;
    text-transform: uppercase;
}

.badge-purple { background: rgba(168, 85, 247, 0.15); color: #d8b4fe; }
.badge-emerald { background: rgba(16, 185, 129, 0.15); color: #6ee7b7; }
.badge-blue { background: rgba(59, 130, 246, 0.15); color: #93c5fd; }
.badge-pink { background: rgba(236, 72, 153, 0.15); color: #f9a8d4; }
.badge-amber { background: rgba(245, 158, 11, 0.15); color: #fcd34d; }

</style>
""", unsafe_allow_html=True)

# Hero Section
st.markdown("""
<div class="hero-section">
    <h1 class="hero-title">AI HR Suite</h1>
    <p class="hero-subtitle">Your intelligent, end-to-end recruitment and operations pipeline. Select a module from the sidebar to begin.</p>
</div>
""", unsafe_allow_html=True)

# Main Grid
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">📝</div>
        <div class="feature-title">Cognitive Curator <span class="badge badge-purple">Ad-hoc</span></div>
        <p class="feature-desc">Upload stand-alone edge-case documents (HR purchase orders, licenses) and use LLMs to automatically run validation checklists.</p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">⚖️</div>
        <div class="feature-title">AI Council Rater <span class="badge badge-pink">Verdict</span></div>
        <p class="feature-desc">Summon three independent LLM Personas to simultaneously read, debate, and score resumes to deliver a final unbiased hiring verdict.</p>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">📋</div>
        <div class="feature-title">JD Manager <span class="badge badge-emerald">Control</span></div>
        <p class="feature-desc">Define who you are hiring. Connect bi-directionally to your master DB, write new Job Descriptions, and activate them for the AI recruiter.</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">📊</div>
        <div class="feature-title">Progress Tracker <span class="badge badge-amber">Analytics</span></div>
        <p class="feature-desc">Interactive dashboard to monitor candidate pipelines. Update statuses, track interview stages, and manage your talent pool efficiently.</p>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">🔍</div>
        <div class="feature-title">RAG Resume Search <span class="badge badge-blue">Engine</span></div>
        <p class="feature-desc">Index your candidate database once into vector storage. The system automatically semantically matches candidates against Active JDs.</p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br><br><br>", unsafe_allow_html=True)
st.caption("Powered by Next-Gen LLMs | Designed for HR Efficiency")

