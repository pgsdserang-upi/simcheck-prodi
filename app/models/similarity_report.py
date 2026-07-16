from datetime import datetime, timezone

from app.extensions import db


class SimilarityReport(db.Model):
    __tablename__ = "similarity_reports"

    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(
        db.Integer,
        db.ForeignKey("submissions.id"),
        nullable=False,
        unique=True,
        index=True,
    )
    overall_similarity = db.Column(db.Float, nullable=False, default=0.0)
    total_words = db.Column(db.Integer, nullable=False, default=0)
    matched_words = db.Column(db.Integer, nullable=False, default=0)
    source_count = db.Column(db.Integer, nullable=False, default=0)
    match_count = db.Column(db.Integer, nullable=False, default=0)
    processing_seconds = db.Column(db.Float, nullable=False, default=0.0)
    settings_json = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    submission = db.relationship("Submission", back_populates="report")
    source_matches = db.relationship(
        "SourceMatch",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="SourceMatch.source_similarity.desc()",
    )

    def __repr__(self) -> str:
        return f"<SimilarityReport {self.id} sub={self.submission_id} {self.overall_similarity:.1f}%>"
