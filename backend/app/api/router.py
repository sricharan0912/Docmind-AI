from fastapi import APIRouter

from app.api import documents, chat, sessions, health
from tasks import ingest_document

api_router = APIRouter(prefix="/v1")

api_router.include_router(health.router)
api_router.include_router(documents.router, prefix="/documents", tags=["documents"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(sessions.router, prefix="/sessions", tags=["sessions"])
api_router.include_router(ingest_document.router, tags=["tasks"])
