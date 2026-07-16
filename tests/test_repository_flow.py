"""Alur repository institusi dan pemeriksaan end-to-end."""
from app.models import RepositoryDocument, Submission
from tests.conftest import (
    login,
    sample_text,
    upload_repository_doc,
    upload_submission,
)


def test_admin_unggah_repository(client, admin):
    login(client, admin.email)
    resp = upload_repository_doc(client, sample_text(150), title="Artikel Metode")
    assert "berhasil diunggah dan terindeks".encode() in resp.data
    doc = RepositoryDocument.query.first()
    assert doc.index_status == "indexed"
    assert doc.word_count == 150
    assert doc.text_hash is not None


def test_repository_duplikat_ditolak(client, admin):
    login(client, admin.email)
    teks = sample_text(150)
    upload_repository_doc(client, teks, title="Asli")
    resp = upload_repository_doc(client, teks, title="Duplikat")
    assert "isi yang sama sudah ada".encode() in resp.data
    assert RepositoryDocument.query.count() == 1


def test_pemeriksaan_menemukan_kemiripan_dengan_repository(client, admin, student):
    teks_sumber = sample_text(200, seed="hidrologi")
    login(client, admin.email)
    upload_repository_doc(client, teks_sumber, title="Skripsi Terdahulu")
    client.post("/logout")

    login(client, student.email)
    resp = upload_submission(client, teks_sumber, title="Skripsi Baru")
    assert "berhasil diperiksa".encode() in resp.data

    submission = Submission.query.first()
    assert submission.status == "completed"
    report = submission.report
    assert report is not None
    assert report.overall_similarity == 100.0
    assert report.source_count == 1
    assert report.source_matches[0].source_title == "Skripsi Terdahulu"

    resp = client.get(f"/mahasiswa/hasil/{submission.id}")
    assert resp.status_code == 200
    assert "Overall Similarity".encode() in resp.data
    assert "Skripsi Terdahulu".encode() in resp.data
    assert b"<mark>" in resp.data
    assert "bukan keputusan otomatis mengenai".encode() in resp.data


def test_dokumen_berbeda_tidak_mirip(client, admin, student):
    login(client, admin.email)
    upload_repository_doc(
        client,
        "budidaya ikan lele memerlukan kolam terpal dengan sirkulasi air yang "
        "baik pakan pelet diberikan dua kali sehari pagi dan sore menjaga "
        "kualitas air tetap bersih agar panen melimpah setiap tiga bulan "
        "petani memanen ribuan ekor dari setiap kolam pembesaran ikan",
        title="Budidaya Lele",
    )
    client.post("/logout")

    login(client, student.email)
    upload_submission(
        client,
        "algoritma pemrograman dinamis menyelesaikan persoalan optimasi "
        "dengan membagi masalah menjadi submasalah yang saling beririsan "
        "kemudian menyimpan hasil perhitungan dalam tabel memoization "
        "sehingga kompleksitas waktu menurun drastis dibanding pendekatan "
        "rekursif murni tanpa penyimpanan hasil antara sama sekali",
        title="Makalah Algoritma",
    )
    report = Submission.query.first().report
    assert report.overall_similarity == 0.0
    assert report.source_count == 0


def test_alur_persetujuan_dan_tambah_ke_repository(client, admin, student):
    login(client, student.email)
    upload_submission(client, sample_text(180, seed="jaringan"), title="Skripsi Final")
    client.post("/logout")

    submission = Submission.query.first()
    login(client, admin.email)

    # Belum disetujui: penambahan ke repository harus ditolak.
    resp = client.post(
        f"/admin/submission/{submission.id}/tambah-repository",
        follow_redirects=True,
    )
    assert "Hanya submission berstatus Disetujui".encode() in resp.data
    assert RepositoryDocument.query.count() == 0

    # Beri catatan + setujui.
    resp = client.post(
        f"/admin/submission/{submission.id}/status",
        data={"action": "setujui", "admin_note": "Dokumen final layak."},
        follow_redirects=True,
    )
    assert "disetujui".encode() in resp.data.lower()
    assert Submission.query.first().status == "approved"
    assert Submission.query.first().admin_note == "Dokumen final layak."

    # Tambahkan ke repository institusi.
    resp = client.post(
        f"/admin/submission/{submission.id}/tambah-repository",
        follow_redirects=True,
    )
    assert "berhasil ditambahkan ke Repository Institusi".encode() in resp.data
    doc = RepositoryDocument.query.first()
    assert doc is not None
    assert doc.source_submission_id == submission.id
    assert doc.approved_by == admin.id
    assert doc.index_status == "indexed"

    # Penambahan kedua ditolak karena duplikat SHA-256.
    resp = client.post(
        f"/admin/submission/{submission.id}/tambah-repository",
        follow_redirects=True,
    )
    assert "isi yang sama sudah ada".encode() in resp.data
    assert RepositoryDocument.query.count() == 1


def test_status_revisi(client, admin, student):
    login(client, student.email)
    upload_submission(client, sample_text(120))
    client.post("/logout")

    login(client, admin.email)
    client.post(
        "/admin/submission/1/status",
        data={"action": "revisi", "admin_note": "Perbaiki bab dua."},
        follow_redirects=True,
    )
    submission = Submission.query.first()
    assert submission.status == "revision"
    assert submission.admin_note == "Perbaiki bab dua."


def test_hapus_dokumen_repository(client, admin):
    login(client, admin.email)
    upload_repository_doc(client, sample_text(150), title="Akan Dihapus")
    doc = RepositoryDocument.query.first()
    resp = client.post(
        f"/admin/repository/{doc.id}/hapus", follow_redirects=True
    )
    assert "dihapus".encode() in resp.data
    assert RepositoryDocument.query.count() == 0


def test_bangun_ulang_indeks(client, admin):
    login(client, admin.email)
    upload_repository_doc(client, sample_text(150))
    resp = client.post("/admin/repository/bangun-ulang", follow_redirects=True)
    assert "1 berhasil, 0 gagal".encode() in resp.data
    assert RepositoryDocument.query.first().index_status == "indexed"
