from datetime import datetime, timezone

from app.extensions import db

DOC_TYPES = {
    "skripsi": "Skripsi",
    "artikel": "Artikel",
    "tugas": "Tugas Mahasiswa",
    "laporan_penelitian": "Laporan Penelitian",
    "lainnya": "Dokumen Lain",
}

INDEX_PENDING = "pending"
INDEX_INDEXED = "indexed"
INDEX_FAILED = "failed"

INDEX_LABELS = {
    INDEX_PENDING: "Menunggu",
    INDEX_INDEXED: "Terindeks",
    INDEX_FAILED: "Gagal",
}


class RepositoryDocument(db.Model):
    __tablename__ = "repository_documents"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    author = db.Column(db.String(255), nullable=False)
    document_type = db.Column(db.String(30), nullable=False, default="lainnya")
    year = db.Column(db.Integer, nullable=True)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False, unique=True)
    file_path = db.Column(db.String(500), nullable=False)
    text_hash = db.Column(db.String(64), nullable=True, unique=True, index=True)
    extracted_text = db.Column(db.Text, nullable=True)
    word_count = db.Column(db.Integer, nullable=False, default=0)
    index_status = db.Column(db.String(20), nullable=False, default=INDEX_PENDING)
    source_submission_id = db.Column(
        db.Integer, db.ForeignKey("submissions.id"), nullable=True
    )
    approved_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )
    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    source_submission = db.relationship("Submission", foreign_keys=[source_submission_id])
    approver = db.relationship("User", foreign_keys=[approved_by])

    @property
    def type_label(self) -> str:
        return DOC_TYPES.get(self.document_type, self.document_type)

    @property
    def index_label(self) -> str:
        return INDEX_LABELS.get(self.index_status, self.index_status)

    def __repr__(self) -> str:
        return f"<RepositoryDocument {self.id} '{self.title}'>"
