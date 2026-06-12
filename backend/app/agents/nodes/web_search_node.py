"""
Web Search Node — Tavily fallback when document retrieval is insufficient.

Triggered when: route == "web_search" OR retrieval_sufficient == False.
"""
import logging

from tavily import TavilyClient

from app.agents.state import AgentState
from app.config import get_settings

logger = logging.getLogger(__name__)


async def web_search_node(state: AgentState) -> dict:
    settings = get_settings()
    client = TavilyClient(api_key=settings.tavily_api_key)

    try:
        response = client.search(
            query=state["query"],
            max_results=settings.tavily_max_results,
            search_depth="advanced",
            include_answer=True,
        )
        results = response.get("results", [])
        logger.info("Web search complete", extra={"result_count": len(results)})
    except Exception as exc:
        logger.error("Tavily search failed: %s", exc)
        results = []

    return {
        "web_results": results,
        "used_web_search": True,
    }
