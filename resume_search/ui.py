import streamlit as st

def apply_theme():
    """Injects the global CSS theme with the aurora animated gradient."""
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

.stApp {
    background-color: #0b0f19;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #f1f5f9;
}

h1 {
    color: #f8fafc !important;
    font-weight: 700;
    letter-spacing: -0.5px;
    font-size: 2.2rem !important;
}
h2 {
    color: #e2e8f0 !important;
    font-weight: 600;
    font-size: 1.4rem !important;
}
h3 { color: #cbd5e1 !important; font-weight: 600; }
h4, h5, h6 { color: #94a3b8 !important; font-weight: 500; }
.stMarkdown, p, label { color: #cbd5e1 !important; }

/* Subtle glassmorphism for containers without neon */
.stExpander, .stForm, div[data-testid="stSidebarUserContent"], div[data-testid="stForm"] {
    background: rgba(30, 41, 59, 0.4);
    border-radius: 12px;
    border: 1px solid rgba(148, 163, 184, 0.15);
    padding: 1.25rem;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    transition: all 0.2s ease-in-out;
}
.stExpander:hover, .stForm:hover, div[data-testid="stForm"]:hover {
    border-color: rgba(99, 102, 241, 0.4);
    box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
}

/* Professional solid buttons */
.stButton > button {
    background-color: #4f46e5 !important;
    color: #ffffff !important; 
    border: 1px solid #4338ca !important; 
    border-radius: 8px !important;
    padding: 0.6rem 1.2rem !important; 
    font-weight: 500 !important; 
    font-size: 0.9rem !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05) !important;
}
.stButton > button:hover {
    background-color: #4338ca !important;
    border-color: #3730a3 !important;
    transform: translateY(-1px) !important;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06) !important;
}
.stButton > button:disabled {
    opacity: 0.6 !important;
    cursor: not-allowed !important;
    transform: none !important;
    box-shadow: none !important;
    background-color: #334155 !important;
    border-color: #475569 !important;
}

/* Inputs */
.stTextInput > div > div > input,
.stNumberInput > div > div > input,
.stSelectbox > div > div > div,
.stTextArea > div > div > textarea {
    background: #1e293b !important;
    color: #f8fafc !important;
    border: 1px solid #334155;
    border-radius: 8px;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: #6366f1;
    box-shadow: 0 0 0 1px #6366f1;
}
::placeholder { color: #64748b !important; }

/* Sidebar */
section[data-testid="stSidebar"] {
    background-color: #0f172a;
    border-right: 1px solid #1e293b;
}

/* Metrics */
div[data-testid="stMetricValue"] {
    background: transparent; border: none; box-shadow: none; padding: 0;
    color: #f8fafc !important;
    font-family: 'JetBrains Mono', monospace;
    font-weight: 600; font-size: 1.6rem !important;
}
div[data-testid="stMetricLabel"] {
    color: #94a3b8 !important; font-size: 0.8rem;
    font-weight: 500;
}

/* Progress bar */
.stProgress > div > div > div > div {
    background-color: #4f46e5;
    border-radius: 999px;
}
.stProgress > div > div > div {
    background-color: #334155; 
    border-radius: 999px;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    background: transparent;
    border-radius: 0;
    padding: 0;
    border-bottom: 1px solid #334155;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 0;
    color: #94a3b8;
    font-weight: 500;
    padding: 10px 16px;
    border-bottom: 2px solid transparent !important;
}
.stTabs [aria-selected="true"] {
    background: transparent !important;
    color: #f8fafc !important;
    border-bottom: 2px solid #6366f1 !important;
}

/* File uploader */
.stFileUploader {
    border: 1px dashed #475569 !important;
    border-radius: 8px;
    background: rgba(30, 41, 59, 0.3);
}
.stFileUploader:hover {
    border-color: #6366f1 !important;
    background: rgba(30, 41, 59, 0.6);
}

.stAlert { 
    border-radius: 8px; 
    border: 1px solid #334155 !important; 
    font-size: 0.875rem; 
    background: #1e293b; 
}
hr { border-color: #1e293b !important; }

/* Scrollbar */
::-webkit-scrollbar { width: 8px; }
::-webkit-scrollbar-track { background: #0b0f19; }
::-webkit-scrollbar-thumb { background: #334155; border-radius: 4px; }
::-webkit-scrollbar-thumb:hover { background: #475569; }

.chairman-box {
    background: rgba(15, 23, 42, 0.6);
    border: 2px solid #38bdf8;
    border-radius: 16px;
    padding: 32px;
    margin-top: 24px;
    box-shadow: 0 0 15px rgba(56, 189, 248, 0.1);
}

.chairman-score {
    font-family: 'Inter', sans-serif;
    font-size: 5rem;
    font-weight: 800;
    color: #f8fafc;
    line-height: 1;
    text-shadow: 0 0 10px rgba(255, 255, 255, 0.2);
}

.verdict-big {
    font-size: 1.8rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-top: 12px;
}

.judge-card {
    background: rgba(30, 41, 59, 0.4);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 12px;
    padding: 24px;
    height: 100%;
    transition: all 0.2s ease-in-out;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
}
.judge-card:hover { 
    border-color: rgba(99, 102, 241, 0.5); 
    box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.2), 0 4px 6px -2px rgba(0, 0, 0, 0.1);
    transform: translateY(-2px);
}

/* Custom card styling for search results */
.debate-card {
    background: rgba(30, 41, 59, 0.4);
    border: 1px solid rgba(148, 163, 184, 0.2);
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 20px;
    transition: all 0.2s ease-in-out;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
}
.debate-card:hover {
    border-color: rgba(99, 102, 241, 0.5);
    box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.2), 0 4px 6px -2px rgba(0, 0, 0, 0.1);
    transform: translateY(-2px);
}
.result-card {
    background: #1e293b;
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 20px;
    margin-bottom: 16px;
    transition: all 0.2s ease;
}
.result-card:hover {
    border-color: #4f46e5;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
}
.round-header {
    display: flex;
    align-items: center;
    gap: 16px;
    margin: 40px 0 20px 0;
    padding-bottom: 12px;
    border-bottom: 2px solid #1e293b;
}

.round-num {
    background: #4f46e5;
    color: white;
    padding: 6px 18px;
    border-radius: 16px;
    font-size: 1.4rem;
    font-weight: 800;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    box-shadow: 0 4px 10px rgba(79, 70, 229, 0.4);
    font-family: 'JetBrains Mono', monospace;
}
.score-badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 16px;
    font-size: 0.8rem;
    font-weight: 500;
    font-family: 'JetBrains Mono', monospace;
}
.score-high { background: rgba(16, 185, 129, 0.1); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.2); }
.score-mid { background: rgba(245, 158, 11, 0.1); color: #f59e0b; border: 1px solid rgba(245, 158, 11, 0.2); }
.score-low { background: rgba(239, 68, 68, 0.1); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.2); }
</style>
""", unsafe_allow_html=True)
