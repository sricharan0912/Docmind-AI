"""
Citation Node — builds structured citations from retrieved chunks.

Extracts a 200-character excerpt around the most relevant content
and packages it as Citation objects for the frontend to render.
"""
import logging

from app.agents.state import AgentState
from app.models.chat import Citation

logger = logging.getLogger(__name__)

_EXCERPT_LENGTH = 200


def _make_excerpt(content: str) -> str:
    """Return a clean excerpt of up to _EXCERPT_LENGTH chars."""
    content = content.strip().replace("\n", " ")
    if len(content) <= _EXCERPT_LENGTH:
        return content
    # Try to end at a sentence boundary
    cutoff = content[:_EXCERPT_LENGTH].rfind(". ")
    if cutoff > _EXCERPT_LENGTH // 2:
        return content[: cutoff + 1]
    return content[:_EXCERPT_LENGTH] + "…"


def citation_node(state: AgentState) -> dict:
    chunks = state.get("retrieved_chunks", [])

    citations: list[Citation] = []
    seen: set[str] = set()

    for chunk in chunks:
        if chunk.chunk_id in seen:
            continue
        seen.add(chunk.chunk_id)
        citations.append(
            Citation(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                document_name=chunk.document_name,
                page_number=chunk.page_number,
                excerpt=_make_excerpt(chunk.content),
                score=round(chunk.score, 4),
            )
        )

    logger.info("Citations built", extra={"citation_count": len(citations)})
    return {"citations": citations}
