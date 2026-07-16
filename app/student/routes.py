import io

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    send_file,
    url_for,
)
from flask_login import current_user

from app.extensions import db
from app.models import Submission
from app.permissions import student_required
from app.report_view import build_report_context, report_file_name
from app.similarity.service import process_submission
from app.storage import get_storage
from app.storage.local_storage import (
    CATEGORY_REPORTS,
    CATEGORY_SUBMISSIONS,
    StorageError,
)
from app.student.forms import UploadForm
from app.upload_validation import UploadValidationError, validate_upload

student_bp = Blueprint("student", __name__)

MIMETYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "txt": "text/plain",
}


def _own_submission_or_404(submission_id: int) -> Submission:
    submission = db.session.get(Submission, submission_id)
    if submission is None:
        abort(404)
    if submission.user_id != current_user.id:
        # Mahasiswa tidak boleh membuka data mahasiswa lain.
        abort(403)
    return submission


@student_bp.route("/dashboard")
@student_required
def dashboard():
    submissions = (
        Submission.query.filter_by(user_id=current_user.id)
        .order_by(Submission.created_at.desc())
        .all()
    )
    return render_template("student/dashboard.html", submissions=submissions)


@student_bp.route("/unggah", methods=["GET", "POST"])
@student_required
def upload():
    form = UploadForm()
    if form.validate_on_submit():
        try:
            validated = validate_upload(
                form.document.data, current_app.config["MAX_CONTENT_LENGTH"]
            )
        except UploadValidationError as exc:
            flash(str(exc), "danger")
            return render_template("student/upload.html", form=form)

        storage = get_storage()
        stored_filename = storage.save_bytes(
            validated.data, CATEGORY_SUBMISSIONS, validated.extension
        )
        submission = Submission(
            user_id=current_user.id,
            title=form.title.data.strip(),
            original_filename=validated.original_filename,
            stored_filename=stored_filename,
            file_path=f"{CATEGORY_SUBMISSIONS}/{stored_filename}",
            file_type=validated.extension,
            file_size=validated.size,
        )
        db.session.add(submission)
        db.session.commit()

        process_submission(submission)

        if submission.status == "failed":
            flash(
                f"Pemeriksaan gagal: {submission.error_message}",
                "danger",
            )
            return redirect(url_for("student.dashboard"))

        flash("Dokumen berhasil diperiksa.", "success")
        return redirect(url_for("student.result", submission_id=submission.id))
    return render_template("student/upload.html", form=form)


@student_bp.route("/hasil/<int:submission_id>")
@student_required
def result(submission_id: int):
    submission = _own_submission_or_404(submission_id)
    context = build_report_context(submission)
    return render_template("student/result.html", **context)


@student_bp.route("/unduh/<int:submission_id>")
@student_required
def download(submission_id: int):
    submission = _own_submission_or_404(submission_id)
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


@student_bp.route("/unduh-laporan/<int:submission_id>")
@student_required
def download_report(submission_id: int):
    submission = _own_submission_or_404(submission_id)
    filename = report_file_name(submission.report)
    if filename is None:
        abort(404)
    storage = get_storage()
    try:
        data = storage.read_bytes(CATEGORY_REPORTS, filename)
    except StorageError:
        abort(404)
    return send_file(
        io.BytesIO(data),
        as_attachment=True,
        download_name=f"laporan-similarity-{submission.id}.json",
        mimetype="application/json",
    )
