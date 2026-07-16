import io

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from flask_login import current_user

from app.admin.forms import RepositoryUploadForm, SubmissionStatusForm
from app.extensions import db
from app.models import RepositoryDocument, SimilarityReport, Submission, User
from app.models.repository_document import (
    DOC_TYPES,
    INDEX_FAILED,
    INDEX_INDEXED,
)
from app.models.submission import (
    ALL_STATUSES,
    STATUS_APPROVED,
    STATUS_LABELS,
    STATUS_REVISION,
)
from app.permissions import admin_required
from app.report_view import build_report_context
from app.similarity.document_reader import ExtractionError, extract_text
from app.similarity.service import hash_text
from app.storage import get_storage
from app.storage.local_storage import (
    CATEGORY_REPOSITORY,
    CATEGORY_SUBMISSIONS,
    StorageError,
)
from app.student.routes import MIMETYPES
from app.upload_validation import UploadValidationError, validate_upload

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    sort = request.args.get("sort", "terbaru")

    query = (
        db.session.query(Submission, User, SimilarityReport)
        .join(User, Submission.user_id == User.id)
        .outerjoin(SimilarityReport, SimilarityReport.submission_id == Submission.id)
    )
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(User.name.ilike(like), User.nim.ilike(like)))
    if status in ALL_STATUSES:
        query = query.filter(Submission.status == status)

    if sort == "similarity_desc":
        query = query.order_by(db.desc(SimilarityReport.overall_similarity))
    elif sort == "similarity_asc":
        query = query.order_by(db.asc(SimilarityReport.overall_similarity))
    else:
        query = query.order_by(Submission.created_at.desc())

    rows = query.all()
    return render_template(
        "admin/dashboard.html",
        rows=rows,
        q=q,
        status=status,
        sort=sort,
        status_labels=STATUS_LABELS,
        all_statuses=ALL_STATUSES,
    )


@admin_bp.route("/mahasiswa")
@admin_required
def students():
    users = (
        User.query.filter_by(role="student").order_by(User.name.asc()).all()
    )
    return render_template("admin/students.html", users=users)


def _submission_or_404(submission_id: int) -> Submission:
    submission = db.session.get(Submission, submission_id)
    if submission is None:
        abort(404)
    return submission


@admin_bp.route("/submission/<int:submission_id>")
@admin_required
def submission_detail(submission_id: int):
    submission = _submission_or_404(submission_id)
    context = build_report_context(submission)
    context["status_form"] = SubmissionStatusForm(admin_note=submission.admin_note)
    context["already_in_repository"] = (
        RepositoryDocument.query.filter_by(source_submission_id=submission.id).first()
        is not None
    )
    return render_template("admin/submission_detail.html", **context)


@admin_bp.route("/submission/<int:submission_id>/unduh")
@admin_required
def submission_download(submission_id: int):
    submission = _submission_or_404(submission_id)
    storage = get_storage()
    try:
        data = storage.read_bytes(CATEGORY_SUBMISSIONS, submission.stored_filename)
    except StorageError:
        abort(404)
    return send_file(
        io.BytesIO(data),
        as_attachment=True,
        download_name=submission.original_filename,
        mimetype=MIMETYPES.get(submission.file_type, "application/octet-stream"),
    )


@admin_bp.route("/submission/<int:submission_id>/status", methods=["POST"])
@admin_required
def submission_status(submission_id: int):
    submission = _submission_or_404(submission_id)
    form = SubmissionStatusForm()
    action = request.form.get("action", "")
    if not form.validate_on_submit():
        flash("Formulir tidak valid.", "danger")
        return redirect(url_for("admin.submission_detail", submission_id=submission.id))

    if action == "revisi":
        submission.status = STATUS_REVISION
        flash("Status diubah menjadi Revisi.", "success")
    elif action == "setujui":
        submission.status = STATUS_APPROVED
        flash("Submission disetujui.", "success")
    elif action != "catatan":
        flash("Aksi tidak dikenal.", "danger")
        return redirect(url_for("admin.submission_detail", submission_id=submission.id))

    note = (form.admin_note.data or "").strip()
    submission.admin_note = note or None
    if action == "catatan":
        flash("Catatan disimpan.", "success")
    db.session.commit()
    return redirect(url_for("admin.submission_detail", submission_id=submission.id))


