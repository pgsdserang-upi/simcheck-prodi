"""Penyusunan konteks tampilan laporan similarity (mahasiswa dan admin)."""
import json

from markupsafe import Markup, escape

from app.models import Submission
from app.similarity.document_reader import ExtractionError, extract_text
from app.storage import get_storage
from app.storage.local_storage import CATEGORY_SUBMISSIONS


def _merge_char_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not intervals:
        return []
    intervals = sorted(intervals)
    merged = [intervals[0]]
    for start, end in intervals[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def build_highlight_html(text: str, intervals: list[tuple[int, int]]) -> Markup:
    """Teks dokumen dengan bagian cocok dibungkus <mark>; seluruh isi di-escape."""
    parts: list[str] = []
    cursor = 0
    for start, end in _merge_char_intervals(intervals):
        start = max(0, min(start, len(text)))
        end = max(start, min(end, len(text)))
        parts.append(str(escape(text[cursor:start])))
        parts.append(f"<mark>{escape(text[start:end])}</mark>")
        cursor = end
    parts.append(str(escape(text[cursor:])))
    return Markup("".join(parts))


def build_report_context(submission: Submission) -> dict:
    """Kumpulkan data laporan untuk template hasil."""
    report = submission.report
    sources = []
    all_intervals: list[tuple[int, int]] = []

    if report is not None:
        for sm in report.source_matches:
            detail = json.loads(sm.matches_json) if sm.matches_json else {}
            segments = detail.get("segments", [])
            for seg in segments:
                all_intervals.append((seg["sub_char_start"], seg["sub_char_end"]))
            sources.append(
                {
                    "match": sm,
                    "tfidf_cosine": detail.get("tfidf_cosine"),
                    "jaccard": detail.get("jaccard"),
                    "segments": segments,
                }
            )

    highlight_html = None
    highlight_error = None
    try:
        storage = get_storage()
        path = storage.path(CATEGORY_SUBMISSIONS, submission.stored_filename)
        text = extract_text(path, submission.file_type)
        highlight_html = build_highlight_html(text, all_intervals)
    except (ExtractionError, Exception) as exc:
        highlight_error = (
            str(exc)
            if isinstance(exc, ExtractionError)
            else "Teks dokumen tidak dapat ditampilkan."
        )

    return {
        "submission": submission,
        "report": report,
        "sources": sources,
        "highlight_html": highlight_html,
        "highlight_error": highlight_error,
    }


def report_file_name(report) -> str | None:
    """Nama file JSON laporan di storage (tersimpan di settings_json)."""
    if report is None or not report.settings_json:
        return None
    try:
        return json.loads(report.settings_json).get("report_file")
    except (ValueError, TypeError):
        return None
