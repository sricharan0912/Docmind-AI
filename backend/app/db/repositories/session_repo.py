"""Firestore CRUD for ChatSession and message history."""
import logging
from datetime import UTC, datetime
from typing import Optional

from app.db.firestore import get_firestore_client
from app.models.chat import ChatMessage, ChatSession

logger = logging.getLogger(__name__)

_COLLECTION = "sessions"


async def get_or_create(session_id: str) -> ChatSession:
    db = get_firestore_client()
    snap = await db.collection(_COLLECTION).document(session_id).get()
    if snap.exists:
        return ChatSession(**snap.to_dict())

    now = datetime.now(UTC)
    session = ChatSession(
        session_id=session_id,
        messages=[],
        created_at=now,
        last_active=now,
    )
    await db.collection(_COLLECTION).document(session_id).set(
        session.model_dump(mode="json")
    )
    return session


async def get(session_id: str) -> Optional[ChatSession]:
    db = get_firestore_client()
    snap = await db.collection(_COLLECTION).document(session_id).get()
    if not snap.exists:
        return None
    return ChatSession(**snap.to_dict())


async def append_message(session_id: str, message: ChatMessage) -> None:
    """Append one message to the session's history and update last_active."""
    db = get_firestore_client()
    doc_ref = db.collection(_COLLECTION).document(session_id)

    # Use ArrayUnion for real Firestore; plain list append for local dev stub
    from app.db.firestore import _is_local_dev
    if _is_local_dev():
        snap = await doc_ref.get()
        existing = snap.to_dict() if snap.exists else {}
        messages = existing.get("messages", [])
        messages.append(message.model_dump(mode="json"))
        await doc_ref.update({
            "messages": messages,
            "last_active": datetime.now(UTC).isoformat(),
        })
    else:
        from google.cloud import firestore as fs
        await doc_ref.update({
            "messages": fs.ArrayUnion([message.model_dump(mode="json")]),
            "last_active": datetime.now(UTC).isoformat(),
        })


async def delete(session_id: str) -> None:
    db = get_firestore_client()
    await db.collection(_COLLECTION).document(session_id).delete()
