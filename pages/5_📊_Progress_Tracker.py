import streamlit as st
import json
import os
import pandas as pd

st.set_page_config(
    page_title="Candidate Progress Tracker",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    from resume_search.ui import apply_theme
    apply_theme()
except ImportError:
    pass

st.title("📊 Candidate Progress Tracker")
st.markdown("Monitor and update the status of candidates in the hiring pipeline. **Edit the table directly** to update candidate stages.")

DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "candidates.json")

# Ensure the data file exists
if not os.path.exists(DATA_FILE):
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump([], f)

# Load data
@st.cache_data(ttl=0) # Refresh frequently
def load_candidates():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_candidates(data_list):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data_list, f, indent=2)

candidates = load_candidates()

if not candidates:
    st.info("No candidates found in the tracking database. Add candidates to see them here.")
    df = pd.DataFrame(columns=["id", "name", "role", "applied_date", "stage", "score", "notes"])
else:
    df = pd.DataFrame(candidates)
    if 'applied_date' in df.columns:
        df['applied_date'] = pd.to_datetime(df['applied_date'], errors='coerce').dt.date

# Metrics
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Candidates", len(df))

stages_count = df['stage'].value_counts() if not df.empty else pd.Series()

col2.metric("In Screening", stages_count.get("Screening", 0))
col3.metric("In Interviews", stages_count.get("Interview", 0))
col4.metric("Offers Made", stages_count.get("Offered", 0))

st.divider()

# Progress Tracker Table Editor
st.markdown("### 📋 Pipeline Editor")

# Define stages for the dropdown
STAGES = ["Applied", "Screening", "Interview", "Offered", "Hired", "Rejected"]

# We use st.data_editor to allow editing
edited_df = st.data_editor(
    df,
    column_config={
        "id": st.column_config.TextColumn("ID", disabled=True),
        "name": st.column_config.TextColumn("Candidate Name"),
        "role": st.column_config.TextColumn("Applied Role"),
        "applied_date": st.column_config.DateColumn("Date Applied"),
        "stage": st.column_config.SelectboxColumn(
            "Current Stage",
            help="The candidate's current stage in the pipeline",
            options=STAGES,
            required=True,
        ),
        "score": st.column_config.NumberColumn("AI Score", format="%d / 100"),
        "notes": st.column_config.TextColumn("Notes")
    },
    hide_index=True,
    num_rows="dynamic",
    use_container_width=True,
    key="candidate_editor"
)

# Detect if there are changes and save them
if st.button("💾 Save Changes", type="primary"):
    # Convert dataframe back to list of dicts
    # Handle NaN values and convert to None
    clean_df = edited_df.where(pd.notnull(edited_df), None)
    
    # Ensure IDs are string
    if 'id' in clean_df.columns:
        clean_df['id'] = clean_df['id'].astype(str)
        
    # Ensure dates are strings for JSON serialization
    if 'applied_date' in clean_df.columns:
        clean_df['applied_date'] = clean_df['applied_date'].astype(str)
        
    updated_candidates = clean_df.to_dict('records')
    save_candidates(updated_candidates)
    st.success("✅ Changes saved to database successfully!")
    st.rerun()

st.divider()
st.markdown("### 📈 Pipeline Visualization")
if not df.empty:
    # Prepare data for a simple pipeline funnel/bar chart
    stage_order = pd.CategoricalDtype(categories=STAGES, ordered=True)
    df['stage'] = df['stage'].astype(stage_order)
    pipeline_counts = df['stage'].value_counts().sort_index().reset_index()
    pipeline_counts.columns = ['Stage', 'Count']
    
    st.bar_chart(pipeline_counts.set_index('Stage'), color="#818cf8", height=300)
else:
    st.caption("Add candidates to view pipeline visualizations.")
