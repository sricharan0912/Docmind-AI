"""
LangGraph StateGraph — DocMind agent orchestration.

Graph topology:
    START
      └─ check_cache ──hit──→ END
              │ miss
              ▼
         router_node
              │
        ┌─────┼──────────┬───────────┐
        ▼     ▼          ▼           ▼
      rag  summarize  web_search  clarify
        │      │          │           │
        ▼      │          │           │
    retrieval_node        │           │
        │      │          │           │
    sufficient?           │           │
     yes │ no             │           │
         ▼  └──→ web_search_node ─────┤
    citation_node ←───────────────────┘
         │
         ▼
     answer_node ──→ cache_write ──→ END
"""
import logging
from typing import Literal

from langgraph.graph import END, START, StateGraph

from app.agents.nodes.answer_node import answer_node
from app.agents.nodes.citation_node import citation_node
from app.agents.nodes.retrieval_node import retrieval_node
from app.agents.nodes.router_node import router_node
from app.agents.nodes.summarizer_node import summarizer_node
from app.agents.nodes.web_search_node import web_search_node
from app.agents.state import AgentState

logger = logging.getLogger(__name__)


# ── Conditional edge functions ────────────────────────────────────────────────

def _route_from_router(state: AgentState) -> Literal["retrieval_node", "summarizer_node", "web_search_node", "clarify_node"]:
    route = state.get("route", "rag")
    mapping = {
        "rag": "retrieval_node",
        "summarize": "summarizer_node",
        "web_search": "web_search_node",
        "clarify": "clarify_node",
    }
    return mapping.get(route, "retrieval_node")  # type: ignore[return-value]


def _check_retrieval_sufficiency(state: AgentState) -> Literal["citation_node", "web_search_node"]:
    if state.get("retrieval_sufficient", False):
        return "citation_node"
    return "web_search_node"


def _check_cache(state: AgentState) -> Literal["router_node", END]:  # type: ignore[valid-type]
    if state.get("cache_hit", False):
        return END
    return "router_node"


# ── Node implementations for inline nodes ─────────────────────────────────────

def clarify_node(state: AgentState) -> dict:
    """Return a clarification request to the user."""
    return {
        "final_answer": (
            "I need a bit more context to answer accurately. "
            "Could you please clarify what specific information you're looking for?"
        ),
        "citations": [],
    }


async def cache_check_node(state: AgentState) -> dict:
    """Check Redis semantic cache. Returns early if hit."""
    try:
        from app.rag.cache.semantic_cache import semantic_cache_lookup
        result = await semantic_cache_lookup(state["query"])
        if result:
            logger.info("Semantic cache hit", extra={"session_id": state.get("session_id")})
            return {
                "cache_hit": True,
                "final_answer": result["response"],
                "citations": result.get("citations", []),
            }
    except Exception as exc:
        logger.warning("Cache check failed, proceeding: %s", exc)
    return {"cache_hit": False}


async def cache_write_node(state: AgentState) -> dict:
    """Write the answer to Redis semantic cache after a successful response."""
    if state.get("cache_hit") or not state.get("final_answer"):
        return {}
    try:
        from app.rag.cache.semantic_cache import semantic_cache_write
        await semantic_cache_write(
            query=state["query"],
            response=state["final_answer"],
            citations=[c.model_dump() for c in state.get("citations", [])],
        )
    except Exception as exc:
        logger.warning("Cache write failed: %s", exc)
    return {}


# ── Graph compilation ─────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)

    # Register nodes
    graph.add_node("cache_check", cache_check_node)
    graph.add_node("router_node", router_node)
    graph.add_node("retrieval_node", retrieval_node)
    graph.add_node("summarizer_node", summarizer_node)
    graph.add_node("web_search_node", web_search_node)
    graph.add_node("citation_node", citation_node)
    graph.add_node("answer_node", answer_node)
    graph.add_node("clarify_node", clarify_node)
    graph.add_node("cache_write", cache_write_node)

    # Edges
    graph.add_edge(START, "cache_check")

    graph.add_conditional_edges(
        "cache_check",
        _check_cache,
        {"router_node": "router_node", END: END},
    )

    graph.add_conditional_edges(
        "router_node",
        _route_from_router,
        {
            "retrieval_node": "retrieval_node",
            "summarizer_node": "summarizer_node",
            "web_search_node": "web_search_node",
            "clarify_node": "clarify_node",
        },
    )

    # After retrieval — check if we have enough context
    graph.add_conditional_edges(
        "retrieval_node",
        _check_retrieval_sufficiency,
        {"citation_node": "citation_node", "web_search_node": "web_search_node"},
    )

    # Summarizer feeds into citation, then answer
    graph.add_edge("summarizer_node", "retrieval_node")

    # Web search → citation → answer
    graph.add_edge("web_search_node", "citation_node")
    graph.add_edge("citation_node", "answer_node")

    # Clarify goes directly to answer (no retrieval needed)
    graph.add_edge("clarify_node", "answer_node")

    # Answer → cache write → END
    graph.add_edge("answer_node", "cache_write")
    graph.add_edge("cache_write", END)

    return graph


# Compiled graph singleton (thread-safe, compiled once at import time)
compiled_graph = build_graph().compile()


def get_initial_state(
    query: str,
    session_id: str,
    document_scope: str = "all",
    document_id: str | None = None,
    chat_history: list | None = None,
) -> AgentState:
    """Build the initial AgentState for a new query."""
    return AgentState(
        query=query,
        session_id=session_id,
        document_scope=document_scope,  # type: ignore[arg-type]
        document_id=document_id,
        chat_history=chat_history or [],
        route=None,
        route_confidence=0.0,
        retrieved_chunks=[],
        web_results=[],
        retrieval_sufficient=False,
        summary=None,
        citations=[],
        messages=[],
        final_answer=None,
        used_web_search=False,
        error=None,
        cache_hit=False,
        langsmith_run_id=None,
        token_usage={"prompt": 0, "completion": 0},
        latency_ms=0,
    )
