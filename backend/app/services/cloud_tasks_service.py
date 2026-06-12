"""Enqueue document ingestion jobs on GCP Cloud Tasks.

In development (no GCP credentials), runs the ingestion pipeline directly
in a background asyncio task — no HTTP round-trip needed.
"""
import asyncio
import json
import logging
import os
from pathlib import Path

from app.config import get_settings
from app.models.document import IngestTaskPayload

logger = logging.getLogger(__name__)


def _is_local_dev() -> bool:
    creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    return not creds or not Path(creds).exists()


async def _run_ingest_local(payload: IngestTaskPayload) -> None:
    """Run the ingestion pipeline directly (no HTTP) for local dev."""
    from app.db.repositories import document_repo
    from app.rag.ingestion.pipeline import run_ingestion
    from app.services import gcs_service

    try:
        logger.info("Local ingestion started", extra={"document_id": payload.document_id})
        file_bytes = gcs_service.download_file(payload.gcs_path)
        chunk_count = run_ingestion(
            file_bytes=file_bytes,
            file_type=payload.file_type,  # type: ignore[arg-type]
            document_id=payload.document_id,
            document_name=payload.document_name,
            gcs_path=payload.gcs_path,
        )
        await document_repo.update_status(
            payload.document_id, status="ready", chunk_count=chunk_count
        )
        logger.info(
            "Local ingestion complete",
            extra={"document_id": payload.document_id, "chunk_count": chunk_count},
        )
    except Exception as exc:
        logger.exception("Local ingestion failed", extra={"document_id": payload.document_id})
        await document_repo.update_status(
            payload.document_id, status="error", error_message=str(exc)
        )


def enqueue_ingestion(payload: IngestTaskPayload) -> str:
    settings = get_settings()

    if _is_local_dev():
        loop = asyncio.get_event_loop()
        loop.create_task(_run_ingest_local(payload))
        task_id = f"local-task-{payload.document_id}"
        logger.info("Local ingestion task scheduled", extra={"task_id": task_id})
        return task_id

    from google.cloud import tasks_v2
    from google.protobuf import duration_pb2

    client = tasks_v2.CloudTasksClient()
    parent = client.queue_path(
        settings.gcp_project_id,
        settings.gcp_location,
        settings.cloud_tasks_queue,
    )
    task = {
        "http_request": {
            "http_method": tasks_v2.HttpMethod.POST,
            "url": f"{settings.cloud_tasks_service_url}/v1/tasks/ingest",
            "headers": {
                "Content-Type": "application/json",
                "X-API-Key": settings.api_key,
            },
            "body": json.dumps(payload.model_dump()).encode(),
        },
        "dispatch_deadline": duration_pb2.Duration(seconds=1800),
    }
    response = client.create_task(request={"parent": parent, "task": task})
    logger.info(
        "Cloud Task enqueued",
        extra={"task_name": response.name, "document_id": payload.document_id},
    )
    return response.name
