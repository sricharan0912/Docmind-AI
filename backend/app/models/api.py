from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.models.chat import Citation


# ── Document API ─────────────────────────────────────────────────────────────

class UploadResponse(BaseModel):
    document_id: str
    document_name: str
    status: str
    task_id: str
    created_at: datetime


class DocumentListItem(BaseModel):
    document_id: str
    document_name: str
    file_type: str
    status: Literal["processing", "ready", "error"]
    chunk_count: int
    file_size_bytes: int
    created_at: datetime
    ingested_at: Optional[datetime] = None
    error_message: Optional[str] = None


class DocumentListResponse(BaseModel):
    documents: list[DocumentListItem]
    total: int


class DeleteResponse(BaseModel):
    deleted: bool
    document_id: str


# ── Chat API ──────────────────────────────────────────────────────────────────

class ChatMetadata(BaseModel):
    session_id: str
    route_taken: str
    used_web_search: bool
    cache_hit: bool
    token_usage: dict[str, int]
    latency_ms: int
    langsmith_run_url: Optional[str] = None


# SSE event shapes (serialised to JSON in the data field)
class TokenEvent(BaseModel):
    token: str
    index: int


class CitationEvent(BaseModel):
    citations: list[Citation]


class DoneEvent(BaseModel):
    pass


# ── Session API ───────────────────────────────────────────────────────────────

class SessionHistoryResponse(BaseModel):
    session_id: str
    messages: list[dict]   # serialised ChatMessage list
    total: int


# ── Health API ────────────────────────────────────────────────────────────────

class DependencyStatus(BaseModel):
    pinecone: str
    redis: str
    firestore: str


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str
    dependencies: DependencyStatus


class MetricsResponse(BaseModel):
    total_requests: int
    total_tokens_prompt: int
    total_tokens_completion: int
    cache_hit_rate: float
    avg_latency_ms: float