@admin_bp.route("/submission/<int:submission_id>/tambah-repository", methods=["POST"])
@admin_required
def add_submission_to_repository(submission_id: int):
    """Tambahkan dokumen final mahasiswa yang disetujui ke repository institusi."""
    submission = _submission_or_404(submission_id)

    if submission.status != STATUS_APPROVED:
        flash(
            "Hanya submission berstatus Disetujui yang dapat dimasukkan ke repository.",
            "danger",
        )
        return redirect(url_for("admin.submission_detail", submission_id=submission.id))

    storage = get_storage()
    try:
        source_path = storage.path(CATEGORY_SUBMISSIONS, submission.stored_filename)
        text = extract_text(source_path, submission.file_type)
    except (ExtractionError, StorageError) as exc:
        flash(f"Dokumen tidak dapat diekstrak: {exc}", "danger")
        return redirect(url_for("admin.submission_detail", submission_id=submission.id))

    text_hash = hash_text(text)
    duplicate = RepositoryDocument.query.filter_by(text_hash=text_hash).first()
    if duplicate is not None:
        flash(
            f"Dokumen dengan isi yang sama sudah ada di repository: '{duplicate.title}'.",
            "warning",
        )
        return redirect(url_for("admin.submission_detail", submission_id=submission.id))

    data = storage.read_bytes(CATEGORY_SUBMISSIONS, submission.stored_filename)
    stored_filename = storage.save_bytes(data, CATEGORY_REPOSITORY, submission.file_type)

    doc = RepositoryDocument(
        title=submission.title,
        author=submission.user.name,
        document_type="tugas",
        year=submission.created_at.year,
        original_filename=submission.original_filename,
        stored_filename=stored_filename,
        file_path=f"{CATEGORY_REPOSITORY}/{stored_filename}",
        text_hash=text_hash,
        extracted_text=text,
        word_count=len(text.split()),
        index_status=INDEX_INDEXED,
        source_submission_id=submission.id,
        approved_by=current_user.id,
    )
    db.session.add(doc)
    db.session.commit()
    flash("Dokumen final berhasil ditambahkan ke Repository Institusi.", "success")
    return redirect(url_for("admin.repository"))


@admin_bp.route("/repository", methods=["GET", "POST"])
@admin_required
def repository():
    form = RepositoryUploadForm()
    if form.validate_on_submit():
        try:
            validated = validate_upload(
                form.document.data, current_app.config["MAX_CONTENT_LENGTH"]
            )
        except UploadValidationError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("admin.repository"))

        storage = get_storage()
        stored_filename = storage.save_bytes(
            validated.data, CATEGORY_REPOSITORY, validated.extension
        )

        extracted_text = None
        text_hash = None
        word_count = 0
        index_status = INDEX_FAILED
        error = None
        try:
            path = storage.path(CATEGORY_REPOSITORY, stored_filename)
            extracted_text = extract_text(path, validated.extension)
            text_hash = hash_text(extracted_text)
            word_count = len(extracted_text.split())
            index_status = INDEX_INDEXED
        except ExtractionError as exc:
            error = str(exc)

        if text_hash is not None:
            duplicate = RepositoryDocument.query.filter_by(text_hash=text_hash).first()
            if duplicate is not None:
                storage.delete(CATEGORY_REPOSITORY, stored_filename)
                flash(
                    "Dokumen dengan isi yang sama sudah ada di repository: "
                    f"'{duplicate.title}'.",
                    "warning",
                )
                return redirect(url_for("admin.repository"))

        doc = RepositoryDocument(
            title=form.title.data.strip(),
            author=form.author.data.strip(),
            document_type=form.document_type.data,
            year=form.year.data,
            original_filename=validated.original_filename,
            stored_filename=stored_filename,
            file_path=f"{CATEGORY_REPOSITORY}/{stored_filename}",
            text_hash=text_hash,
            extracted_text=extracted_text,
            word_count=word_count,
            index_status=index_status,
        )
        db.session.add(doc)
        db.session.commit()

        if error:
            flash(f"Dokumen tersimpan tetapi ekstraksi gagal: {error}", "warning")
        else:
            flash("Dokumen repository berhasil diunggah dan terindeks.", "success")
        return redirect(url_for("admin.repository"))

    documents = RepositoryDocument.query.order_by(
        RepositoryDocument.created_at.desc()
    ).all()
    return render_template(
        "admin/repository.html",
        form=form,
        documents=documents,
        doc_types=DOC_TYPES,
    )


@admin_bp.route("/repository/<int:doc_id>/hapus", methods=["POST"])
@admin_required
def repository_delete(doc_id: int):
    doc = db.session.get(RepositoryDocument, doc_id)
    if doc is None:
        abort(404)
    storage = get_storage()
    storage.delete(CATEGORY_REPOSITORY, doc.stored_filename)
    db.session.delete(doc)
    db.session.commit()
    flash("Dokumen repository dihapus.", "success")
    return redirect(url_for("admin.repository"))


@admin_bp.route("/repository/bangun-ulang", methods=["POST"])
@admin_required
def repository_rebuild():
    """Ekstrak ulang seluruh dokumen repository dan perbarui indeks."""
    storage = get_storage()
    documents = RepositoryDocument.query.all()
    success = failed = 0
    seen_hashes: dict[str, int] = {}
    for doc in documents:
        try:
            path = storage.path(CATEGORY_REPOSITORY, doc.stored_filename)
            ext = doc.stored_filename.rsplit(".", 1)[-1]
            text = extract_text(path, ext)
            new_hash = hash_text(text)
            # text_hash unik; dokumen dengan isi sama tidak boleh terindeks dua kali.
            if new_hash in seen_hashes and seen_hashes[new_hash] != doc.id:
                doc.index_status = INDEX_FAILED
                failed += 1
                continue
            seen_hashes[new_hash] = doc.id
            doc.extracted_text = text
            doc.text_hash = new_hash
            doc.word_count = len(text.split())
            doc.index_status = INDEX_INDEXED
            success += 1
        except (ExtractionError, StorageError):
            doc.index_status = INDEX_FAILED
            failed += 1
    db.session.commit()
    flash(f"Indeks dibangun ulang: {success} berhasil, {failed} gagal.", "info")
    return redirect(url_for("admin.repository"))
