"""Run the recorded question set against the application and save each result.

Run from backend: python -m tools.evaluate_questions --model MODEL_ID
Uses the full current collection and disables query rewriting for both k values.
No files, catalog entries or indexed fragments are intentionally modified.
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
    parser.add_argument("--model", required=True, help="Gemini identifier for this run")
    parser.add_argument("--interval", type=float, default=3.0, help="Minimum seconds between generation requests")
    args = parser.parse_args()
    os.environ["GEMINI_MODEL"] = args.model

    from fastapi.testclient import TestClient
    from app.main import app, PDF_DIR
    from app.services.vector_store import get_collection

    root = Path(__file__).resolve().parents[2]
    questions_path = root / "docs" / "evaluation" / "questions.json"
    manifest_path = root / "docs" / "evaluation" / "corpus.json"
    question_bytes = questions_path.read_bytes()
    questions = json.loads(question_bytes)["questions"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))["documents"]
    counts = Counter(item["filename"] for item in get_collection().get(include=["metadatas"])["metadatas"])
    for doc in manifest:
        path = PDF_DIR / doc["filename"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != doc["sha256"]:
            raise RuntimeError(f"Niezgodny dokument: {doc['filename']}")
        if not counts[doc["filename"]]:
            raise RuntimeError(f"Dokument nie ma fragmentów w indeksie: {doc['filename']}")
    if set(counts) != {doc["filename"] for doc in manifest}:
        raise RuntimeError("Indeks zawiera inny zbiór dokumentów niż zbiór testowy.")

    output_dir = root / "output" / "evaluation"
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%SZ.jsonl")
    output_path = output_dir / filename
    print(f"OUTPUT: {output_path}", flush=True)
    client = TestClient(app, raise_server_exceptions=False)
    with output_path.open("x", encoding="utf-8") as output:
        def save(record):
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
            output.flush()

        save({"type": "metadata", "utc_started": datetime.now(timezone.utc).isoformat(),
              "requested_model": args.model, "rewrite_query": False, "filename_filter": None,
              "question_set_sha256": hashlib.sha256(question_bytes).hexdigest(),
              "corpus": manifest, "indexed_fragments_by_filename": dict(counts),
              "transport": "FastAPI TestClient (in-process)", "temperature": 0.2})

        def request(path, question, k):
            started = time.perf_counter()
            response = client.post(path, json={"question": question["question"], "top_k": k,
                                              "filename": None, "rewrite_query": False})
            elapsed = round(time.perf_counter() - started, 3)
            if response.status_code == 200:
                return {"status": response.status_code, "seconds": elapsed, "data": response.json()}
            # Do not persist provider error strings: they may contain credentials.
            detail = response.text.lower()
            reason = "quota_or_rate_limit" if "429" in detail or "resource_exhausted" in detail else "request_failed"
            return {"status": response.status_code, "seconds": elapsed, "error": reason}

        total = len(questions) * 2
        done = 0
        for question in questions:
            for k in (3, 5):
                result = request("/ask/prompt", question, k)
                if result["status"] == 200:
                    result["data"] = {key: result["data"][key] for key in ("question", "search_query", "sources")}
                save({"type": "retrieval", "question_id": question["id"], "k": k, **result})
                done += 1
                if done % 10 == 0:
                    print(f"RETRIEVAL {done}/{total}", flush=True)

        done = 0
        consecutive_errors = 0
        last_start = 0.0
        stopped = False
        for question in questions:
            for k in (3, 5):
                wait = args.interval - (time.monotonic() - last_start)
                if wait > 0:
                    time.sleep(wait)
                for retry in range(3):
                    last_start = time.monotonic()
                    result = request("/ask", question, k)
                    if result.get("error") != "quota_or_rate_limit" or retry == 2:
                        break
                    print(f"RATE LIMIT {question['id']} k={k}: retry in {20 * (retry + 1)}s", flush=True)
                    save({"type": "retry", "question_id": question["id"], "k": k, "attempt": retry + 1, **result})
                    time.sleep(20 * (retry + 1))
                save({"type": "generation", "question_id": question["id"], "k": k, **result})
                done += 1
                consecutive_errors = consecutive_errors + 1 if result["status"] != 200 else 0
                print(f"GENERATION {done}/{total} {question['id']} k={k} status={result['status']} {result.get('error', '')}", flush=True)
                if consecutive_errors >= 3:
                    print("STOPPED: 3 consecutive generation errors; results preserved", flush=True)
                    stopped = True
                    break
            if stopped:
                break
        save({"type": "finished", "utc_finished": datetime.now(timezone.utc).isoformat(),
              "generation_attempts": done, "expected": total, "stopped_after_errors": stopped})
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
