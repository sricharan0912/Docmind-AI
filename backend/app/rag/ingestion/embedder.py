"""Voyage AI embedding wrapper with batching and tenacity retry."""
import logging
from typing import Literal

import voyageai
from tenacity import retry, stop_after_attempt, wait_exponential

from app.config import get_settings

logger = logging.getLogger(__name__)


def _get_client() -> voyageai.Client:
    settings = get_settings()
    return voyageai.Client(api_key=settings.voyage_api_key)


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    reraise=True,
)
def embed_batch(
    texts: list[str],
    input_type: Literal["document", "query"] = "document",
) -> list[list[float]]:
    """Embed a batch of texts. Returns list of 1024-dim float vectors."""
    settings = get_settings()
    client = _get_client()
    result = client.embed(
        texts,
        model=settings.voyage_embed_model,
        input_type=input_type,
    )
    return result.embeddings


def embed_documents(texts: list[str], batch_size: int | None = None) -> list[list[float]]:
    """Embed document chunks in batches, returning all embeddings in order."""
    settings = get_settings()
    bs = batch_size or settings.voyage_embed_batch_size
    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), bs):
        batch = texts[i : i + bs]
        logger.debug("Embedding batch %d/%d", i // bs + 1, (len(texts) + bs - 1) // bs)
        embeddings = embed_batch(batch, input_type="document")
        all_embeddings.extend(embeddings)

    return all_embeddings


def embed_query(query: str) -> list[float]:
    """Embed a single query string."""
    embeddings = embed_batch([query], input_type="query")
    return embeddings[0]
