import io

import fitz
import pytest
from docx import Document as DocxDocument

from app import create_app
from app.extensions import db as _db
from app.models import User


@pytest.fixture()
def app(tmp_path):
    # Bersihkan state rate-limit login antar test.
    from app.auth import routes as auth_routes

    auth_routes._failed_logins.clear()

    app = create_app("testing")
    app.config["UPLOAD_ROOT"] = str(tmp_path / "uploads")
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def db(app):
    return _db


# ---------------------------------------------------------------- pengguna

def create_user(
    db,
    name="Budi Santoso",
    nim="2101234567",
    email="budi@contoh.ac.id",
    password="rahasia123",
    role="student",
):
    user = User(name=name, nim=nim, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture()
def student(db):
    return create_user(db)


@pytest.fixture()
def other_student(db):
    return create_user(
        db, name="Siti Aminah", nim="2109876543", email="siti@contoh.ac.id"
    )


@pytest.fixture()
def admin(db):
    return create_user(
        db, name="Admin Prodi", nim=None, email="admin@contoh.ac.id", role="admin"
    )


def login(client, email, password="rahasia123"):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


# ------------------------------------------------------- pembuat dokumen uji

def make_txt_bytes(text: str) -> bytes:
    return text.encode("utf-8")


def make_docx_bytes(text: str) -> bytes:
    doc = DocxDocument()
    for para in text.split("\n"):
        doc.add_paragraph(para)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def make_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    rect = fitz.Rect(36, 36, page.rect.width - 36, page.rect.height - 36)
    page.insert_textbox(rect, text, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data


def make_scanned_pdf_bytes() -> bytes:
    """PDF satu halaman tanpa lapisan teks (meniru hasil scan)."""
    doc = fitz.open()
    page = doc.new_page()
    page.draw_rect(fitz.Rect(50, 50, 300, 300), color=(0, 0, 0), width=2)
    data = doc.tobytes()
    doc.close()
    return data


def sample_text(words: int = 120, seed: str = "metode") -> str:
    """Teks Bahasa Indonesia deterministik untuk pengujian."""
    base = (
        f"penelitian ini membahas {seed} analisis kemiripan dokumen pada "
        "program studi dengan pendekatan pemrosesan teks sederhana yang "
        "menggabungkan shingling kata jaccard tfidf dan verifikasi fuzzy "
        "untuk menghasilkan laporan similarity yang dapat ditinjau bersama "
    ).split()
    out = []
    i = 0
    while len(out) < words:
        out.append(base[i % len(base)] + (str(i // len(base)) if i >= len(base) else ""))
        i += 1
    return " ".join(out)


def upload_submission(client, text: str, title="Dokumen Uji", filename="dokumen.txt"):
    return client.post(
        "/mahasiswa/unggah",
        data={"title": title, "document": (io.BytesIO(make_txt_bytes(text)), filename)},
        content_type="multipart/form-data",
        follow_redirects=True,
    )


def upload_repository_doc(
    client,
    text: str,
    title="Sumber Uji",
    author="Penulis Uji",
    document_type="artikel",
    year="2024",
    filename="sumber.txt",
    data: bytes | None = None,
):
    payload = data if data is not None else make_txt_bytes(text)
    return client.post(
        "/admin/repository",
        data={
            "title": title,
            "author": author,
            "document_type": document_type,
            "year": year,
            "document": (io.BytesIO(payload), filename),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
