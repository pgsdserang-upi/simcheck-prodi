from app.similarity.text_normalizer import (
    clean_whitespace,
    normalize_word,
    tokenize,
)


def test_normalisasi_unicode_nfkc():
    # Ligatur "ﬁ" harus menjadi "fi".
    assert normalize_word("ﬁnal") == "final"


def test_normalisasi_casefold():
    assert normalize_word("Metode") == "metode"
    assert normalize_word("ANALISIS") == "analisis"


def test_tokenize_menyimpan_posisi_teks_asli():
    text = "Metode  Penelitian\nKualitatif"
    tokens = tokenize(text)
    assert [t.norm for t in tokens] == ["metode", "penelitian", "kualitatif"]
    for t in tokens:
        assert text[t.start : t.end].casefold() == t.norm


def test_tokenize_teks_kosong():
    assert tokenize("") == []
    assert tokenize("   \n\t ") == []


def test_clean_whitespace():
    assert clean_whitespace("  a\n\nb\t c  ") == "a b c"
