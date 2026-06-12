"""Session history management endpoints."""
import logging

from fastapi import APIRouter, Depends

from app.api.auth import verify_api_key
from app.core.exceptions import http_not_found
from app.db.repositories import session_repo
from app.models.api import DeleteResponse, SessionHistoryResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/{session_id}/history", response_model=SessionHistoryResponse,
            summary="Get full conversation history for a session")
async def get_session_history(
    session_id: str,
    _: str = Depends(verify_api_key),
) -> SessionHistoryResponse:
    session = await session_repo.get(session_id)
    if not session:
        raise http_not_found(f"Session '{session_id}' not found")

    messages = [m.model_dump(mode="json") for m in session.messages]
    return SessionHistoryResponse(
        session_id=session_id,
        messages=messages,
        total=len(messages),
    )


@router.delete("/{session_id}", response_model=DeleteResponse,
               summary="Delete a session and all its history")
async def delete_session(
    session_id: str,
    _: str = Depends(verify_api_key),
) -> DeleteResponse:
    session = await session_repo.get(session_id)
    if not session:
        raise http_not_found(f"Session '{session_id}' not found")

    await session_repo.delete(session_id)
    logger.info("Session deleted", extra={"session_id": session_id})
    return DeleteResponse(deleted=True, document_id=session_id)
