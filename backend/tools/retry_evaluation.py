"""Retry failed generation requests from an evaluation without changing its settings."""

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    results = args.results.resolve()
    records = [json.loads(line) for line in results.read_text(encoding="utf-8").splitlines() if line.strip()]
    metadata = next(row for row in records if row["type"] == "metadata")
    os.environ["GEMINI_MODEL"] = metadata["requested_model"]
    from fastapi.testclient import TestClient
    from app.main import app, PDF_DIR
    from app.services.vector_store import get_collection
    root = Path(__file__).resolve().parents[2]
    question_bytes = (root / "docs/evaluation/questions.json").read_bytes()
    if hashlib.sha256(question_bytes).hexdigest() != metadata["question_set_sha256"]:
        raise RuntimeError("Zestaw pytań zmienił się od rozpoczęcia pomiaru.")
    for doc in metadata["corpus"]:
        path = PDF_DIR / doc["filename"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != doc["sha256"]:
            raise RuntimeError(f"Niezgodny dokument: {doc['filename']}")
    counts = Counter(item["filename"] for item in get_collection().get(include=["metadatas"])["metadatas"])
    if dict(counts) != metadata["indexed_fragments_by_filename"]:
        raise RuntimeError("Liczba fragmentów w indeksie zmieniła się od rozpoczęcia pomiaru.")
    questions = json.loads(question_bytes)["questions"]
    known = {(r["question_id"], r["k"]): r for r in records if r["type"] in {"generation", "generation_retry"}}
    client = TestClient(app, raise_server_exceptions=False)
    with results.open("a", encoding="utf-8") as output:
        for question in questions:
            for k in (3, 5):
                previous = known.get((question["id"], k))
                if previous is not None and previous["status"] == 200:
                    continue
                started = time.perf_counter()
                response = client.post("/ask", json={"question": question["question"], "top_k": k,
                                                     "filename": None, "rewrite_query": False})
                record = {"type": "generation_retry", "question_id": question["id"], "k": k,
                          "status": response.status_code, "seconds": round(time.perf_counter() - started, 3)}
                if response.status_code == 200:
                    record["data"] = response.json()
                else:
                    detail = response.text.lower()
                    record["error"] = "quota_or_rate_limit" if "429" in detail or "resource_exhausted" in detail else "request_failed"
                output.write(json.dumps(record, ensure_ascii=False) + "\n")
                output.flush()
                print(f"{question['id']} k={k} status={response.status_code} {record.get('error', '')}", flush=True)
                if response.status_code != 200:
                    print("Przerwano ponawianie po błędzie; dotychczasowe dane zachowano.", flush=True)
                    return
                time.sleep(3)


if __name__ == "__main__":
    main()
