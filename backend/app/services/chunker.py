from typing import Any


def validate_chunk_parameters(chunk_size: int, overlap: int) -> None:
    """Reject invalid character-window parameters before processing text."""
    if chunk_size <= 0:
        raise ValueError("chunk_size musi być większe od 0.")
    if overlap < 0:
        raise ValueError("overlap nie może być ujemny.")
    if overlap >= chunk_size:
        raise ValueError("overlap musi być mniejsze niż chunk_size.")


def split_text_into_chunks(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 150,
) -> list[dict[str, Any]]:
    """Split text into overlapping character windows."""
    validate_chunk_parameters(chunk_size, overlap)
    if not text:
        return []

    chunks: list[dict[str, Any]] = []
    start = 0
    step = chunk_size - overlap

    while start < len(text):
        end = min(start + chunk_size, len(text))
        raw_text = text[start:end]
        chunk_text = raw_text.strip()
        if chunk_text:
            chunks.append(
                {
                    "text": chunk_text,
                    "start_char": start + len(raw_text) - len(raw_text.lstrip()),
                    "end_char": end - (len(raw_text) - len(raw_text.rstrip())),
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


def limit_chunks_to_model_tokens(chunks: list[dict[str, Any]], tokenizer: Any, max_tokens: int) -> list[dict[str, Any]]:
    """Split character windows on token boundaries while retaining page offsets."""
    token_budget = max_tokens - tokenizer.num_special_tokens_to_add(pair=False)
    if token_budget < 1:
        raise ValueError("Limit modelu nie pozostawia miejsca na treść fragmentu.")
    bounded = []
    for chunk in chunks:
        text = chunk["text"]
        offsets = tokenizer(text, add_special_tokens=False, truncation=False, return_offsets_mapping=True)["offset_mapping"]
        if not offsets:
            continue
        offset = 0
        while offset < len(offsets):
            next_offset = min(offset + token_budget, len(offsets))
            start = 0 if offset == 0 else offsets[offset][0]
            while True:
                end = len(text) if next_offset == len(offsets) else offsets[next_offset][0]
                raw_segment = text[start:end]
                segment = raw_segment.strip()
                token_count = len(tokenizer(segment, add_special_tokens=True, truncation=False)["input_ids"])
                if token_count <= max_tokens or next_offset == offset + 1:
                    break
                next_offset -= 1
            if token_count > max_tokens:
                raise ValueError("Nie udało się podzielić tekstu w limicie tokenów modelu.")
            offset = next_offset
            if not segment:
                continue
            bounded.append({**chunk, "chunk_id": f"chunk_{len(bounded) + 1}", "text": segment,
                            "start_char": chunk["start_char"] + start + len(raw_segment) - len(raw_segment.lstrip()),
                            "end_char": chunk["start_char"] + end - (len(raw_segment) - len(raw_segment.rstrip()))})
    return bounded
