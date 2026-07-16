"""Abstraksi penyimpanan file lokal.

Route aplikasi hanya berbicara dengan antarmuka ini sehingga pada tahap
berikutnya backend dapat diganti (mis. Supabase Storage) tanpa mengubah route.
"""
import secrets
from pathlib import Path

from flask import current_app

CATEGORY_SUBMISSIONS = "submissions"
CATEGORY_REPOSITORY = "repository"
CATEGORY_REPORTS = "reports"

_VALID_CATEGORIES = {CATEGORY_SUBMISSIONS, CATEGORY_REPOSITORY, CATEGORY_REPORTS}


class StorageError(Exception):
    """Kesalahan operasi penyimpanan."""


class LocalStorage:
    """Penyimpanan file di sistem berkas lokal di bawah UPLOAD_ROOT."""

    def __init__(self, root: str):
        self.root = Path(root).resolve()

    def _category_dir(self, category: str) -> Path:
        if category not in _VALID_CATEGORIES:
            raise StorageError(f"Kategori penyimpanan tidak dikenal: {category}")
        directory = self.root / category
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def _safe_path(self, category: str, stored_filename: str) -> Path:
        """Bangun path aman; tolak upaya path traversal."""
        directory = self._category_dir(category)
        path = (directory / stored_filename).resolve()
        if path.parent != directory:
            raise StorageError("Nama file tidak valid.")
        return path

    @staticmethod
    def generate_filename(extension: str) -> str:
        """Nama file acak dan aman; nama asli hanya dicatat di database."""
        ext = extension.lower().lstrip(".")
        if not ext.isalnum():
            raise StorageError("Ekstensi file tidak valid.")
        return f"{secrets.token_hex(16)}.{ext}"

    def save_bytes(self, data: bytes, category: str, extension: str) -> str:
        """Simpan bytes, kembalikan stored_filename."""
        stored_filename = self.generate_filename(extension)
        path = self._safe_path(category, stored_filename)
        path.write_bytes(data)
        return stored_filename

    def read_bytes(self, category: str, stored_filename: str) -> bytes:
        path = self._safe_path(category, stored_filename)
        if not path.is_file():
            raise StorageError("File tidak ditemukan.")
        return path.read_bytes()

    def path(self, category: str, stored_filename: str) -> str:
        """Path absolut untuk pembacaan internal (mis. ekstraksi teks)."""
        return str(self._safe_path(category, stored_filename))

    def exists(self, category: str, stored_filename: str) -> bool:
        return self._safe_path(category, stored_filename).is_file()

    def delete(self, category: str, stored_filename: str) -> None:
        path = self._safe_path(category, stored_filename)
        if path.is_file():
            path.unlink()


def get_storage() -> LocalStorage:
    return LocalStorage(current_app.config["UPLOAD_ROOT"])
