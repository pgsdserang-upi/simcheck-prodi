from app.models import User
from tests.conftest import create_user


def _set_admin_env(monkeypatch, password="password-admin-kuat"):
    monkeypatch.setenv("ADMIN_NAME", "Admin Audit")
    monkeypatch.setenv("ADMIN_EMAIL", "admin-audit@contoh.ac.id")
    monkeypatch.setenv("ADMIN_PASSWORD", password)


def test_create_admin_aman_diulang(app, db, monkeypatch):
    _set_admin_env(monkeypatch)
    runner = app.test_cli_runner()

    first = runner.invoke(args=["create-admin"])
    assert first.exit_code == 0

    admin = User.query.filter_by(email="admin-audit@contoh.ac.id").one()
    original_name = admin.name
    original_password_hash = admin.password_hash

    monkeypatch.setenv("ADMIN_NAME", "Nama Tidak Boleh Menimpa")
    monkeypatch.setenv("ADMIN_PASSWORD", "GantiPasswordIni123")
    second = runner.invoke(args=["create-admin"])

    assert second.exit_code == 0
    assert "Tidak ada perubahan" in second.output
    assert User.query.filter_by(role="admin").count() == 1
    assert admin.name == original_name
    assert admin.password_hash == original_password_hash


def test_create_admin_menolak_password_placeholder(app, db, monkeypatch):
    _set_admin_env(monkeypatch, password="GantiPasswordIni123")

    result = app.test_cli_runner().invoke(args=["create-admin"])

    assert result.exit_code == 1
    assert "ADMIN_PASSWORD placeholder" in result.output
    assert User.query.filter_by(role="admin").count() == 0


def test_create_admin_tidak_mengubah_akun_non_admin(app, db, monkeypatch):
    user = create_user(
        db,
        email="admin-audit@contoh.ac.id",
        password="password-mahasiswa",
    )
    original_password_hash = user.password_hash
    _set_admin_env(monkeypatch)

    result = app.test_cli_runner().invoke(args=["create-admin"])

    assert result.exit_code == 1
    assert "akun non-admin" in result.output
    assert user.role == "student"
    assert user.password_hash == original_password_hash
