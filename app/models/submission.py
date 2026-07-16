from datetime import datetime, timezone

from app.extensions import db

STATUS_UPLOADED = "uploaded"
STATUS_PROCESSING = "processing"
STATUS_COMPLETED = "completed"
STATUS_FAILED = "failed"
STATUS_REVISION = "revision"
STATUS_APPROVED = "approved"

ALL_STATUSES = [
    STATUS_UPLOADED,
    STATUS_PROCESSING,
    STATUS_COMPLETED,
    STATUS_FAILED,
    STATUS_REVISION,
    STATUS_APPROVED,
]

STATUS_LABELS = {
    STATUS_UPLOADED: "Terunggah",
    STATUS_PROCESSING: "Diproses",
    STATUS_COMPLETED: "Selesai",
    STATUS_FAILED: "Gagal",
    STATUS_REVISION: "Revisi",
    STATUS_APPROVED: "Disetujui",
}


class Submission(db.Model):
    __tablename__ = "submissions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )
    title = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False, unique=True)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(10), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    text_hash = db.Column(db.String(64), nullable=True, index=True)
    status = db.Column(
        db.String(20), nullable=False, default=STATUS_UPLOADED, index=True
    )
    error_message = db.Column(db.String(500), nullable=True)
    admin_note = db.Column(db.Text, nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    user = db.relationship("User", back_populates="submissions")
    report = db.relationship(
        "SimilarityReport",
        back_populates="submission",
        uselist=False,
        cascade="all, delete-orphan",
    )

    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status)

    def __repr__(self) -> str:
        return f"<Submission {self.id} '{self.title}' {self.status}>"
