from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, Length


class UploadForm(FlaskForm):
    title = StringField(
        "Judul Dokumen",
        validators=[
            DataRequired(message="Judul wajib diisi."),
            Length(max=255, message="Judul maksimal 255 karakter."),
        ],
    )
    document = FileField(
        "File Dokumen (PDF, DOCX, atau TXT)",
        validators=[FileRequired(message="Pilih file dokumen.")],
    )
    submit = SubmitField("Unggah dan Periksa")
