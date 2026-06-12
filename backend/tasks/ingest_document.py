"""
Cloud Tasks HTTP handler for document ingestion.

Cloud Tasks delivers a POST to /v1/tasks/ingest with the IngestTaskPayload body.
This endpoint:
  1. Downloads the raw file from GCS.
  2. Runs the full ingestion pipeline (parse → chunk → embed → Pinecone upsert).
  3. Updates the Firestore document status to "ready" or "error".

Returning HTTP 200 signals Cloud Tasks to not retry.
Returning HTTP 500 causes Cloud Tasks to retry up to the queue's maxAttempts.
"""
import logging
from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.api.auth import verify_api_key
from app.db.repositories import document_repo
from app.models.document import IngestTaskPayload
from app.rag.ingestion.pipeline import run_ingestion
from app.services import gcs_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/tasks", tags=["tasks"])


@router.post("/ingest", dependencies=[Depends(verify_api_key)])
async def ingest_document(payload: IngestTaskPayload) -> JSONResponse:
    logger.info(
        "Ingestion task started",
        extra={"document_id": payload.document_id, "file_type": payload.file_type},
    )

    try:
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
            "Ingestion complete",
            extra={"document_id": payload.document_id, "chunk_count": chunk_count},
        )
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={"status": "ingested", "chunk_count": chunk_count},
        )

    except Exception as exc:
        logger.exception(
            "Ingestion failed", extra={"document_id": payload.document_id}
        )
        await document_repo.update_status(
            payload.document_id,
            status="error",
            error_message=str(exc),
        )
        # Return 500 so Cloud Tasks retries
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": str(exc)},
        )
