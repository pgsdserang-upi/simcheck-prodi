import datetime

from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired
from wtforms import IntegerField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional

from app.models.repository_document import DOC_TYPES


class RepositoryUploadForm(FlaskForm):
    title = StringField(
        "Judul",
        validators=[DataRequired(message="Judul wajib diisi."), Length(max=255)],
    )
    author = StringField(
        "Penulis",
        validators=[DataRequired(message="Nama penulis wajib diisi."), Length(max=255)],
    )
    document_type = SelectField(
        "Jenis Dokumen",
        choices=[(k, v) for k, v in DOC_TYPES.items()],
        validators=[DataRequired()],
    )
    year = IntegerField(
        "Tahun",
        validators=[
            Optional(),
            NumberRange(min=1950, max=datetime.date.today().year + 1,
                        message="Tahun tidak valid."),
        ],
    )
    document = FileField(
        "File Dokumen (PDF, DOCX, atau TXT)",
        validators=[FileRequired(message="Pilih file dokumen.")],
    )
    submit = SubmitField("Unggah ke Repository")


class SubmissionStatusForm(FlaskForm):
    admin_note = TextAreaField(
        "Catatan Admin", validators=[Optional(), Length(max=2000)]
    )
