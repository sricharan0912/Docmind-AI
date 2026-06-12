"""Voyage AI cross-encoder reranking: top-20 RRF results → top-5 final."""
import logging

import voyageai
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import get_settings

logger = logging.getLogger(__name__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10), reraise=True)
def rerank(
    query: str,
    chunks: list[dict],
    top_k: int | None = None,
) -> list[dict]:
    """
    Rerank a list of chunk dicts using Voyage rerank-2.

    Args:
        query:  The user query string.
        chunks: List of chunk dicts with at least a "content" key.
                Must be in the same order as passed to RRF fusion.
        top_k:  How many to return after reranking. Defaults to settings value.

    Returns:
        Top-k chunks reordered by cross-encoder score, with "rerank_score" added.
    """
    settings = get_settings()
    final_k = top_k or settings.pinecone_top_k_final

    if not chunks:
        return []

    client = voyageai.Client(api_key=settings.voyage_api_key)
    documents = [c["content"] for c in chunks]

    result = client.rerank(
        query=query,
        documents=documents,
        model=settings.voyage_rerank_model,
        top_k=final_k,
    )

    reranked: list[dict] = []
    for item in result.results:
        chunk = chunks[item.index].copy()
        chunk["rerank_score"] = item.relevance_score
        reranked.append(chunk)

    logger.debug(
        "Reranking complete",
        extra={"input_count": len(chunks), "output_count": len(reranked)},
    )
    return reranked
