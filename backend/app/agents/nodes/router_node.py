"""
Router Node — classifies the user query and decides which agent path to take.

Uses GPT-4o-mini for fast, cheap classification with structured output.
"""
import json
import logging

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.state import AgentState
from app.config import get_settings
from app.models.agent import RouteDecision

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a query router for a document Q&A system.

Classify the user's query into exactly one of these routes:
- "rag": The query asks a question that should be answered from uploaded documents.
- "summarize": The user explicitly wants a summary of a document or section.
- "web_search": The query asks about current events, recent data, or things unlikely to be in documents.
- "clarify": The query is ambiguous, too vague, or needs more context before it can be answered.

Respond ONLY with valid JSON matching this exact schema:
{
  "route": "<rag|summarize|web_search|clarify>",
  "confidence": <float between 0.0 and 1.0>,
  "reasoning": "<one sentence explaining the classification>"
}"""


def router_node(state: AgentState) -> dict:
    settings = get_settings()
    llm = ChatOpenAI(
        model=settings.openai_fast_model,
        api_key=settings.openai_api_key,
        max_tokens=256,
        temperature=0.0,
    )

    history_context = ""
    if state.get("chat_history"):
        recent = state["chat_history"][-4:]  # last 2 turns
        history_context = "\n".join(
            f"{m.type.upper()}: {m.content}" for m in recent
        )

    user_content = f"Query: {state['query']}"
    if history_context:
        user_content = f"Recent conversation:\n{history_context}\n\n{user_content}"

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=user_content),
    ]

    try:
        response = llm.invoke(messages)
        raw = response.content.strip()
        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        data = json.loads(raw)
        decision = RouteDecision(**data)
    except Exception as exc:
        logger.warning("Router parsing failed (%s), defaulting to rag", exc)
        decision = RouteDecision(route="rag", confidence=0.5, reasoning="Parse error fallback")

    logger.info(
        "Route decision",
        extra={"route": decision.route, "confidence": decision.confidence},
    )
    return {
        "route": decision.route,
        "route_confidence": decision.confidence,
    }
