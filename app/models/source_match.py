from datetime import datetime, timezone

from app.extensions import db


class SourceMatch(db.Model):
    __tablename__ = "source_matches"

    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(
        db.Integer,
        db.ForeignKey("similarity_reports.id"),
        nullable=False,
        index=True,
    )
    repository_document_id = db.Column(
        db.Integer, db.ForeignKey("repository_documents.id"), nullable=True
    )
    source_title = db.Column(db.String(255), nullable=False)
    source_type = db.Column(db.String(30), nullable=False, default="lainnya")
    source_similarity = db.Column(db.Float, nullable=False, default=0.0)
    matched_words = db.Column(db.Integer, nullable=False, default=0)
    match_count = db.Column(db.Integer, nullable=False, default=0)
    matches_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    report = db.relationship("SimilarityReport", back_populates="source_matches")
    repository_document = db.relationship("RepositoryDocument")

    def __repr__(self) -> str:
        return f"<SourceMatch {self.id} '{self.source_title}' {self.source_similarity:.1f}%>"
