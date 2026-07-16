"""Mesin similarity SimCheck Prodi.

Tahapan:
1.  Teks sudah diekstrak oleh document_reader.
2.  Normalisasi Unicode + tokenisasi (text_normalizer) — teks asli disimpan
    agar bagian yang cocok dapat di-highlight.
3.  Word shingles (shingling).
4.  Pencarian kandidat sumber berdasarkan Jaccard/containment shingle.
5.  TF-IDF cosine similarity sebagai metrik pendukung per sumber.
6.  Alignment posisi shingle menjadi run kata berurutan.
7.  Penggabungan run berdekatan dan penghapusan tumpang tindih
    (match_merger).
8.  Verifikasi setiap potongan dengan RapidFuzz.
9.  Overall similarity dihitung dari HIMPUNAN posisi kata unik dokumen
    utama yang tercakup match valid, sehingga potongan yang cocok dengan
    beberapa sumber tidak dihitung berkali-kali.

Seluruh ambang berasal dari konfigurasi (config.SIMILARITY).
"""
import time
from collections import defaultdict
from dataclasses import dataclass, field

from rapidfuzz import fuzz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.similarity import match_merger
from app.similarity.shingling import (
    build_shingles,
    containment,
    jaccard_similarity,
)
from app.similarity.text_normalizer import Token, token_norms, tokenize


@dataclass
class MatchSegment:
    """Satu potongan teks yang cocok antara dokumen utama dan satu sumber."""
    sub_word_start: int
    sub_word_end: int      # inklusif
    src_word_start: int
    src_word_end: int      # inklusif
    sub_char_start: int
    sub_char_end: int
    src_char_start: int
    src_char_end: int
    word_count: int
    fuzz_score: float
    sub_text: str
    src_text: str

    def to_dict(self) -> dict:
        return {
            "sub_word_start": self.sub_word_start,
            "sub_word_end": self.sub_word_end,
            "src_word_start": self.src_word_start,
            "src_word_end": self.src_word_end,
            "sub_char_start": self.sub_char_start,
            "sub_char_end": self.sub_char_end,
            "src_char_start": self.src_char_start,
            "src_char_end": self.src_char_end,
            "word_count": self.word_count,
            "fuzz_score": round(self.fuzz_score, 1),
            "sub_text": self.sub_text,
            "src_text": self.src_text,
        }


@dataclass
class SourceResult:
    document_id: int
    title: str
    document_type: str
    similarity: float          # kontribusi sumber terhadap dokumen utama (%)
    tfidf_cosine: float        # metrik pendukung
    jaccard: float
    matched_words: int
    segments: list[MatchSegment] = field(default_factory=list)


@dataclass
class EngineResult:
    overall_similarity: float
    total_words: int
    matched_words: int
    source_count: int
    match_count: int
    processing_seconds: float
    sources: list[SourceResult]
    # interval karakter (start, end eksklusif) pada teks asli untuk highlight
    highlight_intervals: list[tuple[int, int]]
    settings: dict


