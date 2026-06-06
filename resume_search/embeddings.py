"""Embedding generation and FAISS vector storage for resume chunks."""
import os
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from .config import CHROMA_PERSIST_DIR, EMBEDDING_MODEL

# ── Persistence paths ────────────────────────────────────────────────
INDEX_DIR = CHROMA_PERSIST_DIR  # reuse same dir name
INDEX_PATH = os.path.join(INDEX_DIR, "faiss_index.bin")
META_PATH = os.path.join(INDEX_DIR, "metadata.json")

# ── Singleton model & index ──────────────────────────────────────────
_model = None
_index = None
_metadata = None  # list of dicts parallel to FAISS index vectors


def _get_model():
    """Get or load the SentenceTransformer model."""
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


def _load_index():
    """Load FAISS index and metadata from disk."""
    global _index, _metadata
    model = _get_model()
    dim = model.get_sentence_embedding_dimension()

    if os.path.exists(INDEX_PATH) and os.path.exists(META_PATH):
        _index = faiss.read_index(INDEX_PATH)
        with open(META_PATH, "r", encoding="utf-8") as f:
            _metadata = json.load(f)
    else:
        _index = faiss.IndexFlatIP(dim)  # Inner product (cosine after normalization)
        _metadata = []


def _save_index():
    """Persist FAISS index and metadata to disk."""
    os.makedirs(INDEX_DIR, exist_ok=True)
    faiss.write_index(_index, INDEX_PATH)
    with open(META_PATH, "w", encoding="utf-8") as f:
        json.dump(_metadata, f, indent=2)


def _ensure_loaded():
    """Ensure index is loaded."""
    if _index is None:
        _load_index()


def get_collection():
    """Compatibility wrapper — returns a simple object with .count()."""
    _ensure_loaded()

    class _FaissCollection:
        @property
        def name(self):
            return "resume_chunks_faiss"
        def count(self):
            return _index.ntotal

    return _FaissCollection()


def index_resume(chunks: list, file_hash: str) -> int:
    """
    Index resume chunks into FAISS.
    
    Args:
        chunks: list of {text, metadata} dicts from chunker
        file_hash: SHA-256 hash for dedup
    
    Returns:
        Number of chunks indexed
    """
    _ensure_loaded()
    model = _get_model()

    # Check for duplicate
    for m in _metadata:
        if m.get("file_hash") == file_hash:
            print(f"[embeddings] Resume already indexed (hash={file_hash[:12]}...). Skipping.")
            return 0

    texts = [c["text"] for c in chunks]
    embeddings = model.encode(texts, normalize_embeddings=True)
    embeddings = np.array(embeddings, dtype=np.float32)

    _index.add(embeddings)

    for i, chunk in enumerate(chunks):
        meta = {**chunk["metadata"], "file_hash": file_hash}
        # Ensure all values are JSON-serializable
        for k, v in meta.items():
            if isinstance(v, list):
                meta[k] = ", ".join(str(x) for x in v)
            elif v is None:
                meta[k] = ""
        meta["text"] = chunk["text"]
        _metadata.append(meta)

    _save_index()
    print(f"[embeddings] Indexed {len(chunks)} chunks for {chunks[0]['metadata'].get('filename', 'unknown')}")
    return len(chunks)


def delete_resume(filename: str) -> int:
    """
    Remove all chunks for a specific resume file.
    Rebuilds the FAISS index without those chunks.
    
    Returns:
        Number of chunks deleted
    """
    global _index, _metadata
    _ensure_loaded()
    model = _get_model()

    # Find indices to keep
    keep_indices = []
    deleted = 0
    for i, m in enumerate(_metadata):
        if m.get("filename") == filename:
            deleted += 1
        else:
            keep_indices.append(i)

    if deleted == 0:
        return 0

    # Rebuild index
    new_metadata = [_metadata[i] for i in keep_indices]
    dim = model.get_sentence_embedding_dimension()

    if keep_indices:
        # Re-encode kept texts
        texts = [new_metadata[i]["text"] for i in range(len(new_metadata))]
        embeddings = model.encode(texts, normalize_embeddings=True)
        embeddings = np.array(embeddings, dtype=np.float32)
        _index = faiss.IndexFlatIP(dim)
        _index.add(embeddings)
    else:
        _index = faiss.IndexFlatIP(dim)

    _metadata = new_metadata
    _save_index()
    print(f"[embeddings] Deleted {deleted} chunks for {filename}")
    return deleted


def search(query: str, top_k: int = 5) -> list:
    """
    Search FAISS index for similar chunks.
    
    Returns:
        List of {chunk_text, metadata, score} dicts
    """
    _ensure_loaded()
    if _index.ntotal == 0:
        return []

    model = _get_model()
    query_vec = model.encode([query], normalize_embeddings=True)
    query_vec = np.array(query_vec, dtype=np.float32)

    k = min(top_k, _index.ntotal)
    scores, indices = _index.search(query_vec, k)

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or idx >= len(_metadata):
            continue
        meta = _metadata[idx].copy()
        text = meta.pop("text", "")
        results.append({
            "chunk_text": text,
            "metadata": meta,
            "score": float(score),
        })

    return results


def get_all_indexed_resumes() -> list:
    """Get a summary of all indexed resumes."""
    _ensure_loaded()
    resumes = {}
    for m in _metadata:
        filename = m.get("filename", "unknown")
        if filename not in resumes:
            resumes[filename] = {
                "filename": filename,
                "candidate_name": m.get("candidate_name", "Unknown"),
                "chunk_count": 0,
                "file_hash": m.get("file_hash", ""),
            }
        resumes[filename]["chunk_count"] += 1
    return list(resumes.values())


def get_stats() -> dict:
    """Get database statistics."""
    _ensure_loaded()
    resumes = get_all_indexed_resumes()
    return {
        "total_resumes": len(resumes),
        "total_chunks": _index.ntotal,
        "collection_name": "faiss_resume_index",
    }


def clear_database():
    """Delete all data."""
    global _index, _metadata
    model = _get_model()
    dim = model.get_sentence_embedding_dimension()
    _index = faiss.IndexFlatIP(dim)
    _metadata = []
    _save_index()
    print("[embeddings] Database cleared.")
