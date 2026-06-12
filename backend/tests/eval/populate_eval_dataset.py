"""
Populate eval_dataset.json by running each question through the live DocMind backend.

Usage:
    # Make sure the backend is running first (make dev or docker compose up)
    poetry run python tests/eval/populate_eval_dataset.py

    # Custom backend URL or API key:
    BACKEND_URL=http://localhost:8000 API_KEY=docmind-dev-key \\
        poetry run python tests/eval/populate_eval_dataset.py

After running, execute the eval:
    poetry run python tests/eval/run_ragas.py
"""
import json
import os
import sys
import time
import uuid
from pathlib import Path

import httpx

BACKEND_URL = os.environ.get("BACKEND_URL", "http://localhost:8000")
API_KEY = os.environ.get("API_KEY", "docmind-dev-key")
SESSION_ID = f"eval-{uuid.uuid4().hex[:8]}"
EVAL_DATASET_PATH = Path(__file__).parent / "eval_dataset.json"


def query_backend(question: str) -> tuple[str, list[str]]:
    """
    Send one question to the DocMind SSE endpoint.
    Returns (answer_text, list_of_context_strings).
    """
    params = {
        "session_id": SESSION_ID,
        "query": question,
        "scope": "all",
    }
    headers = {"X-API-Key": API_KEY, "Accept": "text/event-stream"}

    tokens: list[str] = []
    contexts: list[str] = []

    with httpx.stream(
        "GET",
        f"{BACKEND_URL}/v1/chat",
        params=params,
        headers=headers,
        timeout=60,
    ) as response:
        if response.status_code != 200:
            raise RuntimeError(f"Backend returned {response.status_code}: {response.text}")

        event_type = None
        for line in response.iter_lines():
            if line.startswith("event:"):
                event_type = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_str = line.split(":", 1)[1].strip()
                try:
                    data = json.loads(data_str)
                except json.JSONDecodeError:
                    continue

                if event_type == "token":
                    tokens.append(data.get("token", ""))
                elif event_type == "citation":
                    for citation in data.get("citations", []):
                        content = (citation.get("excerpt") or citation.get("content", "")).strip()
                        if content:
                            contexts.append(content)
                elif event_type == "error":
                    raise RuntimeError(f"Backend error: {data.get('detail', 'unknown')}")

    answer = "".join(tokens).strip()
    return answer, contexts


def populate():
    with open(EVAL_DATASET_PATH) as f:
        dataset = json.load(f)

    to_fill = [d for d in dataset if not d.get("answer") or not d.get("contexts")]
    already_filled = len(dataset) - len(to_fill)

    if not to_fill:
        print("All entries already filled. Nothing to do.")
        return

    print(f"Populating {len(to_fill)} entries ({already_filled} already filled)…")
    print(f"Backend: {BACKEND_URL}  |  Session: {SESSION_ID}\n")

    for i, entry in enumerate(dataset):
        if entry.get("answer") and entry.get("contexts"):
            print(f"  [{i+1}/{len(dataset)}] SKIP (already filled): {entry['question'][:60]}")
            continue

        print(f"  [{i+1}/{len(dataset)}] Querying: {entry['question'][:70]}…")
        try:
            answer, contexts = query_backend(entry["question"])
            entry["answer"] = answer
            entry["contexts"] = contexts
            status = f"✓  {len(contexts)} contexts, {len(answer)} chars"
        except Exception as exc:
            entry["answer"] = ""
            entry["contexts"] = []
            status = f"✗  ERROR: {exc}"

        print(f"         {status}")
        time.sleep(1)  # avoid hammering the backend between queries

    with open(EVAL_DATASET_PATH, "w") as f:
        json.dump(dataset, f, indent=2)

    filled = sum(1 for d in dataset if d.get("answer") and d.get("contexts"))
    print(f"\nDone. {filled}/{len(dataset)} entries filled → {EVAL_DATASET_PATH}")
    print("\nNext step: poetry run python tests/eval/run_ragas.py")


if __name__ == "__main__":
    populate()
