import io

from app.models import Submission
from tests.conftest import (
    login,
    make_docx_bytes,
    make_pdf_bytes,
    make_scanned_pdf_bytes,
    sample_text,
    upload_submission,
)


def _post_file(client, data: bytes, filename: str, title="Uji"):
    return client.post(
        "/mahasiswa/unggah",
        data={"title": title, "document": (io.BytesIO(data), filename)},
        content_type="multipart/form-data",
        follow_redirects=True,
    )


def test_unggah_txt_berhasil(client, student):
    login(client, student.email)
    resp = upload_submission(client, sample_text(120))
    assert "berhasil diperiksa".encode() in resp.data
    submission = Submission.query.first()
    assert submission.status == "completed"
    assert submission.file_type == "txt"
    assert submission.stored_filename != submission.original_filename


def test_unggah_docx_berhasil(client, student):
    login(client, student.email)
    resp = _post_file(client, make_docx_bytes(sample_text(120)), "karya.docx")
    assert "berhasil diperiksa".encode() in resp.data


def test_unggah_pdf_teks_berhasil(client, student):
    login(client, student.email)
    resp = _post_file(client, make_pdf_bytes(sample_text(120)), "karya.pdf")
    assert "berhasil diperiksa".encode() in resp.data


def test_pdf_scan_ditolak_dengan_pesan_ocr(client, student):
    login(client, student.email)
    resp = _post_file(client, make_scanned_pdf_bytes(), "scan.pdf")
    assert "OCR belum tersedia".encode() in resp.data
    assert Submission.query.first().status == "failed"


def test_ekstensi_terlarang_ditolak(client, student):
    login(client, student.email)
    for filename in ["virus.exe", "arsip.zip", "script.js", "makro.docm"]:
        resp = _post_file(client, b"data apapun", filename)
        assert "Format file tidak didukung".encode() in resp.data
    assert Submission.query.count() == 0


def test_pdf_palsu_ditolak(client, student):
    login(client, student.email)
    resp = _post_file(client, b"MZ\x90\x00 bukan pdf", "palsu.pdf")
    assert "bukan PDF yang valid".encode() in resp.data


def test_docx_palsu_zip_biasa_ditolak(client, student):
    login(client, student.email)
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("data.txt", "bukan docx")
    resp = _post_file(client, buf.getvalue(), "palsu.docx")
    assert "bukan DOCX yang valid".encode() in resp.data


def test_txt_biner_ditolak(client, student):
    login(client, student.email)
    resp = _post_file(client, b"halo\x00dunia", "biner.txt")
    assert "bukan teks biasa yang valid".encode() in resp.data


def test_file_kosong_ditolak(client, student):
    login(client, student.email)
    resp = _post_file(client, b"", "kosong.txt")
    assert "File kosong".encode() in resp.data


def test_dokumen_terlalu_pendek_gagal(client, student):
    login(client, student.email)
    resp = upload_submission(client, "hanya lima kata saja ini")
    assert "terlalu pendek".encode() in resp.data
    assert Submission.query.first().status == "failed"
