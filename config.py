"""Konfigurasi aplikasi SimCheck Prodi."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "ganti-dengan-secret-key-acak")

    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + (BASE_DIR / "instance" / "simcheck.db").as_posix(),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Unggahan
    MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 20 MB
    UPLOAD_ROOT = str(BASE_DIR / "uploads")
    ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}

    # Session / cookie
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False  # aktifkan True saat deployment HTTPS

    # Pembatasan percobaan login
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_LOCKOUT_SECONDS = 15 * 60

    # Seluruh ambang mesin similarity dikumpulkan di sini,
    # tidak disebar di berbagai fungsi.
    SIMILARITY = {
        "shingle_size": 5,          # panjang word shingle
        "min_match_words": 8,       # minimal kata berurutan agar match valid
        "merge_gap_words": 12,      # jarak antar match yang masih digabung
        "fuzz_threshold": 80,       # skor minimal verifikasi RapidFuzz (0-100)
        "sensitivity": os.environ.get("SIMCHECK_SENSITIVITY", "medium"),
        # ambang Jaccard shingle untuk memilih kandidat sumber
        "candidate_thresholds": {
            "low": 0.08,
            "medium": 0.03,
            "high": 0.005,
        },
        "min_document_words": 30,   # dokumen lebih pendek dari ini ditolak
    }


class DevelopmentConfig(Config):
    DEBUG = True


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    LOGIN_MAX_ATTEMPTS = 3


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
