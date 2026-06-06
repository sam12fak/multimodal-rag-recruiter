import os
import sys
import fitz  # PyMuPDF
from paddleocr import PaddleOCR

def pdf_to_text_with_fitz(pdf_path, output_txt_path, ocr):
    doc = fitz.open(pdf_path)
    all_text = []

    for page_num in range(len(doc)):
        page = doc.load_page(page_num)

        # Render page to image (pixmap)
        pix = page.get_pixmap(dpi=200)  # Increase dpi if needed
        img_path = f"temp_page_{page_num}.png"
        pix.save(img_path)

        # OCR on the image
        result = ocr.predict(img_path)
        print(result)

        page_text = "\n".join(result[0]['rec_texts'])

        all_text.append(page_text)

        # Remove temporary image
        os.remove(img_path)

    with open(output_txt_path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(all_text))

def main(pdf_folder):
    ocr = PaddleOCR(use_doc_orientation_classify=False,
                    use_doc_unwarping=False,
                    use_textline_orientation=False)

    for filename in os.listdir(pdf_folder):
        if filename.lower().endswith(".pdf"):
            pdf_path = os.path.join(pdf_folder, filename)
            txt_filename = os.path.splitext(filename)[0] + ".txt"
            txt_path = os.path.join(pdf_folder, txt_filename)
            print(f"Processing: {pdf_path}")
            pdf_to_text_with_fitz(pdf_path, txt_path, ocr)
            print(f"Saved OCR text to: {txt_path}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python ocr.py <pdf_folder_path>")
        sys.exit(1)
    pdf_folder_path = sys.argv[1]
    main(pdf_folder_path)
