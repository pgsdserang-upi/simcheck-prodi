from app.models import User
from tests.conftest import login


DATA_DAFTAR = {
    "name": "Budi Santoso",
    "nim": "2101234567",
    "email": "budi@contoh.ac.id",
    "password": "rahasia123",
    "password2": "rahasia123",
}


def daftar(client, **override):
    data = {**DATA_DAFTAR, **override}
    return client.post("/daftar", data=data, follow_redirects=True)


def test_registrasi_dan_login(client, db):
    resp = daftar(client)
    assert resp.status_code == 200
    assert "Pendaftaran berhasil".encode() in resp.data

    user = User.query.filter_by(email="budi@contoh.ac.id").first()
    assert user is not None
    assert user.role == "student"
    assert user.password_hash != "rahasia123"  # tersimpan sebagai hash

    resp = login(client, "budi@contoh.ac.id")
    assert "Selamat datang".encode() in resp.data


def test_registrasi_email_ganda_ditolak(client, student):
    resp = daftar(client, nim="9999999999")
    assert "Email sudah terdaftar".encode() in resp.data


def test_registrasi_nim_ganda_ditolak(client, student):
    resp = daftar(client, email="lain@contoh.ac.id")
    assert "NIM sudah terdaftar".encode() in resp.data


def test_validasi_email_tidak_valid(client):
    resp = daftar(client, email="bukan-email")
    assert "Format email tidak valid".encode() in resp.data


def test_validasi_nim_bukan_angka(client):
    resp = daftar(client, nim="ABC123")
    assert "NIM harus berupa 6-20 digit angka".encode() in resp.data


def test_login_password_salah(client, student):
    resp = login(client, student.email, "salah12345")
    assert "Email atau password salah".encode() in resp.data


def test_pembatasan_percobaan_login(client, student):
    # TestingConfig: maksimal 3 percobaan gagal.
    for _ in range(3):
        login(client, student.email, "salah12345")
    resp = login(client, student.email, "rahasia123")
    assert "Terlalu banyak percobaan login".encode() in resp.data


def test_logout(client, student):
    login(client, student.email)
    resp = client.post("/logout", follow_redirects=True)
    assert "Anda telah logout".encode() in resp.data


def test_ubah_password(client, student):
    login(client, student.email)
    resp = client.post(
        "/ubah-password",
        data={
            "current_password": "rahasia123",
            "new_password": "barubanget99",
            "new_password2": "barubanget99",
        },
        follow_redirects=True,
    )
    assert "Password berhasil diubah".encode() in resp.data
    client.post("/logout")
    resp = login(client, student.email, "barubanget99")
    assert "Selamat datang".encode() in resp.data
