from app.similarity.match_merger import (
    ShingleRun,
    merge_adjacent_runs,
    pairs_to_runs,
    positions_to_intervals,
    remove_overlapping_runs,
)


def test_pairs_to_runs_satu_run():
    # Shingle 0..3 dokumen utama cocok dengan shingle 10..13 sumber (k=5)
    pairs = [(0, 10), (1, 11), (2, 12), (3, 13)]
    runs = pairs_to_runs(pairs, 5)
    assert len(runs) == 1
    run = runs[0]
    assert (run.sub_start, run.sub_end) == (0, 7)
    assert (run.src_start, run.src_end) == (10, 17)
    assert run.word_count == 8


def test_pairs_to_runs_terputus_jadi_dua_run():
    pairs = [(0, 10), (1, 11), (5, 15), (6, 16)]
    runs = pairs_to_runs(pairs, 5)
    assert len(runs) == 2


def test_merge_adjacent_runs_menggabung_dalam_gap():
    runs = [
        ShingleRun(sub_start=0, sub_end=9, src_start=0, src_end=9),
        ShingleRun(sub_start=13, sub_end=22, src_start=13, src_end=22),
    ]
    merged = merge_adjacent_runs(runs, max_gap=5)
    assert len(merged) == 1
    assert (merged[0].sub_start, merged[0].sub_end) == (0, 22)


def test_merge_adjacent_runs_tidak_menggabung_di_luar_gap():
    runs = [
        ShingleRun(sub_start=0, sub_end=9, src_start=0, src_end=9),
        ShingleRun(sub_start=30, sub_end=39, src_start=30, src_end=39),
    ]
    merged = merge_adjacent_runs(runs, max_gap=5)
    assert len(merged) == 2


def test_remove_overlapping_runs():
    besar = ShingleRun(sub_start=0, sub_end=19, src_start=0, src_end=19)
    tumpang = ShingleRun(sub_start=5, sub_end=14, src_start=100, src_end=109)
    terpisah = ShingleRun(sub_start=30, sub_end=39, src_start=50, src_end=59)
    kept = remove_overlapping_runs([tumpang, besar, terpisah])
    assert besar in kept
    assert terpisah in kept
    assert tumpang not in kept


def test_positions_to_intervals():
    assert positions_to_intervals({1, 2, 3, 7, 8, 12}) == [(1, 3), (7, 8), (12, 12)]
    assert positions_to_intervals(set()) == []
