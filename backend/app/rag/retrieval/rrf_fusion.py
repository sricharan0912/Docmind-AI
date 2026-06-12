"""
Reciprocal Rank Fusion (RRF) for merging dense and sparse retrieval results.

RRF formula for a single result list:
    score(d, L) = 1 / (k + rank(d, L))

Final score:
    rrf_score(d) = dense_weight * score(d, dense) + sparse_weight * score(d, sparse)
"""


def rrf_fusion(
    dense_results: list[tuple[str, float]],
    sparse_results: list[tuple[str, float]],
    k: int = 60,
    dense_weight: float = 0.7,
    sparse_weight: float = 0.3,
) -> list[tuple[str, float]]:
    """
    Merge two ranked lists using Reciprocal Rank Fusion.

    Args:
        dense_results:  [(chunk_id, score), ...] ordered by descending score
        sparse_results: [(chunk_id, score), ...] ordered by descending score
        k:              RRF constant (standard value is 60)
        dense_weight:   weight applied to dense list contributions
        sparse_weight:  weight applied to sparse list contributions

    Returns:
        Combined list of (chunk_id, rrf_score) sorted by descending rrf_score.
    """
    scores: dict[str, float] = {}

    for rank, (chunk_id, _) in enumerate(dense_results):
        scores[chunk_id] = scores.get(chunk_id, 0.0) + dense_weight * (1.0 / (k + rank + 1))

    for rank, (chunk_id, _) in enumerate(sparse_results):
        scores[chunk_id] = scores.get(chunk_id, 0.0) + sparse_weight * (1.0 / (k + rank + 1))

    return sorted(scores.items(), key=lambda x: x[1], reverse=True)
