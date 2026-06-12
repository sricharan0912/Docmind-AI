"""
BM25 sparse keyword retrieval over the Firestore chunk corpus.

The BM25 index is built at query time from the chunk texts fetched from Firestore.
For large corpora consider caching the index in memory with a TTL.
"""
import logging
from typing import Literal, Optional

from rank_bm25 import BM25Okapi

from app.db.firestore import get_firestore_client

logger = logging.getLogger(__name__)


async def _load_chunks(
    scope: Literal["all", "single"],
    document_id: Optional[str] = None,
) -> list[dict]:
    """Fetch chunk content + metadata from Firestore."""
    db = get_firestore_client()
    col = db.collection("chunks")

    if scope == "single" and document_id:
        query = col.where("document_id", "==", document_id)
    else:
        query = col

    docs = []
    async for snap in query.stream():
        docs.append(snap.to_dict())
    return docs


def _tokenize(text: str) -> list[str]:
    """Simple whitespace + lowercase tokenization."""
    import re
    return re.findall(r"\w+", text.lower())


async def sparse_search(
    query: str,
    top_k: int,
    scope: Literal["all", "single"],
    document_id: Optional[str] = None,
) -> list[tuple[str, float]]:
    """
    Run BM25 over the corpus and return top_k (chunk_id, score) tuples.
    """
    chunks = await _load_chunks(scope, document_id)
    if not chunks:
        return []

    tokenized_corpus = [_tokenize(c.get("content", "")) for c in chunks]
    bm25 = BM25Okapi(tokenized_corpus)

    query_tokens = _tokenize(query)
    scores = bm25.get_scores(query_tokens)  # numpy array, one score per chunk

    # Pair with chunk_id and sort descending
    ranked: list[tuple[str, float]] = [
        (chunks[i]["chunk_id"], float(scores[i]))
        for i in range(len(chunks))
        if scores[i] > 0
    ]
    ranked.sort(key=lambda x: x[1], reverse=True)

    logger.debug(
        "BM25 retrieval",
        extra={"corpus_size": len(chunks), "nonzero_results": len(ranked)},
    )
    return ranked[:top_k]
