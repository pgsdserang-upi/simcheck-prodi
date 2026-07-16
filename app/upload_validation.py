"""Validasi berkas unggahan: ekstensi, ukuran, dan signature file."""
import io
import zipfile
from dataclasses import dataclass

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}


@dataclass
class ValidatedUpload:
    data: bytes
    extension: str
    original_filename: str
    size: int


class UploadValidationError(Exception):
    """Pesan aman untuk ditampilkan ke pengguna."""


def _extension_of(filename: str) -> str:
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[1].lower()


def _looks_like_pdf(data: bytes) -> bool:
    return data.lstrip()[:5] == b"%PDF-"


def _looks_like_docx(data: bytes) -> bool:
    if data[:4] != b"PK\x03\x04":
        return False
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            names = zf.namelist()
    except zipfile.BadZipFile:
        return False
    return "word/document.xml" in names or any(
        n.startswith("word/") for n in names
    )


def _looks_like_text(data: bytes) -> bool:
    if b"\x00" in data:
        return False
    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            data.decode(encoding)
            return True
        except UnicodeDecodeError:
            continue
    return False


def validate_upload(file_storage, max_size: int) -> ValidatedUpload:
    """Validasi FileStorage Werkzeug; kembalikan bytes yang sudah dibaca.

    Menolak executable, arsip ZIP biasa, script, dan format lain di luar
    PDF/DOCX/TXT. Isi file tidak pernah dieksekusi.
    """
    original = (file_storage.filename or "").strip()
    if not original:
        raise UploadValidationError("Tidak ada file yang dipilih.")

    ext = _extension_of(original)
    if ext not in ALLOWED_EXTENSIONS:
        raise UploadValidationError(
            "Format file tidak didukung. Gunakan PDF, DOCX, atau TXT."
        )

    data = file_storage.read()
    file_storage.close()

    if not data:
        raise UploadValidationError("File kosong.")
    if len(data) > max_size:
        raise UploadValidationError(
            f"Ukuran file melebihi batas {max_size // (1024 * 1024)} MB."
        )

    if ext == "pdf" and not _looks_like_pdf(data):
        raise UploadValidationError("File bukan PDF yang valid.")
    if ext == "docx" and not _looks_like_docx(data):
        raise UploadValidationError("File bukan DOCX yang valid.")
    if ext == "txt" and not _looks_like_text(data):
        raise UploadValidationError("File bukan teks biasa yang valid.")

    return ValidatedUpload(
        data=data, extension=ext, original_filename=original, size=len(data)
    )
