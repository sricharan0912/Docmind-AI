"""
Retrieval Node — hybrid search (Pinecone dense + BM25 sparse + RRF + Voyage rerank).

Populates state["retrieved_chunks"] and state["retrieval_sufficient"].
"""
import logging

from app.agents.state import AgentState
from app.config import get_settings
from app.db.repositories import document_repo
from app.models.agent import RetrievedChunk
from app.rag.retrieval.bm25_retriever import sparse_search
from app.rag.retrieval.pinecone_retriever import dense_search
from app.rag.retrieval.reranker import rerank
from app.rag.retrieval.rrf_fusion import rrf_fusion

logger = logging.getLogger(__name__)


async def retrieval_node(state: AgentState) -> dict:
    settings = get_settings()
    query = state["query"]
    scope = state["document_scope"]
    document_id = state.get("document_id")
    top_k = settings.pinecone_top_k_retrieval

    # Fetch valid document IDs from Firestore to filter out stale Pinecone vectors
    valid_docs = await document_repo.list_all()
    valid_doc_ids = {d.document_id for d in valid_docs if d.status == "ready"}

    # 1. Dense retrieval
    dense_results = dense_search(query, top_k=top_k, scope=scope, document_id=document_id)

    # 2. Sparse BM25 retrieval
    try:
        sparse_results = await sparse_search(query, top_k=top_k, scope=scope, document_id=document_id)
    except Exception as exc:
        logger.warning("BM25 search failed, using dense only: %s", exc)
        sparse_results = []

    # 3. RRF fusion
    fused = rrf_fusion(
        dense_results=[(cid, s) for cid, s, _ in dense_results],
        sparse_results=sparse_results,
        k=settings.rrf_k,
        dense_weight=settings.rrf_dense_weight,
        sparse_weight=settings.rrf_sparse_weight,
    )

    # 4. Assemble chunks from Pinecone metadata (content stored there at ingest time)
    dense_meta: dict[str, dict] = {cid: meta for cid, _, meta in dense_results}
    top_fused = fused[:top_k]
    chunks_for_rerank: list[dict] = []

    for chunk_id, rrf_score in top_fused:
        meta = dense_meta.get(chunk_id, {})
        content = meta.get("content", "")
        if not content:
            continue
        # Skip chunks whose document is no longer tracked in Firestore
        chunk_doc_id = meta.get("document_id", "")
        if valid_doc_ids and chunk_doc_id not in valid_doc_ids:
            logger.debug("Skipping stale chunk %s from deleted document %s", chunk_id, chunk_doc_id)
            continue
        chunks_for_rerank.append({
            "chunk_id": chunk_id,
            "document_id": meta.get("document_id", ""),
            "document_name": meta.get("document_name", ""),
            "content": content,
            "page_number": meta.get("page_number"),
            "section_header": meta.get("section_header"),
            "rrf_score": rrf_score,
        })

    # 5. Voyage rerank
    if chunks_for_rerank:
        try:
            reranked = rerank(query, chunks_for_rerank, top_k=settings.pinecone_top_k_final)
        except Exception as exc:
            logger.warning("Reranking failed, using RRF order: %s", exc)
            reranked = chunks_for_rerank[: settings.pinecone_top_k_final]
    else:
        reranked = []

    # 6. Convert to RetrievedChunk models
    retrieved = [
        RetrievedChunk(
            chunk_id=c["chunk_id"],
            document_id=c["document_id"],
            document_name=c["document_name"],
            content=c["content"],
            score=c.get("rerank_score", c.get("rrf_score", 0.0)),
            page_number=c.get("page_number"),
            section_header=c.get("section_header"),
        )
        for c in reranked
    ]

    top_score = retrieved[0].score if retrieved else 0.0
    sufficient = top_score >= settings.retrieval_score_threshold and len(retrieved) > 0

    logger.info(
        "Retrieval complete",
        extra={"chunk_count": len(retrieved), "top_score": top_score, "sufficient": sufficient},
    )
    return {
        "retrieved_chunks": retrieved,
        "retrieval_sufficient": sufficient,
    }
