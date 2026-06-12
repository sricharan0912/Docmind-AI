"""Unit tests for RRF fusion math."""
import pytest
from app.rag.retrieval.rrf_fusion import rrf_fusion


def test_dense_only_results():
    dense = [("a", 0.9), ("b", 0.7), ("c", 0.5)]
    result = rrf_fusion(dense_results=dense, sparse_results=[], k=60)
    ids = [r[0] for r in result]
    # Dense-only: a ranked 0, b ranked 1, c ranked 2 — a should score highest
    assert ids[0] == "a"
    assert ids[1] == "b"


def test_sparse_only_results():
    sparse = [("x", 10.0), ("y", 5.0)]
    result = rrf_fusion(dense_results=[], sparse_results=sparse, k=60)
    ids = [r[0] for r in result]
    assert ids[0] == "x"


def test_scores_are_positive():
    dense = [("a", 0.9), ("b", 0.6)]
    sparse = [("b", 8.0), ("a", 3.0)]
    result = rrf_fusion(dense, sparse)
    for _, score in result:
        assert score > 0


def test_shared_chunk_gets_higher_score():
    """A chunk that appears in both lists should outscore a chunk in only one list."""
    dense = [("shared", 0.9), ("dense_only", 0.5)]
    sparse = [("shared", 8.0), ("sparse_only", 4.0)]
    result_map = dict(rrf_fusion(dense, sparse))
    assert result_map["shared"] > result_map["dense_only"]
    assert result_map["shared"] > result_map["sparse_only"]


def test_output_sorted_descending():
    dense = [("a", 0.9), ("b", 0.7), ("c", 0.4)]
    sparse = [("c", 10.0), ("a", 5.0)]
    result = rrf_fusion(dense, sparse)
    scores = [s for _, s in result]
    assert scores == sorted(scores, reverse=True)


def test_weights_respected():
    """With dense_weight=1.0, sparse=0.0, sparse-only chunk should be absent from top."""
    dense = [("d1", 0.9), ("d2", 0.8)]
    sparse = [("s1", 99.0)]
    result = rrf_fusion(dense, sparse, dense_weight=1.0, sparse_weight=0.0)
    result_map = dict(result)
    # s1 has zero dense contribution, so score = 0
    assert result_map.get("s1", 0.0) == 0.0


def test_rrf_k_constant_reduces_score():
    """Higher k → smaller individual scores (denominator grows)."""
    dense = [("a", 0.9)]
    result_k60 = dict(rrf_fusion(dense, [], k=60))
    result_k600 = dict(rrf_fusion(dense, [], k=600))
    assert result_k60["a"] > result_k600["a"]
