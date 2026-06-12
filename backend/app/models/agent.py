from typing import Literal, Optional

from pydantic import BaseModel


class RouteDecision(BaseModel):
    route: Literal["rag", "summarize", "web_search", "clarify"]
    confidence: float
    reasoning: str


class RetrievedChunk(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    content: str
    score: float        # RRF fused score
    page_number: Optional[int] = None
    section_header: Optional[str] = None
    metadata: dict = {}


class AgentRun(BaseModel):
    run_id: str
    session_id: str
    query: str
    route_taken: str
    retrieved_chunk_count: int
    used_web_search: bool
    cache_hit: bool
    latency_ms: int
    token_usage: dict[str, int]
    langsmith_run_url: Optional[str] = None
