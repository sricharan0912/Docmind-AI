"""
Redis-backed semantic cache for repeated queries.

Lookup: embed query → cosine similarity against stored embeddings → hit if ≥ threshold.
Write:  store {embedding, response, citations} with a 24h TTL.
"""
import hashlib
import json
import logging
from typing import Optional

import numpy as np
import redis.asyncio as aioredis

from app.config import get_settings
from app.rag.ingestion.embedder import embed_query

logger = logging.getLogger(__name__)

_CACHE_PREFIX = "semcache:"


def _get_redis() -> aioredis.Redis:
    settings = get_settings()
    return aioredis.from_url(settings.redis_url, decode_responses=False)


def _cosine_similarity(a: list[float], b: list[float]) -> float:
    va, vb = np.array(a, dtype=np.float32), np.array(b, dtype=np.float32)
    norm_a, norm_b = np.linalg.norm(va), np.linalg.norm(vb)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(va, vb) / (norm_a * norm_b))


def _bucket_key(embedding: list[float]) -> str:
    """Deterministic bucket key based on the first 8 dimensions (fast pre-filter)."""
    fingerprint = "_".join(f"{x:.2f}" for x in embedding[:8])
    h = hashlib.md5(fingerprint.encode()).hexdigest()[:8]
    return f"{_CACHE_PREFIX}bucket:{h}"


async def semantic_cache_lookup(query: str) -> Optional[dict]:
    """
    Check the cache for a semantically similar prior query.

    Returns:
        dict with "response" and "citations" if hit, else None.
    """
    settings = get_settings()
    try:
        query_embedding = embed_query(query)
        bucket_key = _bucket_key(query_embedding)

        client = _get_redis()
        async with client:
            raw = await client.get(bucket_key)
            if not raw:
                return None

            entries: list[dict] = json.loads(raw)
            for entry in entries:
                sim = _cosine_similarity(query_embedding, entry["embedding"])
                if sim >= settings.semantic_cache_threshold:
                    logger.info(
                        "Semantic cache hit",
                        extra={"similarity": round(sim, 4), "query_len": len(query)},
                    )
                    return {"response": entry["response"], "citations": entry.get("citations", [])}
    except Exception as exc:
        logger.warning("Semantic cache lookup error: %s", exc)
    return None


async def semantic_cache_write(
    query: str,
    response: str,
    citations: list[dict],
) -> None:
    """Store a query-response pair in the semantic cache."""
    settings = get_settings()
    try:
        query_embedding = embed_query(query)
        bucket_key = _bucket_key(query_embedding)

        new_entry = {
            "embedding": query_embedding,
            "response": response,
            "citations": citations,
        }

        client = _get_redis()
        async with client:
            raw = await client.get(bucket_key)
            entries: list[dict] = json.loads(raw) if raw else []

            # Avoid duplicate embeddings for the same bucket
            entries = [
                e for e in entries
                if _cosine_similarity(query_embedding, e["embedding"]) < settings.semantic_cache_threshold
            ]
            entries.append(new_entry)

            await client.setex(
                bucket_key,
                settings.semantic_cache_ttl_seconds,
                json.dumps(entries),
            )
        logger.debug("Semantic cache written", extra={"bucket": bucket_key})
    except Exception as exc:
        logger.warning("Semantic cache write error: %s", exc)
