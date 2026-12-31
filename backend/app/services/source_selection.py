"""Select diverse retrieved fragments while preserving similarity order."""

from typing import Any


def select_sources(results: list[dict[str, Any]], top_k: int, overlap_limit: float = 0.8) -> list[dict[str, Any]]:
    """Skip same-page fragments whose character ranges substantially overlap.

    Offsets are page-relative. Missing or invalid offsets are never treated as
    evidence of duplication. The limit concerns character overlap, not semantic
    relevance, and must not be interpreted as a confidence score.
    """
    selected: list[dict[str, Any]] = []
    for candidate in results:
        metadata = candidate.get("metadata") or {}
        start, end = metadata.get("start_char"), metadata.get("end_char")
        duplicate = False
        if type(start) is int and type(end) is int and end > start and metadata.get("filename") and metadata.get("page_number") is not None:
            for existing in selected:
                other = existing.get("metadata") or {}
                other_start, other_end = other.get("start_char"), other.get("end_char")
                if (metadata.get("filename"), metadata.get("page_number")) != (other.get("filename"), other.get("page_number")):
                    continue
                if type(other_start) is not int or type(other_end) is not int or other_end <= other_start:
                    continue
                intersection = max(0, min(end, other_end) - max(start, other_start))
                if intersection / min(end - start, other_end - other_start) >= overlap_limit:
                    duplicate = True
                    break
        if not duplicate:
            selected.append(candidate)
            if len(selected) >= top_k:
                break
    return selected
