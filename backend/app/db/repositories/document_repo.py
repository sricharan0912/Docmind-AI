"""Firestore CRUD for Document metadata."""
import logging
from datetime import UTC, datetime
from typing import Optional

from app.db.firestore import get_firestore_client
from app.models.document import Document

logger = logging.getLogger(__name__)

_COLLECTION = "documents"


async def create(document: Document) -> None:
    db = get_firestore_client()
    await db.collection(_COLLECTION).document(document.document_id).set(
        document.model_dump(mode="json")
    )


async def get(document_id: str) -> Optional[Document]:
    db = get_firestore_client()
    snap = await db.collection(_COLLECTION).document(document_id).get()
    if not snap.exists:
        return None
    return Document(**snap.to_dict())


async def list_all() -> list[Document]:
    db = get_firestore_client()
    docs = db.collection(_COLLECTION).order_by("created_at", direction="DESCENDING").stream()
    result = []
    async for doc in docs:
        result.append(Document(**doc.to_dict()))
    return result


async def update_status(
    document_id: str,
    status: str,
    chunk_count: int = 0,
    error_message: Optional[str] = None,
) -> None:
    db = get_firestore_client()
    payload: dict = {"status": status}
    if chunk_count:
        payload["chunk_count"] = chunk_count
    if status == "ready":
        payload["ingested_at"] = datetime.now(UTC).isoformat()
    if error_message:
        payload["error_message"] = error_message
    await db.collection(_COLLECTION).document(document_id).update(payload)


async def delete(document_id: str) -> None:
    db = get_firestore_client()
    await db.collection(_COLLECTION).document(document_id).delete()
