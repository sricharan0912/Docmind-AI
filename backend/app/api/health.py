import logging
from typing import Any

import redis.asyncio as aioredis
from fastapi import APIRouter, Depends
from google.cloud import firestore
from pinecone import Pinecone

from app.config import Settings, get_settings
from app.models.api import DependencyStatus, HealthResponse, MetricsResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])

APP_VERSION = "1.0.0"


async def _check_pinecone(settings: Settings) -> str:
    try:
        pc = Pinecone(api_key=settings.pinecone_api_key)
        pc.describe_index(settings.pinecone_index_name)
        return "ok"
    except Exception as exc:
        logger.warning("Pinecone health check failed: %s", exc)
        return "degraded"


async def _check_redis(settings: Settings) -> str:
    try:
        client = aioredis.from_url(settings.redis_url, socket_connect_timeout=2)
        await client.ping()
        await client.aclose()
        return "ok"
    except Exception as exc:
        logger.warning("Redis health check failed: %s", exc)
        return "degraded"


async def _check_firestore(settings: Settings) -> str:
    try:
        db = firestore.AsyncClient(project=settings.gcp_project_id)
        await db.collection("_health").document("ping").get()
        return "ok"
    except Exception as exc:
        logger.warning("Firestore health check failed: %s", exc)
        return "degraded"


@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    pinecone_status, redis_status, firestore_status = await _check_all(settings)
    overall = (
        "ok"
        if all(s == "ok" for s in [pinecone_status, redis_status, firestore_status])
        else "degraded"
    )
    return HealthResponse(
        status=overall,
        version=APP_VERSION,
        environment=settings.environment,
        dependencies=DependencyStatus(
            pinecone=pinecone_status,
            redis=redis_status,
            firestore=firestore_status,
        ),
    )


@router.get("/health/liveness", summary="Liveness probe (Cloud Run)")
async def liveness() -> dict[str, str]:
    return {"status": "alive"}


@router.get("/health/readiness", summary="Readiness probe (Cloud Run)")
async def readiness(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    pinecone_status, redis_status, _ = await _check_all(settings)
    ready = pinecone_status == "ok" and redis_status == "ok"
    return {"ready": ready, "pinecone": pinecone_status, "redis": redis_status}


async def _check_all(settings: Settings) -> tuple[str, str, str]:
    import asyncio
    pinecone_status, redis_status, firestore_status = await asyncio.gather(
        _check_pinecone(settings),
        _check_redis(settings),
        _check_firestore(settings),
    )
    return pinecone_status, redis_status, firestore_status


@router.get("/metrics", response_model=MetricsResponse, summary="API usage metrics")
async def get_metrics() -> MetricsResponse:
    from app.services.metrics_service import get_metrics
    data = get_metrics()
    return MetricsResponse(**data)
