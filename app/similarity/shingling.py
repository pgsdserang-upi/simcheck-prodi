"""Pembuatan word shingles dan Jaccard similarity."""


def build_shingles(words: list[str], k: int) -> list[tuple[str, ...]]:
    """Shingle ke-i mencakup kata pada posisi i .. i+k-1."""
    if k <= 0:
        raise ValueError("Ukuran shingle harus positif.")
    if len(words) < k:
        return []
    return [tuple(words[i : i + k]) for i in range(len(words) - k + 1)]


def shingle_set(words: list[str], k: int) -> set[tuple[str, ...]]:
    return set(build_shingles(words, k))


def jaccard_similarity(set_a: set, set_b: set) -> float:
    if not set_a and not set_b:
        return 0.0
    union = len(set_a | set_b)
    if union == 0:
        return 0.0
    return len(set_a & set_b) / union


def containment(set_a: set, set_b: set) -> float:
    """Proporsi shingle dokumen utama (A) yang muncul di sumber (B).

    Lebih tahan terhadap perbedaan panjang dokumen dibanding Jaccard murni.
    """
    if not set_a:
        return 0.0
    return len(set_a & set_b) / len(set_a)
