"""
Ingestion pipeline: parse → chunk → embed → upsert to Pinecone.

Called by the Cloud Tasks handler after a document is uploaded to GCS.
"""
import logging
import tempfile
from pathlib import Path
from typing import Literal

from pinecone import Pinecone

from app.config import get_settings
from app.core.exceptions import DocumentProcessingError
from app.rag.ingestion import embedder
from app.rag.ingestion.chunker import chunk_document
from app.rag.ingestion.parsers import pdf_parser, docx_parser, text_parser, html_parser

logger = logging.getLogger(__name__)

FileType = Literal["pdf", "docx", "txt", "md", "html"]

_PARSERS = {
    "pdf": pdf_parser.parse,
    "docx": docx_parser.parse,
    "txt": text_parser.parse,
    "md": text_parser.parse,
    "html": html_parser.parse,
}


def _get_pinecone_index():
    settings = get_settings()
    pc = Pinecone(api_key=settings.pinecone_api_key)
    return pc.Index(settings.pinecone_index_name)


def _parse_file(file_path: Path, file_type: FileType) -> str:
    parser = _PARSERS.get(file_type)
    if not parser:
        raise DocumentProcessingError("unknown", f"No parser for file type '{file_type}'")
    return parser(file_path)


def _upsert_to_pinecone(chunks: list[dict], embeddings: list[list[float]]) -> None:
    settings = get_settings()
    index = _get_pinecone_index()

    vectors_global: list[tuple] = []
    vectors_single: list[tuple] = []

    for chunk, embedding in zip(chunks, embeddings):
        metadata = {
            "chunk_id": chunk["chunk_id"],
            "document_id": chunk["document_id"],
            "document_name": chunk["document_name"],
            "token_count": chunk["token_count"],
            "ingested_at": chunk["ingested_at"],
            "content": chunk["content"],
        }
        if chunk.get("page_number") is not None:
            metadata["page_number"] = chunk["page_number"]
        if chunk.get("section_header") is not None:
            metadata["section_header"] = chunk["section_header"]
        entry = (chunk["chunk_id"], embedding, metadata)
        vectors_global.append(entry)
        vectors_single.append(entry)

    # Upsert in batches of 100 (Pinecone limit)
    batch_size = 100

    for i in range(0, len(vectors_global), batch_size):
        index.upsert(
            vectors=vectors_global[i : i + batch_size],
            namespace="global",
        )

    document_id = chunks[0]["document_id"] if chunks else ""
    for i in range(0, len(vectors_single), batch_size):
        index.upsert(
            vectors=vectors_single[i : i + batch_size],
            namespace=document_id,
        )

    logger.info(
        "Pinecone upsert complete",
        extra={"document_id": document_id, "vector_count": len(vectors_global)},
    )


def run_ingestion(
    file_bytes: bytes,
    file_type: FileType,
    document_id: str,
    document_name: str,
    gcs_path: str,
) -> int:
    """
    Full ingestion pipeline.

    Args:
        file_bytes: raw file content downloaded from GCS
        file_type: one of pdf | docx | txt | md | html
        document_id: unique document identifier
        document_name: human-readable name
        gcs_path: GCS URI for metadata storage

    Returns:
        Number of chunks ingested.
    """
    settings = get_settings()

    # Write to a temp file so parsers can open it by path
    suffix = f".{file_type}"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
        tmp.write(file_bytes)
        tmp.flush()
        tmp_path = Path(tmp.name)

        logger.info("Parsing document", extra={"document_id": document_id, "file_type": file_type})
        try:
            text = _parse_file(tmp_path, file_type)
        except Exception as exc:
            raise DocumentProcessingError(document_id, f"Parsing failed: {exc}") from exc

    if not text.strip():
        raise DocumentProcessingError(document_id, "Document produced no extractable text")

    logger.info("Chunking document", extra={"document_id": document_id})
    chunks = chunk_document(
        text=text,
        document_id=document_id,
        document_name=document_name,
        gcs_path=gcs_path,
        target_tokens=settings.chunk_target_tokens,
        overlap_tokens=settings.chunk_overlap_tokens,
    )

    if not chunks:
        raise DocumentProcessingError(document_id, "Chunking produced no chunks")

    logger.info("Embedding %d chunks", len(chunks), extra={"document_id": document_id})
    try:
        embeddings = embedder.embed_documents([c["content"] for c in chunks])
    except Exception as exc:
        raise DocumentProcessingError(document_id, f"Embedding failed: {exc}") from exc

    logger.info("Upserting to Pinecone", extra={"document_id": document_id})
    try:
        _upsert_to_pinecone(chunks, embeddings)
    except Exception as exc:
        raise DocumentProcessingError(document_id, f"Pinecone upsert failed: {exc}") from exc

    return len(chunks)
