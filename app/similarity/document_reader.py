"""Ekstraksi teks dari PDF, DOCX, dan TXT.

Isi file tidak pernah dieksekusi; hanya dibaca sebagai data.
"""
import fitz  # PyMuPDF
from docx import Document as DocxDocument

PESAN_PDF_SCAN = (
    "PDF ini tampaknya hasil scan tanpa lapisan teks. "
    "Fitur OCR belum tersedia, sehingga dokumen tidak dapat diperiksa."
)


class ExtractionError(Exception):
    """Kesalahan ekstraksi; pesannya aman ditampilkan ke pengguna."""


def extract_text(file_path: str, file_type: str) -> str:
    """Ekstrak teks dari file berdasarkan jenisnya (pdf/docx/txt)."""
    file_type = file_type.lower().lstrip(".")
    if file_type == "pdf":
        return _extract_pdf(file_path)
    if file_type == "docx":
        return _extract_docx(file_path)
    if file_type == "txt":
        return _extract_txt(file_path)
    raise ExtractionError("Jenis file tidak didukung.")


def _extract_pdf(file_path: str) -> str:
    try:
        doc = fitz.open(file_path)
    except Exception as exc:  # file rusak / bukan PDF
        raise ExtractionError("PDF tidak dapat dibuka atau rusak.") from exc

    try:
        if doc.needs_pass:
            raise ExtractionError("PDF terkunci dengan password.")
        pages = [page.get_text("text") for page in doc]
    finally:
        doc.close()

    text = "\n".join(pages)
    if not text.strip():
        # Tidak ada lapisan teks sama sekali: kemungkinan hasil scan.
        raise ExtractionError(PESAN_PDF_SCAN)
    return text


def _extract_docx(file_path: str) -> str:
    try:
        doc = DocxDocument(file_path)
    except Exception as exc:
        raise ExtractionError("DOCX tidak dapat dibuka atau rusak.") from exc

    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    parts.append(cell.text)
    text = "\n".join(parts)
    if not text.strip():
        raise ExtractionError("DOCX tidak berisi teks.")
    return text


def _extract_txt(file_path: str) -> str:
    with open(file_path, "rb") as fh:
        data = fh.read()
    if b"\x00" in data:
        raise ExtractionError("File TXT tidak valid (berisi data biner).")
    for encoding in ("utf-8", "cp1252", "latin-1"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ExtractionError("Encoding file TXT tidak dikenali.")
    if not text.strip():
        raise ExtractionError("File TXT kosong.")
    return text