class SimilarityEngine:
    def __init__(self, settings: dict):
        self.k = settings["shingle_size"]
        self.min_match_words = settings["min_match_words"]
        self.merge_gap = settings["merge_gap_words"]
        self.fuzz_threshold = settings["fuzz_threshold"]
        sensitivity = settings.get("sensitivity", "medium")
        thresholds = settings["candidate_thresholds"]
        self.candidate_threshold = thresholds.get(sensitivity, thresholds["medium"])
        self.settings_snapshot = {
            "shingle_size": self.k,
            "min_match_words": self.min_match_words,
            "merge_gap_words": self.merge_gap,
            "fuzz_threshold": self.fuzz_threshold,
            "sensitivity": sensitivity,
            "candidate_threshold": self.candidate_threshold,
        }

    def check(self, text: str, sources: list[dict]) -> EngineResult:
        """Bandingkan teks dokumen utama dengan daftar sumber.

        `sources`: dict berisi id, title, document_type, text.
        """
        start_time = time.monotonic()

        sub_tokens = tokenize(text)
        sub_words = token_norms(sub_tokens)
        total_words = len(sub_words)
        sub_shingles = build_shingles(sub_words, self.k)
        sub_shingle_set = set(sub_shingles)

        source_results: list[SourceResult] = []
        global_matched: set[int] = set()

        for source in sources:
            result = self._check_source(
                text, sub_tokens, sub_words, sub_shingles, sub_shingle_set, source
            )
            if result is None:
                continue
            source_results.append(result)
            for seg in result.segments:
                global_matched.update(
                    range(seg.sub_word_start, seg.sub_word_end + 1)
                )

        source_results.sort(key=lambda s: s.similarity, reverse=True)

        matched_words = len(global_matched)
        overall = (matched_words / total_words * 100.0) if total_words else 0.0
        match_count = sum(len(s.segments) for s in source_results)

        highlight_intervals = [
            (sub_tokens[a].start, sub_tokens[b].end)
            for a, b in match_merger.positions_to_intervals(global_matched)
        ]

        return EngineResult(
            overall_similarity=round(overall, 2),
            total_words=total_words,
            matched_words=matched_words,
            source_count=len(source_results),
            match_count=match_count,
            processing_seconds=round(time.monotonic() - start_time, 3),
            sources=source_results,
            highlight_intervals=highlight_intervals,
            settings=self.settings_snapshot,
        )

    def _check_source(
        self,
        sub_text: str,
        sub_tokens: list[Token],
        sub_words: list[str],
        sub_shingles: list[tuple],
        sub_shingle_set: set,
        source: dict,
    ) -> SourceResult | None:
        src_text = source["text"] or ""
        src_tokens = tokenize(src_text)
        src_words = token_norms(src_tokens)
        src_shingles = build_shingles(src_words, self.k)
        src_shingle_set = set(src_shingles)

        if not sub_shingle_set or not src_shingle_set:
            return None

        # Tahap kandidat: Jaccard (dengan containment untuk dokumen yang
        # panjangnya sangat berbeda).
        jac = jaccard_similarity(sub_shingle_set, src_shingle_set)
        cont = containment(sub_shingle_set, src_shingle_set)
        if max(jac, cont) < self.candidate_threshold:
            return None

        # Metrik pendukung: TF-IDF cosine similarity.
        tfidf_cos = _tfidf_cosine(" ".join(sub_words), " ".join(src_words))

        # Alignment shingle yang sama → run kata berurutan.
        src_index: dict[tuple, list[int]] = defaultdict(list)
        for j, sh in enumerate(src_shingles):
            src_index[sh].append(j)
        pairs = [
            (i, j)
            for i, sh in enumerate(sub_shingles)
            if sh in src_index
            for j in src_index[sh]
        ]
        if not pairs:
            return None

        runs = match_merger.pairs_to_runs(pairs, self.k)
        runs = match_merger.merge_adjacent_runs(runs, self.merge_gap)
        runs = [r for r in runs if r.word_count >= self.min_match_words]
        runs = match_merger.remove_overlapping_runs(runs)

        segments = []
        for run in runs:
            seg = self._verify_run(run, sub_text, sub_tokens, src_text, src_tokens)
            if seg is not None:
                segments.append(seg)

        if not segments:
            return None

        matched_positions: set[int] = set()
        for seg in segments:
            matched_positions.update(range(seg.sub_word_start, seg.sub_word_end + 1))
        matched_words = len(matched_positions)
        similarity = matched_words / len(sub_words) * 100.0 if sub_words else 0.0

        return SourceResult(
            document_id=source["id"],
            title=source["title"],
            document_type=source.get("document_type", "lainnya"),
            similarity=round(similarity, 2),
            tfidf_cosine=round(tfidf_cos, 4),
            jaccard=round(jac, 4),
            matched_words=matched_words,
            segments=segments,
        )

    def _verify_run(
        self,
        run: match_merger.ShingleRun,
        sub_text: str,
        sub_tokens: list[Token],
        src_text: str,
        src_tokens: list[Token],
    ) -> MatchSegment | None:
        """Verifikasi run dengan RapidFuzz pada potongan teks sebenarnya."""
        sub_start_tok = sub_tokens[run.sub_start]
        sub_end_tok = sub_tokens[run.sub_end]
        src_start_tok = src_tokens[run.src_start]
        src_end_tok = src_tokens[run.src_end]

        sub_slice = sub_text[sub_start_tok.start : sub_end_tok.end]
        src_slice = src_text[src_start_tok.start : src_end_tok.end]

        score = fuzz.ratio(sub_slice.casefold(), src_slice.casefold())
        if score < self.fuzz_threshold:
            return None

        return MatchSegment(
            sub_word_start=run.sub_start,
            sub_word_end=run.sub_end,
            src_word_start=run.src_start,
            src_word_end=run.src_end,
            sub_char_start=sub_start_tok.start,
            sub_char_end=sub_end_tok.end,
            src_char_start=src_start_tok.start,
            src_char_end=src_end_tok.end,
            word_count=run.word_count,
            fuzz_score=score,
            sub_text=sub_slice,
            src_text=src_slice,
        )


def _tfidf_cosine(text_a: str, text_b: str) -> float:
    if not text_a.strip() or not text_b.strip():
        return 0.0
    try:
        vectorizer = TfidfVectorizer()
        matrix = vectorizer.fit_transform([text_a, text_b])
    except ValueError:
        return 0.0
    return float(cosine_similarity(matrix[0], matrix[1])[0][0])
