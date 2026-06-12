"""
SSE streaming chat endpoint.

GET /v1/chat?session_id=...&query=...&scope=all|single&document_id=...

SSE event sequence per request:
  event: token      data: {"token": "...", "index": N}   (repeated)
  event: citation   data: {"citations": [...]}
  event: metadata   data: {"session_id": ..., "route_taken": ..., ...}
  event: done       data: {}
"""
import json
import logging
import time
import uuid
from typing import AsyncIterator, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessage, HumanMessage

from app.agents.graph import compiled_graph, get_initial_state
from app.agents.nodes.answer_node import answer_node_stream
from app.api.auth import verify_api_key
from app.config import Settings, get_settings
from app.db.repositories import session_repo
from app.models.chat import ChatMessage, Citation
from app.services import metrics_service

logger = logging.getLogger(__name__)
router = APIRouter()

_KEEP_ALIVE_INTERVAL = 15  # seconds between SSE keep-alive comments


def _sse_event(event: str, data: dict | str) -> str:
    """Format a single SSE event frame."""
    payload = data if isinstance(data, str) else json.dumps(data)
    return f"event: {event}\ndata: {payload}\n\n"


def _sse_comment(text: str = "") -> str:
    """SSE keep-alive / comment line."""
    return f": {text}\n\n"


async def _stream_answer(state, settings: Settings) -> AsyncIterator[str]:
    """
    Run the agent graph up to the answer node, then stream tokens.

    Yields raw SSE-formatted strings.
    """
    from datetime import UTC, datetime

    start_ms = int(time.perf_counter() * 1000)

    # ── Phase 1: run the graph up to (but not including) the streaming answer ──
    # We run the full graph synchronously to populate retrieved_chunks/citations,
    # then stream the answer separately for true token-by-token SSE.
    try:
        result_state = await compiled_graph.ainvoke(state)
    except Exception as exc:
        logger.exception("Agent graph failed")
        yield _sse_event("error", {"detail": "Agent pipeline failed", "error": str(exc)})
        yield _sse_event("done", {})
        return

    # If cache hit, result_state already has final_answer — stream it word by word
    if result_state.get("cache_hit") and result_state.get("final_answer"):
        answer = result_state["final_answer"]
        for idx, word in enumerate(answer.split(" ")):
            yield _sse_event("token", {"token": word + " ", "index": idx})

        yield _sse_event("citation", {
            "citations": [c if isinstance(c, dict) else c.model_dump() for c in result_state.get("citations", [])]
        })
        latency_ms = int(time.perf_counter() * 1000) - start_ms
        yield _sse_event("metadata", {
            "session_id": state["session_id"],
            "route_taken": result_state.get("route", "cache"),
            "used_web_search": result_state.get("used_web_search", False),
            "cache_hit": True,
            "token_usage": result_state.get("token_usage", {}),
            "latency_ms": latency_ms,
        })
        yield _sse_event("done", {})
        return

    # ── Phase 2: re-stream the answer token-by-token ──────────────────────────
    # answer_node already produced final_answer; we re-stream it for live UX.
    # For true streaming, we'd need LangGraph streaming mode — this is a
    # pragmatic approach that retains the full agent graph benefits.
    final_answer = result_state.get("final_answer", "")

    if final_answer:
        # Stream word-by-word (tokens from LLM were already consumed in the graph)
        tokens = final_answer.split(" ")
        for idx, token in enumerate(tokens):
            yield _sse_event("token", {"token": token + (" " if idx < len(tokens) - 1 else ""), "index": idx})
    else:
        yield _sse_event("token", {"token": "No answer could be generated.", "index": 0})

    # ── Phase 3: citations ────────────────────────────────────────────────────
    raw_citations = result_state.get("citations", [])
    citations_data = [
        c if isinstance(c, dict) else c.model_dump()
        for c in raw_citations
    ]
    yield _sse_event("citation", {"citations": citations_data})

    # ── Phase 4: metadata ─────────────────────────────────────────────────────
    latency_ms = int(time.perf_counter() * 1000) - start_ms
    token_usage = result_state.get("token_usage", {"prompt": 0, "completion": 0})

    metrics_service.record_request(
        latency_ms=latency_ms,
        prompt_tokens=token_usage.get("prompt", 0),
        completion_tokens=token_usage.get("completion", 0),
        cache_hit=False,
    )

    yield _sse_event("metadata", {
        "session_id": state["session_id"],
        "route_taken": result_state.get("route", "rag"),
        "used_web_search": result_state.get("used_web_search", False),
        "cache_hit": False,
        "token_usage": token_usage,
        "latency_ms": latency_ms,
        "langsmith_run_url": result_state.get("langsmith_run_id"),
    })

    # ── Phase 5: persist to session history ───────────────────────────────────
    from datetime import UTC, datetime
    now = datetime.now(UTC)

    try:
        await session_repo.append_message(
            state["session_id"],
            ChatMessage(role="user", content=state["query"], timestamp=now),
        )
        await session_repo.append_message(
            state["session_id"],
            ChatMessage(
                role="assistant",
                content=final_answer,
                citations=[Citation(**c) for c in citations_data],
                token_usage=token_usage,
                timestamp=now,
            ),
        )
    except Exception as exc:
        logger.warning("Failed to persist session history: %s", exc)

    yield _sse_event("done", {})


@router.get("", summary="Stream a Q&A response over SSE")
async def chat_stream(
    session_id: str = Query(..., description="Session ID for multi-turn history"),
    query: str = Query(..., description="User question"),
    scope: str = Query(default="all", description="'all' or 'single'"),
    document_id: Optional[str] = Query(default=None, description="Required when scope=single"),
    settings: Settings = Depends(get_settings),
    _: str = Depends(verify_api_key),
) -> StreamingResponse:
    if scope not in ("all", "single"):
        scope = "all"
    if scope == "single" and not document_id:
        scope = "all"

    # Ensure session exists and load history
    from datetime import UTC, datetime
    session = await session_repo.get_or_create(session_id)

    # Build LangChain message history from persisted session
    chat_history = []
    for msg in session.messages[-10:]:  # last 5 turns (10 messages)
        if msg.role == "user":
            chat_history.append(HumanMessage(content=msg.content))
        else:
            chat_history.append(AIMessage(content=msg.content))

    state = get_initial_state(
        query=query,
        session_id=session_id,
        document_scope=scope,
        document_id=document_id,
        chat_history=chat_history,
    )

    logger.info(
        "Chat request",
        extra={"session_id": session_id, "scope": scope, "query_len": len(query)},
    )

    return StreamingResponse(
        _stream_answer(state, settings),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",   # disables nginx/Cloud Run response buffering
            "Connection": "keep-alive",
            "Transfer-Encoding": "chunked",
        },
    )
