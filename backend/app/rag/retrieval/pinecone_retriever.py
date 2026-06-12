"""Dense semantic retrieval from Pinecone."""
import logging
from typing import Literal, Optional

from pinecone import Pinecone

from app.config import get_settings
from app.rag.ingestion.embedder import embed_query

logger = logging.getLogger(__name__)


def _get_index():
    settings = get_settings()
    pc = Pinecone(api_key=settings.pinecone_api_key)
    return pc.Index(settings.pinecone_index_name)


def dense_search(
    query: str,
    top_k: int,
    scope: Literal["all", "single"],
    document_id: Optional[str] = None,
) -> list[tuple[str, float, dict]]:
    """
    Query Pinecone for the top-k semantically similar chunks.

    Returns:
        List of (chunk_id, score, metadata) tuples, ordered by descending score.
    """
    settings = get_settings()
    namespace = document_id if scope == "single" and document_id else "global"

    query_embedding = embed_query(query)
    index = _get_index()

    response = index.query(
        vector=query_embedding,
        top_k=top_k,
        namespace=namespace,
        include_metadata=True,
        include_values=False,
    )

    results: list[tuple[str, float, dict]] = [
        (match.id, match.score, match.metadata or {})
        for match in (response.matches or [])
    ]

    logger.debug(
        "Dense retrieval",
        extra={"query_len": len(query), "namespace": namespace, "results": len(results)},
    )
    return results
