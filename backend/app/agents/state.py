import operator
from typing import Annotated, Literal, Optional, TypedDict

from langchain_core.messages import BaseMessage

from app.models.agent import RetrievedChunk
from app.models.chat import Citation


class AgentState(TypedDict):
    # ── Inputs ───────────────────────────────────────────────────────────────
    query: str
    session_id: str
    document_scope: Literal["all", "single"]
    document_id: Optional[str]            # required when scope == "single"
    chat_history: list[BaseMessage]        # prior turns as LangChain messages

    # ── Routing ──────────────────────────────────────────────────────────────
    route: Optional[Literal["rag", "summarize", "web_search", "clarify"]]
    route_confidence: float

    # ── Retrieval ─────────────────────────────────────────────────────────────
    retrieved_chunks: list[RetrievedChunk]
    web_results: list[dict]                # Tavily result dicts
    retrieval_sufficient: bool             # False → triggers web search fallback

    # ── Processing ────────────────────────────────────────────────────────────
    summary: Optional[str]                 # output of summarizer_node
    citations: list[Citation]

    # ── Output ────────────────────────────────────────────────────────────────
    # Annotated with operator.add so LangGraph appends rather than replaces
    messages: Annotated[list[BaseMessage], operator.add]
    final_answer: Optional[str]
    used_web_search: bool
    error: Optional[str]

    # ── Observability ─────────────────────────────────────────────────────────
    cache_hit: bool
    langsmith_run_id: Optional[str]
    token_usage: dict[str, int]            # {"prompt": N, "completion": N}
    latency_ms: int
