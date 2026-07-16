"""Penggabungan match berdekatan dan penghapusan match tumpang tindih."""
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class ShingleRun:
    """Deretan shingle berurutan yang cocok pada satu diagonal alignment.

    Posisi kata memakai indeks token; rentang kata bersifat inklusif.
    """
    sub_start: int  # indeks kata awal pada dokumen utama
    sub_end: int    # indeks kata akhir (inklusif) pada dokumen utama
    src_start: int  # indeks kata awal pada dokumen sumber
    src_end: int    # indeks kata akhir (inklusif) pada dokumen sumber

    @property
    def word_count(self) -> int:
        return self.sub_end - self.sub_start + 1

    @property
    def diagonal(self) -> int:
        return self.sub_start - self.src_start


def pairs_to_runs(pairs: list[tuple[int, int]], shingle_size: int) -> list[ShingleRun]:
    """Ubah pasangan posisi shingle (i dok utama, j sumber) menjadi run.

    Shingle berurutan pada diagonal yang sama (i-j konstan) membentuk satu
    run; run yang mencakup L shingle berarti L + k - 1 kata berurutan.
    """
    by_diagonal: dict[int, list[int]] = {}
    for i, j in pairs:
        by_diagonal.setdefault(i - j, []).append(i)

    runs = []
    for d, positions in by_diagonal.items():
        positions = sorted(set(positions))
        run_start = prev = positions[0]
        for i in positions[1:]:
            if i == prev + 1:
                prev = i
                continue
            runs.append(_make_run(run_start, prev, d, shingle_size))
            run_start = prev = i
        runs.append(_make_run(run_start, prev, d, shingle_size))
    return runs


def _make_run(i_start: int, i_end: int, diagonal: int, k: int) -> ShingleRun:
    return ShingleRun(
        sub_start=i_start,
        sub_end=i_end + k - 1,
        src_start=i_start - diagonal,
        src_end=i_end - diagonal + k - 1,
    )


def merge_adjacent_runs(runs: list[ShingleRun], max_gap: int) -> list[ShingleRun]:
    """Gabungkan run pada diagonal yang sama bila jaraknya <= max_gap kata."""
    by_diagonal: dict[int, list[ShingleRun]] = {}
    for run in runs:
        by_diagonal.setdefault(run.diagonal, []).append(run)

    merged: list[ShingleRun] = []
    for diag_runs in by_diagonal.values():
        diag_runs.sort(key=lambda r: r.sub_start)
        current = diag_runs[0]
        for run in diag_runs[1:]:
            if run.sub_start - current.sub_end - 1 <= max_gap:
                current = replace(
                    current,
                    sub_end=max(current.sub_end, run.sub_end),
                    src_end=max(current.src_end, run.src_end),
                )
            else:
                merged.append(current)
                current = run
        merged.append(current)
    return merged


def remove_overlapping_runs(runs: list[ShingleRun]) -> list[ShingleRun]:
    """Buang run yang sebagian besar tumpang tindih dengan run lebih panjang.

    Run diurutkan dari yang terpanjang; run berikutnya dipertahankan hanya
    bila kurang dari setengah katanya sudah tercakup run yang dipertahankan.
    """
    kept: list[ShingleRun] = []
    covered: set[int] = set()
    for run in sorted(runs, key=lambda r: r.word_count, reverse=True):
        positions = set(range(run.sub_start, run.sub_end + 1))
        overlap = len(positions & covered)
        if overlap * 2 < run.word_count:
            kept.append(run)
            covered |= positions
    kept.sort(key=lambda r: r.sub_start)
    return kept


def positions_to_intervals(positions: set[int]) -> list[tuple[int, int]]:
    """Kelompokkan indeks kata menjadi interval inklusif yang berurutan."""
    if not positions:
        return []
    ordered = sorted(positions)
    intervals = []
    start = prev = ordered[0]
    for p in ordered[1:]:
        if p == prev + 1:
            prev = p
            continue
        intervals.append((start, prev))
        start = prev = p
    intervals.append((start, prev))
    return intervals
