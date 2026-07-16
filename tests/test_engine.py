"""Pengujian mesin similarity end-to-end pada level engine."""
import pytest

from app.similarity.similarity_engine import SimilarityEngine, _tfidf_cosine

SETTINGS = {
    "shingle_size": 5,
    "min_match_words": 8,
    "merge_gap_words": 12,
    "fuzz_threshold": 80,
    "sensitivity": "medium",
    "candidate_thresholds": {"low": 0.08, "medium": 0.03, "high": 0.005},
    "min_document_words": 30,
}

TEKS_A = (
    "Penelitian ini bertujuan untuk mengembangkan sistem pemeriksaan "
    "kemiripan dokumen akademik pada tingkat program studi. Sistem "
    "membandingkan dokumen mahasiswa dengan repository internal "
    "menggunakan metode shingling kata, jaccard similarity, dan "
    "verifikasi potongan teks. Hasil pemeriksaan disajikan dalam bentuk "
    "laporan yang menampilkan skor keseluruhan beserta bagian teks yang "
    "cocok dengan setiap sumber sehingga dapat ditinjau secara terbuka."
)

TEKS_B = (
    "Budidaya tanaman hidroponik memerlukan pengaturan nutrisi larutan "
    "air yang berbeda dari pertanian konvensional di lahan terbuka. "
    "Petani harus memperhatikan kadar keasaman, suhu lingkungan rumah "
    "kaca, serta intensitas cahaya matahari agar sayuran selada tumbuh "
    "optimal sepanjang musim panen berlangsung tanpa hambatan berarti."
)


def _engine():
    return SimilarityEngine(SETTINGS)


def _src(id_, text, title="Sumber"):
    return {"id": id_, "title": title, "document_type": "artikel", "text": text}


def test_dua_dokumen_identik():
    result = _engine().check(TEKS_A, [_src(1, TEKS_A)])
    assert result.overall_similarity == 100.0
    assert result.source_count == 1
    assert result.matched_words == result.total_words
    assert result.sources[0].similarity == 100.0


def test_dua_dokumen_berbeda():
    result = _engine().check(TEKS_A, [_src(1, TEKS_B)])
    assert result.overall_similarity == 0.0
    assert result.source_count == 0
    assert result.match_count == 0


def test_dokumen_kosong():
    result = _engine().check("", [_src(1, TEKS_A)])
    assert result.overall_similarity == 0.0
    assert result.total_words == 0


def test_match_sebagian():
    campuran = TEKS_B + " " + TEKS_A
    result = _engine().check(campuran, [_src(1, TEKS_A)])
    assert 0.0 < result.overall_similarity < 100.0
    assert result.matched_words >= 8


def test_pencegahan_penghitungan_ganda_dua_sumber():
    """Potongan yang sama di dua sumber tidak menaikkan overall dua kali."""
    engine = _engine()
    satu = engine.check(TEKS_A, [_src(1, TEKS_A)])
    dua = engine.check(TEKS_A, [_src(1, TEKS_A), _src(2, TEKS_A, "Sumber Dua")])

    assert dua.source_count == 2
    # Overall tidak berubah meskipun jumlah sumber bertambah.
    assert dua.overall_similarity == satu.overall_similarity == 100.0
    assert dua.matched_words == dua.total_words
    # Setiap sumber tetap punya kontribusi sendiri.
    for source in dua.sources:
        assert source.similarity == 100.0


def test_dua_sumber_dengan_match_bertumpang_tindih():
    depan = TEKS_A + " " + TEKS_B
    engine = _engine()
    result = engine.check(
        depan,
        [_src(1, TEKS_A, "Sumber A"), _src(2, TEKS_A + " " + TEKS_B, "Sumber AB")],
    )
    assert result.source_count == 2
    total_kontribusi = sum(s.matched_words for s in result.sources)
    # Kata pada bagian yang tumpang tindih dihitung sekali secara global.
    assert result.matched_words <= total_kontribusi
    assert result.overall_similarity <= 100.0


def test_match_pendek_dibawah_minimal_diabaikan():
    frasa = "metode shingling kata jaccard similarity"  # 5 kata < 8
    dokumen = TEKS_B + " " + frasa
    result = _engine().check(dokumen, [_src(1, TEKS_A)])
    assert result.overall_similarity == 0.0


def test_posisi_highlight_valid():
    campuran = TEKS_B + " " + TEKS_A
    result = _engine().check(campuran, [_src(1, TEKS_A)])
    assert result.highlight_intervals
    for start, end in result.highlight_intervals:
        assert 0 <= start < end <= len(campuran)
        # Bagian yang di-highlight harus berasal dari teks yang cocok.
        assert campuran[start:end].strip()


def test_verifikasi_fuzz_menolak_teks_sangat_berbeda():
    engine = SimilarityEngine({**SETTINGS, "fuzz_threshold": 101})
    result = engine.check(TEKS_A, [_src(1, TEKS_A)])
    # Ambang di atas 100 menolak semua potongan: tidak ada hasil palsu.
    assert result.overall_similarity == 0.0


def test_tfidf_cosine():
    assert _tfidf_cosine(TEKS_A, TEKS_A) == pytest.approx(1.0, abs=1e-6)
    nilai_beda = _tfidf_cosine(TEKS_A, TEKS_B)
    assert nilai_beda < 0.35
    assert _tfidf_cosine("", TEKS_A) == 0.0


def test_settings_tersimpan_di_hasil():
    result = _engine().check(TEKS_A, [_src(1, TEKS_A)])
    assert result.settings["shingle_size"] == 5
    assert result.settings["min_match_words"] == 8
    assert result.settings["sensitivity"] == "medium"
