"""
Summarizer Node — condenses retrieved chunks into a concise summary.

Used when route == "summarize". Uses gpt-4o-mini for speed and cost efficiency.
"""
import logging

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.state import AgentState
from app.config import get_settings

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a precise document summarizer. Given document excerpts,
produce a clear, structured summary that:
- Captures the main points and key facts
- Preserves important numbers, dates, and named entities
- Uses bullet points for readability
- Is concise but complete (aim for 150-300 words)

Do not add information not present in the excerpts."""


async def summarizer_node(state: AgentState) -> dict:
    settings = get_settings()
    llm = ChatOpenAI(
        model=settings.openai_fast_model,
        api_key=settings.openai_api_key,
        max_tokens=1024,
        temperature=0.1,
    )

    chunks = state.get("retrieved_chunks", [])
    if not chunks:
        return {"summary": "No document content found to summarize."}

    excerpts = "\n\n---\n\n".join(
        f"[{c.document_name}, Page {c.page_number or 'N/A'}]\n{c.content}"
        for c in chunks
    )

    messages = [
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(
            content=f"User request: {state['query']}\n\nDocument excerpts:\n\n{excerpts}"
        ),
    ]

    response = llm.invoke(messages)
    summary = response.content

    logger.info("Summarization complete", extra={"summary_len": len(summary)})
    return {"summary": summary}
