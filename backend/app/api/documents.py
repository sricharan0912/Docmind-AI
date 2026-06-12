"""Document upload, list, and delete endpoints."""
import logging
import uuid
from datetime import UTC, datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import JSONResponse
from pinecone import Pinecone

from app.api.auth import verify_api_key
from app.config import Settings, get_settings
from app.core.exceptions import (
    FileTooLargeError,
    UnsupportedFileTypeError,
    DocumentNotFoundError,
    http_bad_request,
    http_not_found,
    http_internal,
)
from app.db.repositories import document_repo
from app.models.api import DeleteResponse, DocumentListResponse, DocumentListItem, UploadResponse
from app.models.document import Document, IngestTaskPayload
from app.services import gcs_service, cloud_tasks_service

logger = logging.getLogger(__name__)

router = APIRouter()

_ALLOWED_CONTENT_TYPES: dict[str, str] = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "text/plain": "txt",
    "text/markdown": "md",
    "text/html": "html",
    "text/x-markdown": "md",
}

_ALLOWED_EXTENSIONS: dict[str, str] = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".txt": "txt",
    ".md": "md",
    ".html": "html",
    ".htm": "html",
}


def _detect_file_type(filename: str, content_type: str) -> str:
    """Resolve file type from content-type header or filename extension."""
    file_type = _ALLOWED_CONTENT_TYPES.get(content_type)
    if file_type:
        return file_type
    import os
    ext = os.path.splitext(filename)[1].lower()
    file_type = _ALLOWED_EXTENSIONS.get(ext)
    if file_type:
        return file_type
    raise UnsupportedFileTypeError(content_type or ext)


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload a document for ingestion",
)
async def upload_document(
    file: UploadFile = File(...),
    document_name: Optional[str] = Form(default=None),
    settings: Settings = Depends(get_settings),
    _: str = Depends(verify_api_key),
) -> UploadResponse:
    # Validate size
    file_bytes = await file.read()
    if len(file_bytes) > settings.max_file_size_bytes:
        raise http_bad_request(
            f"File too large: {len(file_bytes) / 1024 / 1024:.1f}MB "
            f"(max {settings.max_file_size_mb}MB)"
        )

    # Detect file type
    try:
        file_type = _detect_file_type(file.filename or "", file.content_type or "")
    except UnsupportedFileTypeError as exc:
        raise http_bad_request(str(exc))

    # Generate IDs
    document_id = f"doc_{uuid.uuid4().hex[:12]}"
    name = document_name or file.filename or document_id
    now = datetime.now(UTC)

    # Upload raw file to GCS
    blob_name = gcs_service.make_blob_name(document_id, file.filename or f"file.{file_type}")
    try:
        gcs_path = gcs_service.upload_file(
            file_bytes=file_bytes,
            destination_blob=blob_name,
            content_type=file.content_type or "application/octet-stream",
        )
    except Exception as exc:
        logger.exception("GCS upload failed for document %s", document_id)
        raise http_internal("Failed to store document")

    # Persist metadata to Firestore
    document = Document(
        document_id=document_id,
        document_name=name,
        file_type=file_type,  # type: ignore[arg-type]
        status="processing",
        file_size_bytes=len(file_bytes),
        gcs_path=gcs_path,
        created_at=now,
    )
    await document_repo.create(document)

    # Enqueue async ingestion job
    payload = IngestTaskPayload(
        document_id=document_id,
        gcs_path=gcs_path,
        document_name=name,
        file_type=file_type,
    )
    try:
        task_id = cloud_tasks_service.enqueue_ingestion(payload)
    except Exception as exc:
        logger.exception("Failed to enqueue ingestion task for %s", document_id)
        await document_repo.update_status(document_id, "error", error_message=str(exc))
        raise http_internal("Failed to enqueue ingestion job")

    logger.info(
        "Document upload accepted",
        extra={"document_id": document_id, "file_type": file_type, "size_bytes": len(file_bytes)},
    )

    return UploadResponse(
        document_id=document_id,
        document_name=name,
        status="processing",
        task_id=task_id,
        created_at=now,
    )


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List all documents",
)
async def list_documents(
    _: str = Depends(verify_api_key),
) -> DocumentListResponse:
    documents = await document_repo.list_all()
    items = [
        DocumentListItem(
            document_id=doc.document_id,
            document_name=doc.document_name,
            file_type=doc.file_type,
            status=doc.status,
            chunk_count=doc.chunk_count,
            file_size_bytes=doc.file_size_bytes,
            created_at=doc.created_at,
            ingested_at=doc.ingested_at,
            error_message=doc.error_message,
        )
        for doc in documents
    ]
    return DocumentListResponse(documents=items, total=len(items))


@router.get(
    "/{document_id}",
    response_model=DocumentListItem,
    summary="Get a single document's status",
)
async def get_document(
    document_id: str,
    _: str = Depends(verify_api_key),
) -> DocumentListItem:
    doc = await document_repo.get(document_id)
    if not doc:
        raise http_not_found(f"Document '{document_id}' not found")
    return DocumentListItem(
        document_id=doc.document_id,
        document_name=doc.document_name,
        file_type=doc.file_type,
        status=doc.status,
        chunk_count=doc.chunk_count,
        file_size_bytes=doc.file_size_bytes,
        created_at=doc.created_at,
        ingested_at=doc.ingested_at,
        error_message=doc.error_message,
    )


@router.delete(
    "/{document_id}",
    response_model=DeleteResponse,
    summary="Delete a document and all its embeddings",
)
async def delete_document(
    document_id: str,
    settings: Settings = Depends(get_settings),
    _: str = Depends(verify_api_key),
) -> DeleteResponse:
    doc = await document_repo.get(document_id)
    if not doc:
        raise http_not_found(f"Document '{document_id}' not found")

    # Delete from GCS
    try:
        gcs_service.delete_file(doc.gcs_path)
    except Exception as exc:
        logger.warning("GCS delete failed for %s: %s", document_id, exc)

    # Delete vectors from Pinecone (both namespaces)
    try:
        pc = Pinecone(api_key=settings.pinecone_api_key)
        index = pc.Index(settings.pinecone_index_name)
        # Delete all vectors in the single-doc namespace
        index.delete(delete_all=True, namespace=document_id)
        # For global namespace, we'd need chunk IDs — query first
        results = index.query(
            vector=[0.0] * 1024,
            top_k=10000,
            namespace="global",
            filter={"document_id": {"$eq": document_id}},
            include_values=False,
        )
        ids_to_delete = [m.id for m in (results.matches or [])]
        if ids_to_delete:
            index.delete(ids=ids_to_delete, namespace="global")
    except Exception as exc:
        logger.warning("Pinecone delete failed for %s: %s", document_id, exc)

    # Delete Firestore record
    await document_repo.delete(document_id)

    logger.info("Document deleted", extra={"document_id": document_id})
    return DeleteResponse(deleted=True, document_id=document_id)
