"""📝 Job Description Manager — Google Sheets Integration"""
import os
import sys
import streamlit as st
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from resume_search.sheets_client import get_all_jds_df, update_search_status, append_new_jd

# ═══════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ═══════════════════════════════════════════════════════════════════
st.set_page_config(
    page_title="JD Manager",
    page_icon="📝",
    layout="wide",
)

from resume_search.ui import apply_theme
apply_theme()

st.title("📝 Job Description Manager")

with st.expander("ℹ️ **How to Use This Module**", expanded=False):
    st.markdown("""
    **Purpose:** Define who you are hiring. This connects live to your master Google Sheet.
    
    1. **View Active Jobs:** The table below shows all JDs currently stored in your connected Google Sheet.
    2. **Activate for RAG:** Check the **Search** checkbox to mark a Job Description as Active.
    3. **Create New JD:** Scroll down to effortlessly add a new Job Description to the Google Sheet.
    4. **Drive the AI:** Whatever JD has 'Search' set to True here is automatically used as the semantic query by the RAG Resume Search engine.
    """)

st.markdown("""
<div class="header-box">
    <b>Connected to Google Sheets:</b> <code>G:\My Drive\HR automatioin.gsheet</code><br>
    <span style="font-size:0.85rem;color:#64748b;">Changes made here sync directly back to the cloud document for the n8n automation pipeline.</span>
</div>
""", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════
# FETCH CLOUD DATA
# ═══════════════════════════════════════════════════════════════════
try:
    with st.spinner("Fetching live data from Google Sheets..."):
        df = get_all_jds_df()
except Exception as e:
    st.error(f"**Connection Error:**\n\n{e}")
    st.info("Have you placed `service_account.json` in the `resume_search` folder?")
    st.stop()

# Transform the 'Search' column for the UI (T -> True, F -> False)
if not df.empty and "Search" in df.columns:
    df["Search_Bool"] = df["Search"].apply(lambda x: str(x).strip().upper() == "T")
else:
    df["Search_Bool"] = False

# ═══════════════════════════════════════════════════════════════════
# VIEW & EDIT EXISTING JDs
# ═══════════════════════════════════════════════════════════════════
st.subheader("📋 Active Roles")
st.write("Toggle the checkbox to change the Search status in Google Sheets (T/F).")

# We only want them editing the boolean, everything else is display-only here
# to prevent accidental destruction of text.
column_config = {
    "Job ID": st.column_config.TextColumn("ID", disabled=True),
    "Job Title": st.column_config.TextColumn("Title", disabled=True),
    "Department": st.column_config.TextColumn("Department", disabled=True),
    "Job Description": st.column_config.TextColumn("Description", disabled=True),
    "Search": None, # Hide the raw T/F string column
    "Search_Bool": st.column_config.CheckboxColumn("Active Search?", default=False)
}

# The data editor
with st.form("jd_edit_form"):
    edited_df = st.data_editor(
        df,
        column_config=column_config,
        use_container_width=True,
        hide_index=True,
        key="jd_editor"
    )
    
    save_edits = st.form_submit_button("💾 Save Search Toggles to Cloud", type="primary")
    
    if save_edits:
        # Diff the original DF vs edited DF to find specifically what changed
        updates_made = 0
        with st.spinner("Syncing to Google Sheets..."):
            for i, row in edited_df.iterrows():
                original_bool = df.at[i, "Search_Bool"]
                new_bool = row["Search_Bool"]
                
                if original_bool != new_bool:
                    jid = row["Job ID"]
                    new_char = "T" if new_bool else "F"
                    try:
                        update_search_status(jid, new_char)
                        updates_made += 1
                    except Exception as e:
                        st.error(f"Failed to update {jid}: {e}")
        
        if updates_made > 0:
            st.success(f"Successfully synced {updates_made} updates to Google Sheets!")
            st.rerun()
        else:
            st.info("No changes detected.")

st.divider()

# ═══════════════════════════════════════════════════════════════════
# ADD NEW JOB DESCRIPTION
# ═══════════════════════════════════════════════════════════════════
st.subheader("➕ Create New Job Description")

with st.form("new_jd_form"):
    col1, col2 = st.columns([2, 1])
    with col1:
        new_title = st.text_input("Job Title*", placeholder="e.g. Senior Backend Engineer")
    with col2:
        new_dept = st.text_input("Department*", placeholder="e.g. Engineering")
        
    new_desc = st.text_area("Job Description*", height=150, placeholder="Paste the full job description here...")
    
    st.write("**Search Status**")
    new_search_bool = st.toggle("Active Search (Set to 'T' in Sheets)", value=True)
    
    submit_new = st.form_submit_button("🚀 Add to Google Sheets")
    
    if submit_new:
        if not new_title.strip() or not new_dept.strip() or not new_desc.strip():
            st.warning("Please fill out Job Title, Department, and Job Description.")
        else:
            search_str = "T" if new_search_bool else "F"
            with st.spinner("Appending to Google Sheets..."):
                try:
                    added_id = append_new_jd(
                        v_title=new_title.strip(),
                        v_dept=new_dept.strip(),
                        v_desc=new_desc.strip(),
                        v_search=search_str
                    )
                    st.success(f"Successfully created **{added_id}**: {new_title}!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to append to cloud: {e}")
