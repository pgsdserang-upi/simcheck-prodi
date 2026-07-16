"""Pembatasan akses route berdasarkan role, divalidasi di server."""
from tests.conftest import login, sample_text, upload_submission


def test_anonim_dialihkan_ke_login(client):
    for url in ["/mahasiswa/dashboard", "/admin/dashboard", "/mahasiswa/unggah"]:
        resp = client.get(url)
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]


def test_mahasiswa_tidak_bisa_akses_route_admin(client, student):
    login(client, student.email)
    for url in ["/admin/dashboard", "/admin/repository", "/admin/mahasiswa"]:
        assert client.get(url).status_code == 403


def test_admin_tidak_bisa_akses_route_mahasiswa(client, admin):
    login(client, admin.email)
    assert client.get("/mahasiswa/unggah").status_code == 403
    assert client.get("/mahasiswa/dashboard").status_code == 403


def test_mahasiswa_tidak_bisa_membuka_hasil_mahasiswa_lain(
    client, student, other_student
):
    login(client, student.email)
    upload_submission(client, sample_text(120))
    client.post("/logout")

    login(client, other_student.email)
    assert client.get("/mahasiswa/hasil/1").status_code == 403
    assert client.get("/mahasiswa/unduh/1").status_code == 403
    assert client.get("/mahasiswa/unduh-laporan/1").status_code == 403


def test_admin_dapat_melihat_laporan_seluruh_mahasiswa(client, student, admin):
    login(client, student.email)
    resp = upload_submission(client, sample_text(120), title="Skripsi Budi")
    assert "berhasil diperiksa".encode() in resp.data
    client.post("/logout")

    login(client, admin.email)
    resp = client.get("/admin/dashboard")
    assert resp.status_code == 200
    assert "Skripsi Budi".encode() in resp.data

    resp = client.get("/admin/submission/1")
    assert resp.status_code == 200
    assert "Overall Similarity".encode() in resp.data
