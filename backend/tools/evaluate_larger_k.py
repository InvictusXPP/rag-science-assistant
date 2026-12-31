"""Evaluate k=10 using the same successful rewritten queries as a prior run."""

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
    parser.add_argument("--resume", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    directory = root / "output/evaluation"
    original = directory / "rewrite_answers_20261230T175326Z.jsonl"
    rows = [json.loads(line) for line in original.read_text(encoding="utf-8").splitlines() if line.strip()]
    meta = next(row for row in rows if row.get("type") == "metadata")
    queries = {row["question_id"]: row["search_query"] for row in rows
               if row.get("type") == "rewrite" and row.get("status") == "ok"}
    raw_questions = (root / "docs/evaluation/questions.json").read_bytes()
    questions = json.loads(raw_questions)["questions"]
    if hashlib.sha256(raw_questions).hexdigest() != meta["question_set_sha256"]:
        raise RuntimeError("Zestaw pytań różni się od poprzedniego pomiaru.")
    if set(queries) != {question["id"] for question in questions}:
        raise RuntimeError("Brakuje zapisanych przeformułowań.")
    os.environ["GEMINI_MODEL"] = meta["requested_model"]

    from fastapi.testclient import TestClient
    from app.main import app, PDF_DIR
    from app.services.vector_store import get_collection

    counts = Counter(item["filename"] for item in get_collection().get(include=["metadatas"])["metadatas"])
    if dict(counts) != meta["indexed_fragments_by_filename"]:
        raise RuntimeError("Liczby fragmentów w indeksie różnią się od poprzedniego pomiaru.")
    for doc in meta["corpus"]:
        path = PDF_DIR / doc["filename"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != doc["sha256"]:
            raise RuntimeError(f"Niezgodny dokument: {doc['filename']}")

    out = args.resume or directory / datetime.now(timezone.utc).strftime("rewrite_k10_%Y%m%dT%H%M%SZ.jsonl")
    saved = set()
    if args.resume:
        existing = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line.strip()]
        old_meta = next(row for row in existing if row.get("type") == "metadata")
        if old_meta["source_run"] != original.name or old_meta["question_set_sha256"] != meta["question_set_sha256"]:
            raise RuntimeError("Nie można wznowić pomiaru o innych parametrach.")
        saved = {row["question_id"] for row in existing if row.get("type") == "answer" and row.get("status") == 200}
    print(f"OUTPUT: {out}", flush=True)
    client = TestClient(app, raise_server_exceptions=False)
    with out.open("a" if args.resume else "x", encoding="utf-8") as output:
        def save(row):
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
            output.flush()

        if not args.resume:
            save({"type": "metadata", "utc_started": datetime.now(timezone.utc).isoformat(),
                  "source_run": original.name, "requested_model": meta["requested_model"],
                  "question_set_sha256": meta["question_set_sha256"], "top_k": 10,
                  "filename_filter": None, "answer_temperature": 0.2,
                  "transport": "FastAPI TestClient (in-process)"})
        stopped = False
        for index, question in enumerate(questions, start=1):
            qid = question["id"]
            if qid in saved:
                continue
            result = None
            for attempt in range(1, 4):
                time.sleep(3)
                start = time.perf_counter()
                response = client.post("/ask", json={"question": question["question"], "top_k": 10,
                    "filename": None, "search_query": queries[qid], "rewrite_query": True})
                seconds = round(time.perf_counter() - start, 3)
                if response.status_code == 200:
                    result = {"type": "answer", "question_id": qid, "k": 10, "status": 200,
                              "attempt": attempt, "seconds": seconds, "data": response.json()}
                    break
                save({"type": "answer_attempt", "question_id": qid, "status": response.status_code,
                      "attempt": attempt, "seconds": seconds})
                print(f"{qid}: HTTP {response.status_code}, próba {attempt}/3", flush=True)
                if attempt < 3:
                    time.sleep(15 * attempt)
            if result is None:
                stopped = True
                print(f"STOP: {qid}; postęp zapisano", flush=True)
                break
            save(result)
            print(f"ANSWER {index}/{len(questions)} {qid} ok", flush=True)
        save({"type": "finished", "utc_finished": datetime.now(timezone.utc).isoformat(), "stopped_after_error": stopped})
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
