"""Evaluate one shared rewritten query per question for k=3 and k=5.

Run from backend: python -m tools.evaluate_rewritten_answers --model MODEL_ID
Use --resume PATH to retry missing or failed entries without discarding results.
Only public test questions and selected document fragments are sent to Gemini.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True)
    parser.add_argument("--resume", type=Path)
    parser.add_argument("--interval", type=float, default=3.0)
    args = parser.parse_args()
    os.environ["GEMINI_MODEL"] = args.model

    from fastapi.testclient import TestClient
    from app.main import app, PDF_DIR
    from app.services.llm_client import generate_search_query
    from app.services.vector_store import get_collection

    root = Path(__file__).resolve().parents[2]
    question_bytes = (root / "docs/evaluation/questions.json").read_bytes()
    questions = json.loads(question_bytes)["questions"]
    corpus = json.loads((root / "docs/evaluation/corpus.json").read_text(encoding="utf-8"))["documents"]
    baseline_path = root / "output/evaluation/run_20261230T165142Z.jsonl"
    baseline = [json.loads(line) for line in baseline_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    baseline_meta = next(row for row in baseline if row["type"] == "metadata")
    if hashlib.sha256(question_bytes).hexdigest() != baseline_meta["question_set_sha256"]:
        raise RuntimeError("Zestaw pytań różni się od poprzedniego pomiaru.")
    if args.model != baseline_meta["requested_model"]:
        raise RuntimeError("Identyfikator modelu różni się od poprzedniego pomiaru.")
    counts = Counter(item["filename"] for item in get_collection().get(include=["metadatas"])["metadatas"])
    if dict(counts) != baseline_meta["indexed_fragments_by_filename"]:
        raise RuntimeError("Liczby fragmentów w indeksie różnią się od poprzedniego pomiaru.")
    for doc in corpus:
        path = PDF_DIR / doc["filename"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != doc["sha256"]:
            raise RuntimeError(f"Niezgodny dokument: {doc['filename']}")

    output_dir = root / "output/evaluation"
    output_dir.mkdir(parents=True, exist_ok=True)
    out = args.resume or output_dir / datetime.now(timezone.utc).strftime("rewrite_answers_%Y%m%dT%H%M%SZ.jsonl")
    stored_queries, stored_answers = {}, {}
    if args.resume:
        rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line.strip()]
        old = next(row for row in rows if row["type"] == "metadata")
        if old["question_set_sha256"] != hashlib.sha256(question_bytes).hexdigest() or old["requested_model"] != args.model:
            raise RuntimeError("Parametry wznowienia różnią się od poprzedniego pomiaru.")
        stored_queries = {row["question_id"]: row for row in rows if row.get("type") == "rewrite" and row.get("status") == "ok"}
        stored_answers = {(row["question_id"], row["k"]): row for row in rows if row.get("type") == "answer" and row.get("status") == 200}
    print(f"OUTPUT: {out}", flush=True)

    class CaptureWarnings(logging.Handler):
        def __init__(self):
            super().__init__(level=logging.WARNING)
            self.messages = []
        def emit(self, record):
            self.messages.append(record.getMessage())

    capture = CaptureWarnings()
    logger = logging.getLogger("app.services.llm_client")
    logger.addHandler(capture)
    client = TestClient(app, raise_server_exceptions=False)
    last_start = 0.0
    with out.open("a" if args.resume else "x", encoding="utf-8") as output:
        def save(row):
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
            output.flush()

        def throttle():
            nonlocal last_start
            remaining = args.interval - (time.monotonic() - last_start)
            if remaining > 0:
                time.sleep(remaining)
            last_start = time.monotonic()

        if not args.resume:
            save({"type":"metadata", "utc_started":datetime.now(timezone.utc).isoformat(),
                  "requested_model":args.model, "rewrite_query":True,
                  "shared_rewrite_for_both_k":True, "filename_filter":None,
                  "question_set_sha256":hashlib.sha256(question_bytes).hexdigest(),
                  "indexed_fragments_by_filename":dict(counts), "corpus":corpus,
                  "transport":"FastAPI TestClient (in-process)", "answer_temperature":0.2,
                  "rewrite_temperature":0.0, "baseline":baseline_path.name})

        stop = False
        for index, question in enumerate(questions, start=1):
            qid = question["id"]
            if (qid, 3) in stored_answers and (qid, 5) in stored_answers:
                continue
            if qid in stored_queries:
                query = stored_queries[qid]["search_query"]
            else:
                query = None
                for attempt in range(1, 4):
                    throttle()
                    capture.messages.clear()
                    start = time.perf_counter()
                    candidate = generate_search_query(question["question"])
                    elapsed = round(time.perf_counter() - start, 3)
                    if not capture.messages and candidate.strip():
                        query = candidate.strip()
                        save({"type":"rewrite", "question_id":qid, "status":"ok", "search_query":query,
                              "same_as_original":query == question["question"].strip(), "seconds":elapsed, "attempt":attempt})
                        break
                    save({"type":"rewrite_attempt", "question_id":qid, "status":"fallback", "attempt":attempt, "seconds":elapsed})
                    print(f"REWRITE {qid}: fallback, retry {attempt}/3", flush=True)
                    if attempt < 3:
                        time.sleep(15 * attempt)
                if query is None:
                    save({"type":"rewrite", "question_id":qid, "status":"failed"})
                    print(f"STOP: unable to rewrite {qid}; saved progress", flush=True)
                    stop = True
                    break
            for k in (3, 5):
                if (qid, k) in stored_answers:
                    continue
                result = None
                for attempt in range(1, 4):
                    throttle()
                    start = time.perf_counter()
                    response = client.post("/ask", json={"question":question["question"], "top_k":k,
                        "filename":None, "search_query":query, "rewrite_query":True})
                    elapsed = round(time.perf_counter() - start, 3)
                    if response.status_code == 200:
                        result = {"type":"answer", "question_id":qid, "k":k, "status":200,
                                  "attempt":attempt, "seconds":elapsed, "data":response.json()}
                        break
                    save({"type":"answer_attempt", "question_id":qid, "k":k, "status":response.status_code,
                          "attempt":attempt, "seconds":elapsed})
                    print(f"ANSWER {qid} k={k}: HTTP {response.status_code}, retry {attempt}/3", flush=True)
                    if attempt < 3:
                        time.sleep(15 * attempt)
                if result is None:
                    save({"type":"answer", "question_id":qid, "k":k, "status":"failed"})
                    print(f"STOP: unable to answer {qid} k={k}; saved progress", flush=True)
                    stop = True
                    break
                save(result)
                print(f"ANSWER {index}/{len(questions)} {qid} k={k} ok", flush=True)
            if stop:
                break
        save({"type":"finished", "utc_finished":datetime.now(timezone.utc).isoformat(), "stopped_after_error":stop})
    logger.removeHandler(capture)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
