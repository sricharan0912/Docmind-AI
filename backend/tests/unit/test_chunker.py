"""Unit tests for the text chunker."""
import pytest
from app.rag.ingestion.chunker import chunk_document, chunk_text


_SAMPLE_TEXT = (
    "Artificial intelligence is transforming industries across the globe. "
    "Machine learning models can now process vast amounts of data in real time. "
    "Natural language processing enables computers to understand human speech. "
    "Large language models like GPT and Claude are reshaping how we interact with technology. "
    "Retrieval-augmented generation combines search and generation for accurate answers. "
    "Vector databases store high-dimensional embeddings for fast semantic search. "
    "Hybrid search combines dense retrieval with keyword-based BM25 scoring. "
    "Reranking models further refine retrieval results using cross-encoder architectures. "
    "The future of AI is collaborative intelligence between humans and machines. "
    "Responsible AI development requires transparency, fairness, and privacy protection. "
) * 5  # repeat to create enough text for multiple chunks


def test_chunk_produces_at_least_one_chunk():
    chunks = chunk_document(
        text=_SAMPLE_TEXT,
        document_id="doc_test",
        document_name="Test Doc",
        gcs_path="gs://bucket/test.txt",
    )
    assert len(chunks) >= 1


def test_chunk_ids_are_unique():
    chunks = chunk_document(
        text=_SAMPLE_TEXT,
        document_id="doc_test",
        document_name="Test Doc",
        gcs_path="gs://bucket/test.txt",
    )
    ids = [c["chunk_id"] for c in chunks]
    assert len(ids) == len(set(ids))


def test_chunk_ids_use_document_prefix():
    chunks = chunk_document(
        text=_SAMPLE_TEXT,
        document_id="doc_abc",
        document_name="Test Doc",
        gcs_path="gs://bucket/test.txt",
    )
    for chunk in chunks:
        assert chunk["chunk_id"].startswith("doc_abc-")


def test_chunk_token_counts_within_bounds():
    chunks = chunk_document(
        text=_SAMPLE_TEXT,
        document_id="doc_test",
        document_name="Test Doc",
        gcs_path="gs://bucket/test.txt",
        target_tokens=400,
    )
    # Each chunk should be <= 512 tokens (target + some headroom for long sentences)
    for chunk in chunks:
        assert chunk["token_count"] <= 512, f"Chunk too large: {chunk['token_count']} tokens"


def test_chunk_metadata_fields_present():
    chunks = chunk_document(
        text=_SAMPLE_TEXT,
        document_id="doc_test",
        document_name="Test Doc",
        gcs_path="gs://bucket/test.txt",
    )
    required = {"chunk_id", "document_id", "document_name", "content", "token_count", "chunk_index"}
    for chunk in chunks:
        assert required.issubset(chunk.keys())


def test_empty_text_returns_no_chunks():
    chunks = chunk_document(
        text="   ",
        document_id="doc_empty",
        document_name="Empty",
        gcs_path="gs://bucket/empty.txt",
    )
    assert chunks == []


def test_page_markers_propagate_page_number():
    text_with_pages = "[Page 1]\nFirst page content with enough text. " * 5
    text_with_pages += "\n\n[Page 2]\nSecond page content with enough text. " * 5
    chunks = chunk_document(
        text=text_with_pages,
        document_id="doc_pdf",
        document_name="PDF Doc",
        gcs_path="gs://bucket/doc.pdf",
    )
    page_numbers = {c.get("page_number") for c in chunks}
    assert 1 in page_numbers
    assert 2 in page_numbers
