"""Compare a separate 500-character index with the saved 1000-character run.

Run once with --prepare-only, then with --run-dir PATH. The application index
is read only; the new ChromaDB index and measurements live under output.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--run-dir", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    previous_path = root / "output/evaluation/rewrite_answers_20261230T175326Z.jsonl"
    prior = rows(previous_path)
    old_meta = next(row for row in prior if row.get("type") == "metadata")
    queries = {row["question_id"]: row["search_query"] for row in prior
               if row.get("type") == "rewrite" and row.get("status") == "ok"}
    question_bytes = (root / "docs/evaluation/questions.json").read_bytes()
    questions = json.loads(question_bytes)["questions"]
    if hashlib.sha256(question_bytes).hexdigest() != old_meta["question_set_sha256"]:
        raise RuntimeError("Zestaw pytań różni się od poprzedniego pomiaru.")
    if set(queries) != {question["id"] for question in questions}:
        raise RuntimeError("Brakuje zapisanych przeformułowań.")
    os.environ["GEMINI_MODEL"] = old_meta["requested_model"]

    from fastapi.testclient import TestClient
    from app.main import app, PDF_DIR, read_and_chunk
    from app.services import vector_store
    from app.services.embeddings import generate_embeddings_for_chunks, get_embedding_model, MODEL_NAME

    model = get_embedding_model()
    if model.max_seq_length != 128:
        raise RuntimeError("Niezgodny limit modelu embeddingów.")
    production_dir = vector_store.CHROMA_DIR.resolve()
    original = vector_store.get_collection()
    counts = Counter(item["filename"] for item in original.get(include=["metadatas"])["metadatas"])
    if dict(counts) != old_meta["indexed_fragments_by_filename"]:
        raise RuntimeError("Liczby fragmentów w istniejącym indeksie różnią się od poprzedniego pomiaru.")
    for doc in old_meta["corpus"]:
        path = PDF_DIR / doc["filename"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != doc["sha256"]:
            raise RuntimeError(f"Niezgodny dokument: {doc['filename']}")

    run_dir = args.run_dir or root / "output/evaluation" / datetime.now(timezone.utc).strftime("chunk_comparison_%Y%m%dT%H%M%SZ")
    index_dir = (run_dir / "chroma_500").resolve()
    if index_dir == production_dir or production_dir in index_dir.parents:
        raise RuntimeError("Indeks porównawczy musi znajdować się poza indeksem aplikacji.")
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = run_dir / "manifest.json"
    results_path = run_dir / "results_500.jsonl"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest["source_run"] != previous_path.name or manifest["question_set_sha256"] != old_meta["question_set_sha256"]:
            raise RuntimeError("Nie można wznowić pomiaru o innych parametrach.")
    else:
        manifest = {"source_run": previous_path.name, "created_utc": datetime.now(timezone.utc).isoformat(),
                    "requested_model": old_meta["requested_model"], "question_set_sha256": old_meta["question_set_sha256"],
                    "embedding_model": MODEL_NAME, "max_tokens": model.max_seq_length, "overlap_chars": 150,
                    "window_chars": 500, "baseline_window_chars": 1000, "top_k": 5,
                    "documents": old_meta["corpus"], "documents_indexed": {}}
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"RUN_DIR: {run_dir}", flush=True)

    # Validate that the source index really contains the 1000-character
    # splitting being used as baseline, not just the same number of records.
    for doc in old_meta["corpus"]:
        name = doc["filename"]
        _, chunks = read_and_chunk(name, 1000, 150)
        data = original.get(where={"filename": name}, include=["documents", "metadatas"])
        actual = {item_id: (text, meta) for item_id, text, meta in zip(data["ids"], data["documents"], data["metadatas"])}
        if len(chunks) != len(actual):
            raise RuntimeError(f"Inna liczba fragmentów 1000 znaków: {name}")
        for chunk in chunks:
            item = actual.get(f"{name}_{chunk['chunk_id']}")
            if not item or item[0] != chunk["text"] or any(item[1].get(key) != chunk[key]
                    for key in ("page_number", "start_char", "end_char")):
                raise RuntimeError(f"Indeks bazowy nie odpowiada podziałowi 1000/150: {name}")
        print(f"BASELINE VERIFIED: {name} ({len(chunks)})", flush=True)

    vector_store.CHROMA_DIR = index_dir
    for doc in old_meta["corpus"]:
        name = doc["filename"]
        expected = manifest["documents_indexed"].get(name)
        actual_count = len(vector_store.get_collection().get(where={"filename": name}, include=[])["ids"])
        if expected is not None and actual_count == expected:
            print(f"INDEX EXISTS: {name} ({actual_count})", flush=True)
            continue
        _, chunks = read_and_chunk(name, 500, 150)
        vectors = generate_embeddings_for_chunks(chunks)
        vector_store.index_chunks(name, vectors)
        manifest["documents_indexed"][name] = len(chunks)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"INDEXED: {name} ({len(chunks)})", flush=True)
    if args.prepare_only:
        print("PREPARED", flush=True)
        return

    saved = set()
    if results_path.exists():
        saved = {row["question_id"] for row in rows(results_path) if row.get("type") == "answer" and row.get("status") == 200}
    client = TestClient(app, raise_server_exceptions=False)
    with results_path.open("a", encoding="utf-8") as output:
        def save(row):
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
            output.flush()

        for index, question in enumerate(questions, start=1):
            qid = question["id"]
            if qid in saved:
                continue
            result = None
            for attempt in range(1, 4):
                time.sleep(3)
                start = time.perf_counter()
                response = client.post("/ask", json={"question": question["question"], "top_k": 5,
                    "filename": None, "search_query": queries[qid], "rewrite_query": True})
                seconds = round(time.perf_counter() - start, 3)
                if response.status_code == 200:
                    result = {"type": "answer", "question_id": qid, "k": 5, "status": 200,
                              "attempt": attempt, "seconds": seconds, "data": response.json()}
                    break
                save({"type": "answer_attempt", "question_id": qid, "status": response.status_code,
                      "attempt": attempt, "seconds": seconds})
                print(f"{qid}: HTTP {response.status_code}, próba {attempt}/3", flush=True)
                if attempt < 3:
                    time.sleep(15 * attempt)
            if result is None:
                print(f"STOP: {qid}; postęp zapisano", flush=True)
                return
            save(result)
            print(f"ANSWER {index}/{len(questions)} {qid} ok", flush=True)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
