"""Measure PDF chunk lengths using the same tokenizer and splitter as the app.

Run from backend: python -m tools.analyze_chunk_tokens
This reads PDFs without changing the document catalog or the vector index.
"""

import hashlib
import json
from pathlib import Path
from statistics import mean, median

from app.services.chunker import create_chunks_from_pages, limit_chunks_to_model_tokens
from app.services.embeddings import MODEL_NAME, get_embedding_model
from app.services.pdf_extractor import extract_text_from_pdf


def token_length(tokenizer, text):
    return len(tokenizer(text, add_special_tokens=True, truncation=False)["input_ids"])


def describe(lengths):
    if not lengths:
        return {"count": 0}
    return {
        "count": len(lengths),
        "min": min(lengths),
        "max": max(lengths),
        "mean": round(mean(lengths), 2),
        "median": median(lengths),
        "ranges": {
            "1-32": sum(1 <= n <= 32 for n in lengths),
            "33-64": sum(33 <= n <= 64 for n in lengths),
            "65-96": sum(65 <= n <= 96 for n in lengths),
            "97-127": sum(97 <= n <= 127 for n in lengths),
            "128": sum(n == 128 for n in lengths),
            ">128": sum(n > 128 for n in lengths),
        },
    }


def main():
    model = get_embedding_model()
    tokenizer = model.tokenizer
    pdf_dir = Path(__file__).resolve().parents[1] / "app" / "data" / "pdfs"
    documents = []
    for path in sorted(pdf_dir.glob("*.pdf")):
        extracted = extract_text_from_pdf(path)
        documents.append({
            "filename": path.name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "pages": extracted["pages_count"],
            "page_data": extracted["pages"],
        })

    comparisons = []
    for window in (1000, 750, 600, 500):
        before_lengths = []
        after_lengths = []
        per_document = []
        for document in documents:
            windows = create_chunks_from_pages(document["page_data"], chunk_size=window, overlap=150)
            initial = [token_length(tokenizer, chunk["text"]) for chunk in windows]
            chunks = limit_chunks_to_model_tokens(windows, tokenizer, model.max_seq_length)
            final = [token_length(tokenizer, chunk["text"]) for chunk in chunks]
            before_lengths.extend(initial)
            after_lengths.extend(final)
            per_document.append({
                "filename": document["filename"],
                "windows": len(initial),
                "windows_above_limit": sum(n > model.max_seq_length for n in initial),
                "final_chunks": len(final),
                "final_above_limit": sum(n > model.max_seq_length for n in final),
            })
        comparisons.append({
            "window_chars": window,
            "overlap_chars": 150,
            "before": describe(before_lengths),
            "after": describe(after_lengths),
            "per_document": per_document,
        })

    print(json.dumps({
        "model": MODEL_NAME,
        "max_tokens_including_special": model.max_seq_length,
        "special_tokens": tokenizer.num_special_tokens_to_add(pair=False),
        "device": str(model.device),
        "documents": [{key: value for key, value in doc.items() if key != "page_data"} for doc in documents],
        "comparisons": comparisons,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
