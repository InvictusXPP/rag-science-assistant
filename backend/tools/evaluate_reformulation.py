"""Compare retrieved fragments with query rewriting enabled on the saved test set.

Run from backend: python -m tools.evaluate_reformulation --model MODEL_ID
The full collection is searched; only the query is sent to the model. Results
are written locally without changing PDFs or the vector index.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--interval", type=float, default=3.0)
    args = parser.parse_args()
    os.environ["GEMINI_MODEL"] = args.model

    from fastapi.testclient import TestClient
    from app.main import app, PDF_DIR
    from app.services.vector_store import get_collection

    root = Path(__file__).resolve().parents[2]
    question_bytes = (root / "docs/evaluation/questions.json").read_bytes()
    questions = json.loads(question_bytes)["questions"]
    documents = json.loads((root / "docs/evaluation/corpus.json").read_text(encoding="utf-8"))["documents"]
    counts = Counter(item["filename"] for item in get_collection().get(include=["metadatas"])["metadatas"])
    if set(counts) != {doc["filename"] for doc in documents}:
        raise RuntimeError("Indeks zawiera inny zbiór dokumentów niż zbiór testowy.")
    for doc in documents:
        path = PDF_DIR / doc["filename"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != doc["sha256"]:
            raise RuntimeError(f"Niezgodny dokument: {doc['filename']}")

    output_dir = root / "output/evaluation"
    output_dir.mkdir(parents=True, exist_ok=True)
    name = datetime.now(timezone.utc).strftime("rewrite_%Y%m%dT%H%M%SZ.jsonl")
    output_path = output_dir / name
    print(f"OUTPUT: {output_path}", flush=True)
    client = TestClient(app, raise_server_exceptions=False)
    with output_path.open("x", encoding="utf-8") as output:
        def save(record):
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
            output.flush()

        save({"type": "metadata", "utc_started": datetime.now(timezone.utc).isoformat(),
              "requested_model": args.model, "question_set_sha256": hashlib.sha256(question_bytes).hexdigest(),
              "indexed_fragments_by_filename": dict(counts), "filename_filter": None})
        for index, question in enumerate(questions, start=1):
            started = time.monotonic()
            result = client.post("/ask/prompt", json={"question": question["question"], "top_k": 5,
                                                      "filename": None, "rewrite_query": True})
            if result.status_code != 200:
                save({"type": "error", "question_id": question["id"], "status": result.status_code})
                print(f"ERROR {question['id']} status={result.status_code}; stopping", flush=True)
                break
            data5 = result.json()
            # Reuse the exact rewritten query for k=3 without another model call.
            result3 = client.post("/ask/prompt", json={"question": question["question"], "top_k": 3,
                                                       "filename": None, "rewrite_query": False,
                                                       "search_query": data5["search_query"]})
            if result3.status_code != 200:
                save({"type": "error", "question_id": question["id"], "status": result3.status_code})
                print(f"ERROR {question['id']} k=3 status={result3.status_code}; stopping", flush=True)
                break
            save({"type": "retrieval", "question_id": question["id"],
                  "original_question": question["question"], "search_query": data5["search_query"],
                  "sources_k3": result3.json()["sources"], "sources_k5": data5["sources"]})
            print(f"REWRITE {index}/{len(questions)} {question['id']}", flush=True)
            remaining = args.interval - (time.monotonic() - started)
            if remaining > 0:
                time.sleep(remaining)
        save({"type": "finished", "utc_finished": datetime.now(timezone.utc).isoformat()})


if __name__ == "__main__":
    main()
