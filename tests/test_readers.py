import pytest

from app.similarity.document_reader import (
    PESAN_PDF_SCAN,
    ExtractionError,
    extract_text,
)
from tests.conftest import (
    make_docx_bytes,
    make_pdf_bytes,
    make_scanned_pdf_bytes,
    make_txt_bytes,
)

TEKS = (
    "Penelitian ini membahas metode analisis kemiripan teks "
    "pada dokumen akademik program studi."
)


def test_ekstraksi_txt(tmp_path):
    path = tmp_path / "doc.txt"
    path.write_bytes(make_txt_bytes(TEKS))
    assert extract_text(str(path), "txt").strip() == TEKS


def test_ekstraksi_txt_encoding_cp1252(tmp_path):
    path = tmp_path / "doc.txt"
    path.write_bytes("kemiripan “teks” dokumen".encode("cp1252"))
    hasil = extract_text(str(path), "txt")
    assert "kemiripan" in hasil


def test_ekstraksi_txt_kosong_ditolak(tmp_path):
    path = tmp_path / "kosong.txt"
    path.write_bytes(b"   \n  ")
    with pytest.raises(ExtractionError):
        extract_text(str(path), "txt")


def test_ekstraksi_docx(tmp_path):
    path = tmp_path / "doc.docx"
    path.write_bytes(make_docx_bytes(TEKS))
    assert TEKS in extract_text(str(path), "docx")


def test_ekstraksi_pdf_teks(tmp_path):
    path = tmp_path / "doc.pdf"
    path.write_bytes(make_pdf_bytes(TEKS))
    hasil = extract_text(str(path), "pdf")
    assert "kemiripan" in hasil
    assert "akademik" in hasil


def test_pdf_scan_tanpa_teks_ditolak(tmp_path):
    path = tmp_path / "scan.pdf"
    path.write_bytes(make_scanned_pdf_bytes())
    with pytest.raises(ExtractionError) as excinfo:
        extract_text(str(path), "pdf")
    assert str(excinfo.value) == PESAN_PDF_SCAN


def test_pdf_rusak_ditolak(tmp_path):
    path = tmp_path / "rusak.pdf"
    path.write_bytes(b"%PDF-1.4 bukan pdf sungguhan")
    with pytest.raises(ExtractionError):
        extract_text(str(path), "pdf")


def test_jenis_tidak_didukung(tmp_path):
    path = tmp_path / "doc.exe"
    path.write_bytes(b"MZ")
    with pytest.raises(ExtractionError):
        extract_text(str(path), "exe")
