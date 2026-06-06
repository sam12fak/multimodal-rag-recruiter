import os
import sys
import json
from lg_llm2 import sample_task_list, generate_report, merge_reports, save_report_json, extract_text_from_pdf, remove_think_tags_split
from ocr_llm import pdf_to_text_with_ocr

# --------------------------- Main RAG LLM Script ---------------------------
def process_pdfs(folder_path):
    if not os.path.exists(folder_path):
        print("❌ Folder not found.")
        return None

    pdf_files = [f for f in os.listdir(folder_path) if f.lower().endswith(".pdf")]
    if not pdf_files:
        print("❌ No PDF files found in folder.")
        return None

    print(f"\n🔍 Found {len(pdf_files)} PDF(s): {pdf_files}\n")

    consolidated_report = None

    for pdf_file in pdf_files:
        pdf_path = os.path.join(folder_path, pdf_file)
        print(f"\n📄 Processing: {pdf_file}")

        # Step 1: Extract text (OCR fallback included)
        text = pdf_to_text_with_ocr(pdf_path)
        if not text.strip():
            print("⚠️ Skipping empty PDF.")
            continue

        # Step 2: Generate report using LLM checks
        report = generate_report(text, sample_task_list)

        # Step 3: Merge into consolidated report
        if consolidated_report is None:
            consolidated_report = report
        else:
            consolidated_report = merge_reports(consolidated_report, report)

    return consolidated_report

def save_final_report(report, folder_path):
    output_name = "rag_consolidated_report.json"
    save_report_json(report, os.path.join(folder_path, output_name))

def main():
    if len(sys.argv) != 2:
        print("Usage: python rag_llm.py <pdf_folder_path>")
        sys.exit(1)

    folder_path = sys.argv[1]

    report = process_pdfs(folder_path)
    if report:
        save_final_report(report, folder_path)
        print("\n✅ All PDFs processed and consolidated report saved!")
    else:
        print("❌ No reports generated.")

if __name__ == "__main__":
    main()
