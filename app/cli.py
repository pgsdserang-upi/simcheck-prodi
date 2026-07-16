"""Perintah CLI Flask untuk inisialisasi database dan admin pertama."""
import os

import click
from flask import Flask

from app.extensions import db
from app.models import User
from app.models.user import ROLE_ADMIN

EXAMPLE_ADMIN_PASSWORD = "GantiPasswordIni123"


def register_cli(app: Flask) -> None:
    @app.cli.command("init-db")
    def init_db():
        """Buat seluruh tabel database (untuk pengembangan lokal)."""
        db.create_all()
        click.echo("Database siap.")

    @app.cli.command("create-admin")
    def create_admin():
        """Buat admin pertama dari ADMIN_NAME/ADMIN_EMAIL/ADMIN_PASSWORD di .env."""
        name = os.environ.get("ADMIN_NAME", "").strip()
        email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD", "")

        if not email:
            click.echo(
                "Gagal: isi ADMIN_EMAIL di file .env."
            )
            raise SystemExit(1)

        existing = User.query.filter_by(email=email).first()
        if existing is not None:
            if existing.role != ROLE_ADMIN:
                click.echo(
                    f"Gagal: email {email} sudah digunakan akun non-admin."
                )
                raise SystemExit(1)
            click.echo(f"Admin dengan email {email} sudah ada. Tidak ada perubahan.")
            return

        if not name or not password:
            click.echo(
                "Gagal: isi ADMIN_NAME dan ADMIN_PASSWORD di file .env."
            )
            raise SystemExit(1)
        if len(password) < 8:
            click.echo("Gagal: ADMIN_PASSWORD minimal 8 karakter.")
            raise SystemExit(1)
        if password == EXAMPLE_ADMIN_PASSWORD:
            click.echo(
                "Gagal: ganti ADMIN_PASSWORD placeholder di file .env "
                "sebelum membuat admin."
            )
            raise SystemExit(1)

        admin = User(name=name, email=email, nim=None, role=ROLE_ADMIN)
        admin.set_password(password)
        db.session.add(admin)
        db.session.commit()
        click.echo(f"Admin '{name}' <{email}> berhasil dibuat.")
