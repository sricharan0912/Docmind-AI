from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class Citation(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    page_number: Optional[int] = None
    excerpt: str       # ~200 char excerpt from the chunk
    score: float       # RRF fused score


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
    citations: list[Citation] = Field(default_factory=list)
    token_usage: Optional[dict[str, int]] = None
    timestamp: datetime


class ChatSession(BaseModel):
    session_id: str
    messages: list[ChatMessage] = Field(default_factory=list)
    created_at: datetime
    last_active: datetime
