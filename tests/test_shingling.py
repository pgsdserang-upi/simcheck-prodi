import pytest

from app.similarity.shingling import (
    build_shingles,
    containment,
    jaccard_similarity,
    shingle_set,
)


def test_build_shingles_dasar():
    words = ["a", "b", "c", "d", "e", "f"]
    shingles = build_shingles(words, 5)
    assert shingles == [("a", "b", "c", "d", "e"), ("b", "c", "d", "e", "f")]


def test_build_shingles_dokumen_terlalu_pendek():
    assert build_shingles(["a", "b"], 5) == []


def test_build_shingles_k_tidak_valid():
    with pytest.raises(ValueError):
        build_shingles(["a"], 0)


def test_jaccard_identik():
    s = shingle_set(["a", "b", "c", "d", "e", "f"], 5)
    assert jaccard_similarity(s, s) == 1.0


def test_jaccard_tanpa_irisan():
    s1 = shingle_set(list("abcdef"), 5)
    s2 = shingle_set(list("uvwxyz"), 5)
    assert jaccard_similarity(s1, s2) == 0.0


def test_jaccard_himpunan_kosong():
    assert jaccard_similarity(set(), set()) == 0.0


def test_containment_subset():
    kecil = shingle_set(["a", "b", "c", "d", "e"], 5)
    besar = shingle_set(["x", "a", "b", "c", "d", "e", "y"], 5)
    assert containment(kecil, besar) == 1.0
