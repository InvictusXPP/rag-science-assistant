"""Measure 20 real local HTTP requests with query rewriting enabled.

Run from backend: python -m tools.measure_response_latency
Measurements are append-only under output/evaluation; no document is changed.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import logging
import math
import os
from pathlib import Path
import platform
import socket
import statistics
import threading
import time


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", help="Measure one question separately, for a documented retry.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    question_bytes = (root / "docs/evaluation/questions.json").read_bytes()
    questions = [q for q in json.loads(question_bytes)["questions"] if q["answerable"]]
    if len(questions) != 20:
        raise RuntimeError("Oczekiwano 20 pytań z odpowiedzią w dokumentach.")
    if args.only:
        questions = [question for question in questions if question["id"] == args.only]
        if not questions:
            raise RuntimeError("Nie znaleziono pytania o podanym identyfikatorze.")
    baseline_path = root / "output/evaluation/rewrite_answers_20261230T175326Z.jsonl"
    baseline = [json.loads(line) for line in baseline_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    baseline_meta = next(x for x in baseline if x.get("type") == "metadata")
    if hashlib.sha256(question_bytes).hexdigest() != baseline_meta["question_set_sha256"]:
        raise RuntimeError("Zestaw pytań różni się od wcześniejszych testów.")

    import httpx
    import uvicorn
    from app.main import app, PDF_DIR
    from app.services import embeddings, llm_client
    from app.services.vector_store import get_collection

    if llm_client._get_model_name() != baseline_meta["requested_model"]:
        raise RuntimeError("Model w konfiguracji różni się od modelu wcześniejszych testów.")
    if llm_client._get_client() is None:
        raise RuntimeError("Nie skonfigurowano klucza API Gemini.")
    counts = Counter(item["filename"] for item in get_collection().get(include=["metadatas"])["metadatas"])
    if dict(counts) != baseline_meta["indexed_fragments_by_filename"]:
        raise RuntimeError("Indeks różni się od wcześniejszej serii.")
    for doc in baseline_meta["corpus"]:
        path = PDF_DIR / doc["filename"]
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != doc["sha256"]:
            raise RuntimeError(f"Niezgodny dokument: {doc['filename']}")

    class WarningCapture(logging.Handler):
        def __init__(self):
            super().__init__(level=logging.WARNING)
            self.messages = []

        def emit(self, record):
            self.messages.append(record.getMessage())

    capture = WarningCapture()
    logger = logging.getLogger("app.services.llm_client")
    logger.addHandler(capture)
    listen = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    listen.bind(("127.0.0.1", 0))
    listen.listen(128)
    port = listen.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port,
                                           log_level="warning", access_log=False))
    thread = threading.Thread(target=server.run, kwargs={"sockets": [listen]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 30
    while not server.started and thread.is_alive() and time.monotonic() < deadline:
        time.sleep(0.1)
    if not server.started:
        raise RuntimeError("Nie uruchomiono lokalnego serwera pomiarowego.")

    folder = root / "output/evaluation"
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / datetime.now(timezone.utc).strftime("latency_full_rewrite_%Y%m%dT%H%M%SZ.jsonl")
    print(f"OUTPUT: {out}", flush=True)
    measurements = []
    try:
        with out.open("x", encoding="utf-8") as output, httpx.Client(
            base_url=f"http://127.0.0.1:{port}", timeout=150.0, trust_env=False
        ) as client:
            def save(row):
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
                output.flush()

            save({"type": "metadata", "utc_started": datetime.now(timezone.utc).isoformat(),
                  "question_ids": [q["id"] for q in questions], "question_sha256": baseline_meta["question_set_sha256"],
                  "documents": baseline_meta["corpus"], "indexed_fragments": dict(counts),
                  "top_k": 5, "rewrite_query": True, "requested_model": llm_client._get_model_name(),
                  "answer_temperature": 0.2, "rewrite_temperature": 0.0,
                  "embedding_model": embeddings.MODEL_NAME, "transport": "localhost TCP HTTP; no browser",
                  "cold_embedding_model_at_start": embeddings._model is None,
                  "python": platform.python_version(), "platform": platform.platform(),
                  "processor": platform.processor(), "processor_identifier": os.getenv("PROCESSOR_IDENTIFIER"),
                  "spacing_seconds": 3, "timeout_seconds": 150})
            for index, question in enumerate(questions, start=1):
                if index > 1:
                    time.sleep(3)
                capture.messages.clear()
                started = time.perf_counter()
                status = None
                payload = None
                error = None
                try:
                    response = client.post("/ask", json={"question": question["question"], "top_k": 5,
                        "filename": None, "rewrite_query": True})
                    status = response.status_code
                    payload = response.json()
                except (httpx.HTTPError, ValueError) as exc:
                    error = type(exc).__name__
                elapsed = round(time.perf_counter() - started, 3)
                fallback = bool(capture.messages)
                model = embeddings._model
                row = {"type": "measurement", "question_id": question["id"],
                       "utc_completed": datetime.now(timezone.utc).isoformat(), "seconds": elapsed,
                       "http_status": status, "rewrite_fallback": fallback,
                       "rewrite_warnings": list(capture.messages), "error": error,
                       "embedding_device": str(model.device) if model else None,
                       "search_query": payload.get("search_query") if isinstance(payload, dict) else None,
                       "sources_count": len(payload.get("sources", [])) if isinstance(payload, dict) else None}
                measurements.append(row)
                save(row)
                print(f"{index}/{len(questions)} {question['id']}: {elapsed:.3f}s HTTP={status} fallback={fallback}", flush=True)
            successful = [x for x in measurements if x["http_status"] == 200 and not x["error"]]
            clean = [x for x in successful if not x["rewrite_fallback"]]
            def describe(items):
                values = sorted(x["seconds"] for x in items)
                return {"count": len(values), "median": statistics.median(values) if values else None,
                        "p95_nearest_rank": values[math.ceil(0.95 * len(values)) - 1] if values else None,
                        "maximum": max(values) if values else None}
            save({"type": "summary", "utc_finished": datetime.now(timezone.utc).isoformat(),
                  "attempts": len(measurements), "successful_http": describe(successful),
                  "successful_rewrite": describe(clean), "fallback_count": sum(x["rewrite_fallback"] for x in measurements),
                  "error_count": sum(x["http_status"] != 200 or bool(x["error"]) for x in measurements)})
    finally:
        server.should_exit = True
        thread.join(timeout=10)
        listen.close()
        logger.removeHandler(capture)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
