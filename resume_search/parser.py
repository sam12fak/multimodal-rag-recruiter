"""Resume document parser — extracts text from PDF, DOCX, and TXT files."""
import os
import hashlib
from PyPDF2 import PdfReader

try:
    from docx import Document as DocxDocument
except ImportError:
    DocxDocument = None


def _file_hash(filepath: str) -> str:
    """Generate SHA-256 hash for deduplication."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_pdf(filepath: str) -> str:
    """Extract text from a PDF file using PyPDF2."""
    try:
        reader = PdfReader(filepath)
        pages = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
        return "\n\n".join(pages)
    except Exception as e:
        print(f"[parser] Error reading PDF {filepath}: {e}")
        return ""


def parse_docx(filepath: str) -> str:
    """Extract text from a DOCX file using python-docx."""
    if DocxDocument is None:
        raise ImportError("python-docx is required for DOCX parsing. Install: pip install python-docx")
    try:
        doc = DocxDocument(filepath)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        return "\n\n".join(paragraphs)
    except Exception as e:
        print(f"[parser] Error reading DOCX {filepath}: {e}")
        return ""


def parse_txt(filepath: str) -> str:
    """Read plain text file."""
    try:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        print(f"[parser] Error reading TXT {filepath}: {e}")
        return ""


def parse_resume(filepath: str) -> dict:
    """
    Auto-detect file format and extract text.
    
    Returns:
        dict with keys: filename, text, file_hash, format
    """
    ext = os.path.splitext(filepath)[1].lower()
    filename = os.path.basename(filepath)

    if ext == ".pdf":
        text = parse_pdf(filepath)
        fmt = "pdf"
    elif ext in (".docx", ".doc"):
        text = parse_docx(filepath)
        fmt = "docx"
    elif ext == ".txt":
        text = parse_txt(filepath)
        fmt = "txt"
    else:
        raise ValueError(f"Unsupported file format: {ext}. Use PDF, DOCX, or TXT.")

    return {
        "filename": filename,
        "text": text.strip(),
        "file_hash": _file_hash(filepath),
        "format": fmt,
    }
