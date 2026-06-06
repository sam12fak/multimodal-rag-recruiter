"""Vector similarity search with result grouping by resume."""
from typing import List, Dict, Optional
from .embeddings import search as faiss_search
from .config import TOP_K


def search(query: str, top_k: int = TOP_K, filters: Optional[dict] = None) -> List[Dict]:
    """
    Search for resume chunks matching a query.
    
    Args:
        query: Natural language search query
        top_k: Number of results to return
        filters: Optional metadata filters (currently basic post-filtering)
    
    Returns:
        List of grouped results by resume: {filename, candidate_name, best_score, chunks}
    """
    # Over-fetch to allow grouping
    raw_results = faiss_search(query, top_k=top_k * 3)

    if not raw_results:
        return []

    # Apply basic metadata filtering (post-retrieval)
    if filters:
        filtered = []
        for hit in raw_results:
            match = True
            for key, value in filters.items():
                meta_val = hit["metadata"].get(key, "")
                if isinstance(value, str) and value.lower() not in str(meta_val).lower():
                    match = False
                    break
            if match:
                filtered.append(hit)
        raw_results = filtered

    # Group by resume file
    grouped = _group_by_resume(raw_results)
    grouped.sort(key=lambda x: x["best_score"], reverse=True)
    return grouped[:top_k]


def _group_by_resume(hits: List[Dict]) -> List[Dict]:
    """Group search hits by resume filename, keeping all relevant chunks."""
    resume_map = {}

    for hit in hits:
        filename = hit["metadata"].get("filename", "unknown")
        if filename not in resume_map:
            resume_map[filename] = {
                "filename": filename,
                "candidate_name": hit["metadata"].get("candidate_name", "Unknown"),
                "best_score": hit["score"],
                "chunks": [],
            }
        else:
            if hit["score"] > resume_map[filename]["best_score"]:
                resume_map[filename]["best_score"] = hit["score"]

        resume_map[filename]["chunks"].append({
            "text": hit["chunk_text"],
            "section": hit["metadata"].get("section_name", ""),
            "score": hit["score"],
        })

    return list(resume_map.values())
