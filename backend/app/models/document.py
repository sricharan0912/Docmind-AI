from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


class DocumentChunk(BaseModel):
    chunk_id: str                          # "{doc_id}-{index}"
    document_id: str
    document_name: str
    content: str
    token_count: int
    chunk_index: int
    page_number: Optional[int] = None
    section_header: Optional[str] = None
    gcs_path: str
    ingested_at: datetime


class Document(BaseModel):
    document_id: str
    document_name: str
    file_type: Literal["pdf", "docx", "txt", "md", "html"]
    status: Literal["processing", "ready", "error"]
    file_size_bytes: int
    chunk_count: int = 0
    gcs_path: str
    error_message: Optional[str] = None
    created_at: datetime
    ingested_at: Optional[datetime] = None


class IngestTaskPayload(BaseModel):
    document_id: str
    gcs_path: str
    document_name: str
    file_type: str
