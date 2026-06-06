"""Section-based resume chunker with fallback to fixed-size splitting."""
import re
from typing import List, Dict

# Common resume section headers (case-insensitive patterns)
SECTION_PATTERNS = [
    r"(?i)^#{0,3}\s*(summary|objective|profile|about\s*me)",
    r"(?i)^#{0,3}\s*(skills|technical\s*skills|core\s*competencies|technologies)",
    r"(?i)^#{0,3}\s*(experience|work\s*experience|employment|professional\s*experience|work\s*history)",
    r"(?i)^#{0,3}\s*(education|academic|qualifications|degrees)",
    r"(?i)^#{0,3}\s*(projects|personal\s*projects|key\s*projects)",
    r"(?i)^#{0,3}\s*(certifications?|licenses?|credentials)",
    r"(?i)^#{0,3}\s*(awards?|honors?|achievements?)",
    r"(?i)^#{0,3}\s*(publications?|papers?|research)",
    r"(?i)^#{0,3}\s*(languages?|spoken\s*languages?)",
    r"(?i)^#{0,3}\s*(references?|referees?)",
    r"(?i)^#{0,3}\s*(contact|contact\s*info|contact\s*information)",
    r"(?i)^#{0,3}\s*(interests?|hobbies?|extracurricular)",
]


def _detect_sections(text: str) -> List[Dict[str, str]]:
    """
    Detect section boundaries in resume text using header patterns.
    Returns list of {section_name, content} dicts.
    """
    lines = text.split("\n")
    sections = []
    current_section = "Header"
    current_lines = []

    for line in lines:
        matched = False
        for pattern in SECTION_PATTERNS:
            if re.match(pattern, line.strip()):
                # Save previous section
                if current_lines:
                    content = "\n".join(current_lines).strip()
                    if content:
                        sections.append({
                            "section_name": current_section,
                            "content": content
                        })
                # Start new section
                current_section = line.strip().rstrip(":").strip("#").strip()
                current_lines = []
                matched = True
                break
        if not matched:
            current_lines.append(line)

    # Don't forget the last section
    if current_lines:
        content = "\n".join(current_lines).strip()
        if content:
            sections.append({
                "section_name": current_section,
                "content": content
            })

    return sections


def _fixed_size_chunks(text: str, chunk_size: int = 300, overlap: int = 50) -> List[str]:
    """Fallback: split text into fixed-size word chunks with overlap."""
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        if chunk.strip():
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


def chunk_resume(text: str, filename: str, candidate_name: str = "Unknown") -> List[Dict]:
    """
    Split resume text into semantic chunks.
    
    Strategy:
    1. Try section-based splitting first
    2. If sections detected, split large sections further
    3. Fallback to fixed-size chunking if no sections found
    
    Returns:
        List of dicts: {text, metadata: {filename, section_name, candidate_name, chunk_index}}
    """
    sections = _detect_sections(text)

    chunks = []

    if len(sections) >= 2:
        # Section-based chunking (primary strategy)
        for section in sections:
            section_text = section["content"]
            section_name = section["section_name"]

            # If a section is very long (>500 words), sub-chunk it
            words = section_text.split()
            if len(words) > 500:
                sub_chunks = _fixed_size_chunks(section_text, chunk_size=300, overlap=50)
                for i, sc in enumerate(sub_chunks):
                    chunks.append({
                        "text": sc,
                        "metadata": {
                            "filename": filename,
                            "section_name": f"{section_name} (part {i+1})",
                            "candidate_name": candidate_name,
                        }
                    })
            else:
                chunks.append({
                    "text": section_text,
                    "metadata": {
                        "filename": filename,
                        "section_name": section_name,
                        "candidate_name": candidate_name,
                    }
                })
    else:
        # Fallback: fixed-size chunking
        raw_chunks = _fixed_size_chunks(text)
        for i, chunk_text in enumerate(raw_chunks):
            chunks.append({
                "text": chunk_text,
                "metadata": {
                    "filename": filename,
                    "section_name": f"Chunk {i+1}",
                    "candidate_name": candidate_name,
                }
            })

    # Add chunk_index to all
    for i, chunk in enumerate(chunks):
        chunk["metadata"]["chunk_index"] = i

    return chunks
