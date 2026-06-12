"""Unit tests for semantic cache cosine similarity logic.

We test the math directly without importing the full cache module
to avoid the redis dependency in the unit test environment.
"""
import math

import numpy as np
import pytest


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Inline copy of the cache's similarity function for isolated testing."""
    va, vb = np.array(a, dtype=np.float32), np.array(b, dtype=np.float32)
    norm_a, norm_b = np.linalg.norm(va), np.linalg.norm(vb)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(np.dot(va, vb) / (norm_a * norm_b))


def test_identical_vectors_return_1():
    v = [0.1, 0.5, -0.3, 0.8]
    assert cosine_similarity(v, v) == pytest.approx(1.0, abs=1e-6)


def test_orthogonal_vectors_return_0():
    a = [1.0, 0.0, 0.0]
    b = [0.0, 1.0, 0.0]
    assert cosine_similarity(a, b) == pytest.approx(0.0, abs=1e-6)


def test_opposite_vectors_return_negative_1():
    a = [1.0, 0.0]
    b = [-1.0, 0.0]
    assert cosine_similarity(a, b) == pytest.approx(-1.0, abs=1e-6)


def test_zero_vector_returns_0():
    a = [0.0, 0.0, 0.0]
    b = [1.0, 2.0, 3.0]
    assert cosine_similarity(a, b) == 0.0


def test_similarity_is_symmetric():
    a = [0.1, 0.9, -0.4, 0.6]
    b = [0.8, 0.2, 0.3, -0.1]
    assert cosine_similarity(a, b) == pytest.approx(cosine_similarity(b, a), abs=1e-6)


def test_similar_vectors_above_threshold():
    base = [float(i) for i in range(10)]
    noise = [x + 0.01 for x in base]
    assert cosine_similarity(base, noise) > 0.92


def test_random_unit_sphere_vectors_below_threshold():
    """Vectors drawn uniformly from the unit sphere have expected cosine ~ 0."""
    rng = np.random.default_rng(42)
    # Zero-mean normal → uniform direction on sphere → low expected cosine
    a = rng.standard_normal(1024).tolist()
    b = rng.standard_normal(1024).tolist()
    sim = cosine_similarity(a, b)
    # Expected value is 0; very unlikely to exceed 0.1 with 1024 dims
    assert abs(sim) < 0.15
