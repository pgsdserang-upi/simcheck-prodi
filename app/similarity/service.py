"""Layanan pemrosesan submission: ekstraksi, pengecekan, penyimpanan laporan."""
import hashlib
import json
import logging

from flask import current_app

from app.extensions import db
from app.models import RepositoryDocument, SimilarityReport, SourceMatch, Submission
from app.models.repository_document import INDEX_INDEXED
from app.models.submission import STATUS_COMPLETED, STATUS_FAILED, STATUS_PROCESSING
from app.similarity.document_reader import ExtractionError, extract_text
from app.similarity.similarity_engine import EngineResult, SimilarityEngine
from app.similarity.text_normalizer import clean_whitespace
from app.storage import get_storage
from app.storage.local_storage import CATEGORY_REPORTS, CATEGORY_SUBMISSIONS

logger = logging.getLogger(__name__)


def hash_text(text: str) -> str:
    """SHA-256 teks setelah perapian spasi, untuk deteksi duplikat."""
    return hashlib.sha256(clean_whitespace(text).encode("utf-8")).hexdigest()


def process_submission(submission: Submission) -> None:
    """Jalankan pemeriksaan similarity untuk satu submission (sinkron).

    Status akhirnya completed atau failed; pesan error yang aman disimpan
    pada submission.error_message. Isi dokumen tidak dicatat ke log.
    """
    submission.status = STATUS_PROCESSING
    db.session.commit()

    storage = get_storage()
    settings = current_app.config["SIMILARITY"]

    try:
        file_path = storage.path(CATEGORY_SUBMISSIONS, submission.stored_filename)
        text = extract_text(file_path, submission.file_type)

        word_count = len(text.split())
        min_words = settings["min_document_words"]
        if word_count < min_words:
            raise ExtractionError(
                f"Dokumen terlalu pendek untuk diperiksa (minimal {min_words} kata)."
            )

        submission.text_hash = hash_text(text)

        repo_docs = (
            RepositoryDocument.query.filter(
                RepositoryDocument.index_status == INDEX_INDEXED,
                RepositoryDocument.extracted_text.isnot(None),
            ).all()
        )
        sources = [
            {
                "id": doc.id,
                "title": doc.title,
                "document_type": doc.document_type,
                "text": doc.extracted_text,
            }
            for doc in repo_docs
            # Jangan bandingkan submission dengan salinan repository yang
            # berasal dari submission itu sendiri.
            if doc.source_submission_id != submission.id
        ]

        engine = SimilarityEngine(settings)
        result = engine.check(text, sources)

        _save_report(submission, result, text)
        submission.status = STATUS_COMPLETED
        submission.error_message = None
        db.session.commit()
    except ExtractionError as exc:
        db.session.rollback()
        submission.status = STATUS_FAILED
        submission.error_message = str(exc)
        db.session.commit()
    except Exception:
        db.session.rollback()
        logger.exception(
            "Pemeriksaan submission %s gagal", submission.id
        )
        submission.status = STATUS_FAILED
        submission.error_message = "Terjadi kesalahan internal saat pemeriksaan."
        db.session.commit()


def _save_report(submission: Submission, result: EngineResult, text: str) -> None:
    # Laporan lama dihapus bila submission diperiksa ulang.
    old = SimilarityReport.query.filter_by(submission_id=submission.id).first()
    if old is not None:
        db.session.delete(old)
        db.session.flush()

    report = SimilarityReport(
        submission_id=submission.id,
        overall_similarity=result.overall_similarity,
        total_words=result.total_words,
        matched_words=result.matched_words,
        source_count=result.source_count,
        match_count=result.match_count,
        processing_seconds=result.processing_seconds,
        settings_json=json.dumps(result.settings),
    )
    db.session.add(report)
    db.session.flush()

    for source in result.sources:
        db.session.add(
            SourceMatch(
                report_id=report.id,
                repository_document_id=source.document_id,
                source_title=source.title,
                source_type=source.document_type,
                source_similarity=source.similarity,
                matched_words=source.matched_words,
                match_count=len(source.segments),
                matches_json=json.dumps(
                    {
                        "tfidf_cosine": source.tfidf_cosine,
                        "jaccard": source.jaccard,
                        "segments": [seg.to_dict() for seg in source.segments],
                    }
                ),
            )
        )

    # Salinan JSON laporan disimpan di uploads/reports (dapat diunduh
    # oleh pemilik dan admin).
    report_payload = {
        "submission_id": submission.id,
        "title": submission.title,
        "overall_similarity": result.overall_similarity,
        "total_words": result.total_words,
        "matched_words": result.matched_words,
        "source_count": result.source_count,
        "match_count": result.match_count,
        "processing_seconds": result.processing_seconds,
        "settings": result.settings,
        "highlight_intervals": result.highlight_intervals,
        "sources": [
            {
                "document_id": s.document_id,
                "title": s.title,
                "document_type": s.document_type,
                "similarity": s.similarity,
                "tfidf_cosine": s.tfidf_cosine,
                "jaccard": s.jaccard,
                "matched_words": s.matched_words,
                "segments": [seg.to_dict() for seg in s.segments],
            }
            for s in result.sources
        ],
    }
    storage = get_storage()
    report_filename = storage.save_bytes(
        json.dumps(report_payload, ensure_ascii=False, indent=1).encode("utf-8"),
        CATEGORY_REPORTS,
        "json",
    )
    report.settings_json = json.dumps(
        {**result.settings, "report_file": report_filename}
    )
