"""Quick verification tests for resume_search module."""
from resume_search.parser import parse_resume
from resume_search.chunker import chunk_resume

# Test parser
r = parse_resume("resumes/john_doe.txt")
print(f"PARSER: {r['filename']}, {len(r['text'])} chars")
assert r["text"], "Parser returned empty text"
print("  PASS")

# Test chunker
chunks = chunk_resume(r["text"], r["filename"], "John Doe")
print(f"CHUNKER: {len(chunks)} chunks")
for c in chunks:
    print(f"  [{c['metadata']['section_name']}] {len(c['text'])} chars")
assert len(chunks) >= 2, "Expected at least 2 chunks"
print("  PASS")

# Test embeddings import
from resume_search.embeddings import get_collection
col = get_collection()
print(f"CHROMADB: collection '{col.name}' ready, {col.count()} existing docs")
print("  PASS")

print("\n=== ALL TESTS PASSED ===")
