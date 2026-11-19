from typing import Any


def split_text_into_chunks(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[dict[str, Any]]:
    """Split text into overlapping character windows."""
    if chunk_size <= 0:
        raise ValueError("chunk_size musi być większe od 0.")
    if overlap < 0:
        raise ValueError("overlap nie może być ujemny.")
    if overlap >= chunk_size:
        raise ValueError("overlap musi być mniejsze niż chunk_size.")
    if not text:
        return []

    chunks: list[dict[str, Any]] = []
    start = 0
    step = chunk_size - overlap

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append(
                {
                    "text": chunk_text,
                    "start_char": start,
                    "end_char": end,
                }
            )
        if end >= len(text):
            break
        start += step

    return chunks


def create_chunks_from_pages(
    pages: list[dict[str, Any]],
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[dict[str, Any]]:
    """Create chunks page-by-page, keeping page number metadata."""
    all_chunks: list[dict[str, Any]] = []
    counter = 1

    for page in pages:
        for chunk in split_text_into_chunks(
            page.get("text", ""),
            chunk_size=chunk_size,
            overlap=overlap,
        ):
            all_chunks.append(
                {
                    "chunk_id": f"chunk_{counter}",
                    "page_number": page["page_number"],
                    "text": chunk["text"],
                    "start_char": chunk["start_char"],
                    "end_char": chunk["end_char"],
                }
            )
            counter += 1

    return all_chunks
