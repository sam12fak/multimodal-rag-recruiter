import streamlit as st
import os
from ocr_llm import (
    pdf_to_text_with_ocr,
    generate_report,
    merge_reports,
    save_report_json,
)

all_checklists = [
    {
        "form_name": "HR Purchase Approval",
        "form_requirements": [
            {"field": "employee name", "type": "string", "required": True},
            {"field": "employee id", "type": "string", "required": True},
            {"field": "department", "type": "string", "required": True},
            {"field": "purchase item", "type": "string", "required": True},
            {"field": "item description", "type": "string", "required": False},
            {"field": "purchase amount", "type": "number", "required": True},
            {"field": "vendor name", "type": "string", "required": True},
            {"field": "account number", "type": "string", "required": True},
            {"field": "manager approval", "type": "boolean", "required": True},
            {"field": "justification", "type": "string", "required": True},
            {"field": "budget code", "type": "string", "required": False},
            {"field": "attachment of quotation", "type": "boolean", "required": False}
        ],
        "owner_id": "hr_admin_001"
    },
    {
        "form_name": "Testing Department Approval for Pushing Changes to Product",
        "form_requirements": [
            {"field": "tester name", "type": "string", "required": True},
            {"field": "tester id", "type": "string", "required": True},
            {"field": "product name", "type": "string", "required": True},
            {"field": "change description", "type": "string", "required": True},
            {"field": "test results", "type": "string", "required": True},
            {"field": "risk assessment", "type": "string", "required": True},
            {"field": "approval status", "type": "boolean", "required": True},
            {"field": "date of approval", "type": "string", "required": True},
            {"field": "comments", "type": "string", "required": False}
        ],
        "owner_id": "testing_admin_001"
    },
    {
        "form_name": "Director Approval for Change in Marketing Strategy",
        "form_requirements": [
            {"field": "requestor name", "type": "string", "required": True},
            {"field": "requestor id", "type": "string", "required": True},
            {"field": "current strategy", "type": "string", "required": True},
            {"field": "proposed change", "type": "string", "required": True},
            {"field": "reason for change", "type": "string", "required": True},
            {"field": "expected impact", "type": "string", "required": True},
            {"field": "director approval", "type": "boolean", "required": True},
            {"field": "date of approval", "type": "string", "required": True},
            {"field": "supporting documents", "type": "boolean", "required": False}
        ],
        "owner_id": "director_admin_001"
    },
    {
        "form_name": "Legal Liability Officer Approval for Using New Equipment in Factory",
        "form_requirements": [
            {"field": "equipment name", "type": "string", "required": True},
            {"field": "equipment id", "type": "string", "required": True},
            {"field": "factory location", "type": "string", "required": True},
            {"field": "safety compliance certificate", "type": "boolean", "required": True},
            {"field": "risk assessment report", "type": "string", "required": True},
            {"field": "legal officer approval", "type": "boolean", "required": True},
            {"field": "date of approval", "type": "string", "required": True},
            {"field": "maintenance schedule", "type": "string", "required": False},
            {"field": "insurance documents", "type": "boolean", "required": False}
        ],
        "owner_id": "legal_admin_001"
    }
]

def main():
    st.sidebar.title("Checklist Manager")

    form_names = [form["form_name"] for form in all_checklists]
    selected_form_name = st.sidebar.selectbox("Select Checklist", form_names)

    if 'checklist' not in st.session_state or st.session_state.checklist.get("form_name") != selected_form_name:
        for form in all_checklists:
            if form["form_name"] == selected_form_name:
                st.session_state.checklist = {
                    "form_name": form["form_name"],
                    "form_requirements": form["form_requirements"].copy()
                }
                break

    st.sidebar.subheader("Add New Field")
    new_field = st.sidebar.text_input("Field Name")
    field_type = st.sidebar.selectbox("Field Type", ["string", "number", "boolean"])
    required = st.sidebar.checkbox("Required")

    if st.sidebar.button("Add Field"):
        if new_field:
            new_item = {
                "field": new_field,
                "type": field_type,
                "required": required
            }
            st.session_state.checklist["form_requirements"].append(new_item)
            st.sidebar.success("Field added!")
        else:
            st.sidebar.error("Please enter a field name")

    st.sidebar.subheader("Current Fields")
    fields_to_remove = []

    for i, field in enumerate(st.session_state.checklist["form_requirements"]):
        col1, col2 = st.sidebar.columns([3, 1])
        with col1:
            st.write(f"{field['field']} ({field['type']}, {'Required' if field['required'] else 'Optional'})")
        with col2:
            if st.button("Remove", key=f"remove_{i}"):
                fields_to_remove.append(i)

    for index in sorted(fields_to_remove, reverse=True):
        st.session_state.checklist["form_requirements"].pop(index)

    st.title(f"AutoRejector AI ")

    folder_path = st.text_input("Enter folder path containing PDF files:")

    if st.button("Process PDFs"):
        if not folder_path:
            st.error("Please enter a folder path.")
            return

        if not os.path.exists(folder_path):
            st.error("Folder not found.")
            return

        pdf_files = [f for f in os.listdir(folder_path) if f.lower().endswith(".pdf")]
        if not pdf_files:
            st.error("No PDF files found in the folder.")
            return

        st.write(f"Found {len(pdf_files)} PDF(s): {pdf_files}")

        report = None
        progress_text = st.empty()
        progress_bar = st.progress(0)

        for i, pdf_file in enumerate(pdf_files):
            progress_text.text(f"Processing: {pdf_file} ({i+1} of {len(pdf_files)})")
            pdf_path = os.path.join(folder_path, pdf_file)

            text = pdf_to_text_with_ocr(pdf_path)
            if not text:
                st.warning(f"Skipping empty PDF: {pdf_file}")
                continue

            if report is None:
                report = generate_report(text, st.session_state.checklist)
            else:
                report = merge_reports(report, generate_report(text, st.session_state.checklist))

            progress_bar.progress((i + 1) / len(pdf_files))

        if report:
            output_name = "consolidated_report.json"
            output_path = os.path.join(folder_path, output_name)
            save_report_json(report, output_path)

            st.success("All PDFs processed successfully!")
            st.write(f"Application Complete: {report['application_complete']}")

            if report['missing_required_fields']:
                st.subheader("Email Template")
                email_template = f"""
                Subject: Incomplete {selected_form_name} Form - Missing Required Fields

                Dear Team,

                Thank you for submitting the {selected_form_name} form. However, we noticed that some required fields are missing.

                Please provide the following missing information:
                {chr(10).join('- ' + field for field in report['missing_required_fields'])}

                Once you have gathered this information, please update the form and submit it again.

                Note: All these fields are mandatory for processing your request.

                Best regards,
                {selected_form_name} Team
                """
                st.text_area("Email Template", email_template, height=300)

        else:
            st.warning("No valid PDFs were processed.")

if __name__ == "__main__":
    main()
