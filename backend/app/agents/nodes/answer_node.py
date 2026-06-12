"""
Answer Node — generates the final streaming answer using GPT-4o.

Assembles the full context (retrieved chunks + web results + chat history)
and streams the response token-by-token.
"""
import logging
from typing import AsyncIterator

from langchain_openai import ChatOpenAI
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from app.agents.state import AgentState
from app.config import get_settings

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are DocMind, an expert research assistant that answers questions
based on provided document excerpts. You:
- Answer only from the provided context unless supplemented by web search results
- Cite sources naturally in your answer (e.g., "According to [Document Name], ...")
- Acknowledge when the context is insufficient to fully answer
- Use clear, well-structured markdown formatting
- Are concise but thorough — prefer depth over length

If web search results are provided, clearly distinguish them from document content."""


def _build_context(state: AgentState) -> str:
    parts: list[str] = []

    # Document chunks
    chunks = state.get("retrieved_chunks", [])
    if chunks:
        parts.append("## Document Context\n")
        for chunk in chunks:
            header = f"**{chunk.document_name}**"
            if chunk.page_number:
                header += f" (Page {chunk.page_number})"
            if chunk.section_header:
                header += f" — {chunk.section_header}"
            parts.append(f"{header}\n{chunk.content}\n")

    # Summarizer output
    summary = state.get("summary")
    if summary:
        parts.append(f"## Document Summary\n{summary}\n")

    # Web search results
    web_results = state.get("web_results", [])
    if web_results:
        parts.append("## Web Search Results\n")
        for r in web_results:
            parts.append(f"**{r.get('title', 'Result')}** ({r.get('url', '')})\n{r.get('content', '')}\n")

    return "\n".join(parts) if parts else "No context available."


async def answer_node_stream(state: AgentState) -> AsyncIterator[str]:
    """Async generator yielding answer tokens for SSE streaming."""
    settings = get_settings()
    llm = ChatOpenAI(
        model=settings.openai_main_model,
        api_key=settings.openai_api_key,
        max_tokens=2048,
        temperature=0.1,
        streaming=True,
    )

    context = _build_context(state)
    messages: list = [SystemMessage(content=_SYSTEM_PROMPT)]

    # Inject recent chat history
    for msg in state.get("chat_history", [])[-6:]:
        messages.append(msg)

    messages.append(
        HumanMessage(content=f"Context:\n{context}\n\nQuestion: {state['query']}")
    )

    full_answer = ""
    prompt_tokens = 0
    completion_tokens = 0

    async for chunk in llm.astream(messages):
        token = chunk.content
        if token:
            full_answer += token
            completion_tokens += 1
            yield token

    logger.info(
        "Answer generated",
        extra={
            "answer_len": len(full_answer),
            "completion_tokens": completion_tokens,
        },
    )


def answer_node(state: AgentState) -> dict:
    """Sync version used in non-streaming LangGraph invocations."""
    settings = get_settings()
    llm = ChatOpenAI(
        model=settings.openai_main_model,
        api_key=settings.openai_api_key,
        max_tokens=2048,
        temperature=0.1,
    )

    context = _build_context(state)
    messages: list = [SystemMessage(content=_SYSTEM_PROMPT)]
    for msg in state.get("chat_history", [])[-6:]:
        messages.append(msg)
    messages.append(
        HumanMessage(content=f"Context:\n{context}\n\nQuestion: {state['query']}")
    )

    response = llm.invoke(messages)
    answer = response.content
    token_usage = response.response_metadata.get("token_usage", {})

    return {
        "final_answer": answer,
        "messages": [AIMessage(content=answer)],
        "token_usage": {
            "prompt": token_usage.get("prompt_tokens", 0),
            "completion": token_usage.get("completion_tokens", 0),
        },
    }
