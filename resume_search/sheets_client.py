import os
import json
import gspread
import pandas as pd
from oauth2client.service_account import ServiceAccountCredentials

# Define the scope for Google Sheets and Drive
SCOPES = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive.file",
    "https://www.googleapis.com/auth/drive"
]

CREDENTIALS_FILE = os.path.join(os.path.dirname(__file__), "service_account.json")
SHEET_NAME = "HR automatioin"

def get_client():
    """Authenticate and return the gspread client."""
    if not os.path.exists(CREDENTIALS_FILE):
        raise FileNotFoundError(
            f"Service account file not found: {CREDENTIALS_FILE}\n"
            "Please download your JSON key from Google Cloud Console and place it here."
        )
    creds = ServiceAccountCredentials.from_json_keyfile_name(CREDENTIALS_FILE, SCOPES)
    return gspread.authorize(creds)

def get_jd_sheet():
    """Get the specific worksheet for Job Descriptions."""
    client = get_client()
    try:
        # Open by title. Note: exact name matching required.
        spreadsheet = client.open(SHEET_NAME)
        # Assuming the first sheet/tab holds the JDs
        return spreadsheet.sheet1
    except gspread.exceptions.SpreadsheetNotFound:
        raise Exception(f"Spreadsheet '{SHEET_NAME}' not found. Did you share it with the service account email?")

def get_all_jds_df() -> pd.DataFrame:
    """Fetch all rows and return as a Pandas DataFrame."""
    sheet = get_jd_sheet()
    records = sheet.get_all_records()
    if not records:
        # Return empty DF with expected columns
        return pd.DataFrame(columns=["Job ID", "Job Title", "Department", "Job Description", "Search"])
    return pd.DataFrame(records)

def update_search_status(job_id: str, new_status: str):
    """
    Update the 'Search' column for a specific Job ID.
    new_status should be 'T' or 'F'
    """
    sheet = get_jd_sheet()
    
    # get_all_records returns dictionaries using row 1 as keys
    # row numbers in gspread are 1-indexed (row 1 is header, row 2 is first data row)
    all_values = sheet.get_all_values()
    headers = all_values[0]
    
    try:
        job_id_col = headers.index("Job ID") + 1
        search_col = headers.index("Search") + 1
    except ValueError as e:
        raise ValueError("Could not find 'Job ID' or 'Search' column in the sheet headers.")

    # Find the row containing this Job ID
    found_row = -1
    for i, row in enumerate(all_values):
        # i is 0-indexed, but row 1 in sheet is index 0 here.
        if i == 0: continue # skip header
        if len(row) >= job_id_col and row[job_id_col - 1] == job_id:
            found_row = i + 1 # +1 because sheet rows are 1-indexed
            break
            
    if found_row == -1:
        raise ValueError(f"Job ID '{job_id}' not found in sheet.")
        
    # Update just that specific cell
    sheet.update_cell(found_row, search_col, new_status)

def append_new_jd(v_title: str, v_dept: str, v_desc: str, v_search: str):
    """
    Generate a new Job ID and append the row to the bottom of the sheet.
    """
    sheet = get_jd_sheet()
    all_records = sheet.get_all_records()
    
    # Auto-generate next Job ID
    if not all_records:
        next_id = "JD-001"
    else:
        # Find the max ID number currently in use
        highest_num = 0
        for r in all_records:
            jid = str(r.get("Job ID", ""))
            if jid.startswith("JD-"):
                try:
                    num = int(jid.split("-")[1])
                    if num > highest_num:
                        highest_num = num
                except ValueError:
                    pass
        next_id = f"JD-{highest_num + 1:03d}"
        
    # Append the row
    # Order must match the headers: Job ID, Job Title, Department, Job Description, Search
    row_to_insert = [next_id, v_title, v_dept, v_desc, v_search]
    sheet.append_row(row_to_insert)
    
    return next_id
