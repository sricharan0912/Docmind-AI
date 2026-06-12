"""Sentence-boundary-aware chunker targeting 400 tokens with 50-token overlap."""
import re
import logging
from dataclasses import dataclass, field
from typing import Optional

import tiktoken

logger = logging.getLogger(__name__)

_TOKENIZER = tiktoken.get_encoding("cl100k_base")
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"\(])")
_HEADER_RE = re.compile(r"^#{1,3}\s+(.+)$", re.MULTILINE)


@dataclass
class RawChunk:
    content: str
    token_count: int
    chunk_index: int
    page_number: Optional[int] = None
    section_header: Optional[str] = None


def _count_tokens(text: str) -> int:
    return len(_TOKENIZER.encode(text))


def _split_sentences(text: str) -> list[str]:
    sentences = _SENTENCE_SPLIT.split(text)
    return [s.strip() for s in sentences if s.strip()]


def _extract_section_header(text: str) -> Optional[str]:
    m = _HEADER_RE.search(text)
    return m.group(1).strip() if m else None


def chunk_text(
    text: str,
    document_id: str,
    target_tokens: int = 400,
    overlap_tokens: int = 50,
    page_number: Optional[int] = None,
) -> list[RawChunk]:
    """
    Split text into overlapping token-bounded chunks at sentence boundaries.

    Strategy:
      1. Split into sentences.
      2. Greedily accumulate sentences until target_tokens is reached.
      3. On overflow, emit the current chunk, then seed the next chunk with
         the last ~overlap_tokens worth of content (tail overlap).
    """
    sentences = _split_sentences(text)
    if not sentences:
        return []

    chunks: list[RawChunk] = []
    buffer: list[str] = []
    buffer_tokens = 0
    chunk_index = 0
    current_header: Optional[str] = None

    for sentence in sentences:
        # Track section headers as we pass them
        header = _extract_section_header(sentence)
        if header:
            current_header = header

        sentence_tokens = _count_tokens(sentence)

        # Single sentence exceeds target — emit it as its own chunk
        if sentence_tokens >= target_tokens:
            if buffer:
                _flush(buffer, buffer_tokens, chunk_index, chunks, page_number, current_header)
                chunk_index += 1
                buffer, buffer_tokens = [], 0
            chunks.append(RawChunk(
                content=sentence,
                token_count=sentence_tokens,
                chunk_index=chunk_index,
                page_number=page_number,
                section_header=current_header,
            ))
            chunk_index += 1
            continue

        if buffer_tokens + sentence_tokens > target_tokens and buffer:
            _flush(buffer, buffer_tokens, chunk_index, chunks, page_number, current_header)
            chunk_index += 1
            # Seed next chunk with overlap from tail of current buffer
            buffer, buffer_tokens = _build_overlap(buffer, overlap_tokens)

        buffer.append(sentence)
        buffer_tokens += sentence_tokens

    if buffer:
        _flush(buffer, buffer_tokens, chunk_index, chunks, page_number, current_header)

    return chunks


def _flush(
    buffer: list[str],
    token_count: int,
    chunk_index: int,
    chunks: list[RawChunk],
    page_number: Optional[int],
    section_header: Optional[str],
) -> None:
    content = " ".join(buffer)
    chunks.append(RawChunk(
        content=content,
        token_count=token_count,
        chunk_index=chunk_index,
        page_number=page_number,
        section_header=section_header,
    ))


def _build_overlap(buffer: list[str], overlap_tokens: int) -> tuple[list[str], int]:
    """Return a suffix of buffer whose total tokens ≤ overlap_tokens."""
    tail: list[str] = []
    tail_tokens = 0
    for sentence in reversed(buffer):
        t = _count_tokens(sentence)
        if tail_tokens + t > overlap_tokens:
            break
        tail.insert(0, sentence)
        tail_tokens += t
    return tail, tail_tokens


def chunk_document(
    text: str,
    document_id: str,
    document_name: str,
    gcs_path: str,
    target_tokens: int = 400,
    overlap_tokens: int = 50,
) -> list[dict]:
    """
    Public interface: returns list of chunk dicts ready for Pinecone metadata.
    Page-aware: splits on [Page N] markers inserted by the PDF parser.
    """
    page_blocks = re.split(r"\[Page (\d+)\]", text)

    all_chunks: list[RawChunk] = []

    if len(page_blocks) == 1:
        # No page markers (DOCX/TXT/HTML)
        all_chunks = chunk_text(text, document_id, target_tokens, overlap_tokens)
    else:
        # Interleaved: [prefix, page_num, content, page_num, content, ...]
        i = 1
        while i < len(page_blocks) - 1:
            page_num = int(page_blocks[i])
            page_text = page_blocks[i + 1].strip()
            if page_text:
                page_chunks = chunk_text(
                    page_text, document_id, target_tokens, overlap_tokens, page_num
                )
                all_chunks.extend(page_chunks)
            i += 2

    # Reassign global chunk_index and build output dicts
    from datetime import UTC, datetime
    now = datetime.now(UTC).isoformat()

    result = []
    for idx, raw in enumerate(all_chunks):
        chunk_id = f"{document_id}-{idx}"
        result.append({
            "chunk_id": chunk_id,
            "document_id": document_id,
            "document_name": document_name,
            "content": raw.content,
            "token_count": raw.token_count,
            "chunk_index": idx,
            "page_number": raw.page_number,
            "section_header": raw.section_header,
            "gcs_path": gcs_path,
            "ingested_at": now,
        })

    logger.info(
        "Chunked document",
        extra={"document_id": document_id, "chunk_count": len(result)},
    )
    return result
