from typing import Any


def prepare_sources(search_results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    sources: list[dict[str, Any]] = []

    for index, result in enumerate(search_results, start=1):
        metadata = result["metadata"]
        sources.append(
            {
                "source_number": index,
                "filename": metadata["filename"],
                "page_number": metadata["page_number"],
                "chunk_id": metadata["chunk_id"],
                "distance": result["distance"],
                "text": result["text"],
            }
        )

    return sources
