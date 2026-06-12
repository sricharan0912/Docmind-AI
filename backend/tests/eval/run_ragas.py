"""
RAGAS evaluation runner for DocMind RAG pipeline.

Usage:
    # 1. Populate answers first (requires running backend):
    poetry run python tests/eval/populate_eval_dataset.py

    # 2. Then run evals:
    poetry run python tests/eval/run_ragas.py

Requires:
    - OPENAI_API_KEY set in environment
    - eval_dataset.json populated with answers + contexts (run populate script first)

Target thresholds (portfolio):
    faithfulness       > 0.85   — answer is grounded in retrieved context, no hallucination
    answer_relevancy   > 0.80   — answer actually addresses the question asked
    context_recall     > 0.75   — retrieved chunks contain the ground truth information
    context_precision  > 0.70   — retrieved chunks are relevant (not noisy)
"""
import asyncio
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2]))

# RAGAS uses asyncio internally; give it a clean event loop to avoid hangs
try:
    loop = asyncio.get_event_loop()
    if loop.is_closed():
        asyncio.set_event_loop(asyncio.new_event_loop())
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

# Load .env from repo root so OPENAI_API_KEY is available without manual export
_env_file = Path(__file__).parents[3] / ".env"
if _env_file.exists():
    with open(_env_file) as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _, _v = _line.partition("=")
                os.environ.setdefault(_k.strip(), _v.strip())

from datasets import Dataset
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from ragas import evaluate
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import (
    answer_relevancy,
    context_precision,
    context_recall,
    faithfulness,
)

EVAL_DATASET_PATH = Path(__file__).parent / "eval_dataset.json"
THRESHOLDS = {
    "faithfulness": 0.85,
    "answer_relevancy": 0.80,
    "context_recall": 0.75,
    "context_precision": 0.70,
}


def _configure_ragas_llm():
    """Use GPT-4o-mini for RAGAS judge — cheap and accurate enough for evals."""
    api_key = os.environ.get("OPENAI_API_KEY", "")
    llm = LangchainLLMWrapper(ChatOpenAI(model="gpt-4o-mini", api_key=api_key, temperature=0))
    embeddings = LangchainEmbeddingsWrapper(OpenAIEmbeddings(api_key=api_key))
    for metric in [faithfulness, answer_relevancy, context_recall, context_precision]:
        metric.llm = llm
    answer_relevancy.embeddings = embeddings


def load_dataset() -> Dataset:
    with open(EVAL_DATASET_PATH) as f:
        data = json.load(f)
    filled = [d for d in data if d.get("answer") and d.get("contexts")]
    if not filled:
        raise ValueError(
            "eval_dataset.json has no filled entries.\n"
            "Run first: poetry run python tests/eval/populate_eval_dataset.py"
        )
    print(f"Loaded {len(filled)} filled Q&A pairs (skipped {len(data) - len(filled)} empty)")
    return Dataset.from_list(filled)


def run_evaluation() -> dict:
    _configure_ragas_llm()
    dataset = load_dataset()

    result = evaluate(
        dataset,
        metrics=[faithfulness, answer_relevancy, context_recall, context_precision],
    )
    scores = result.to_pandas().mean(numeric_only=True).to_dict()
    return scores


def check_thresholds(scores: dict) -> bool:
    all_pass = True
    print("\n" + "=" * 52)
    print("  RAGAS Evaluation Results — DocMind")
    print("=" * 52)
    for metric, threshold in THRESHOLDS.items():
        score = scores.get(metric, 0.0)
        passed = score >= threshold
        status = "✓ PASS" if passed else "✗ FAIL"
        bar = "█" * int(score * 20) + "░" * (20 - int(score * 20))
        if not passed:
            all_pass = False
        print(f"  {status}  {metric:<22} {bar} {score:.3f}  (≥{threshold})")
    print("=" * 52)
    print(f"  Overall: {'ALL PASSED ✓' if all_pass else 'SOME FAILED ✗'}")
    print("=" * 52)
    return all_pass


if __name__ == "__main__":
    scores = run_evaluation()
    passed = check_thresholds(scores)

    report_path = Path(__file__).parent / "metrics_report.json"
    with open(report_path, "w") as f:
        json.dump({"scores": scores, "passed": passed, "thresholds": THRESHOLDS}, f, indent=2)
    print(f"\nReport saved → {report_path}")

    sys.exit(0 if passed else 1)
