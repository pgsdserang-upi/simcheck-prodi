"""Normalisasi Unicode dan tokenisasi kata dengan posisi karakter.

Teks asli tetap dipertahankan; posisi (start, end) setiap token mengacu ke
teks asli sehingga bagian yang cocok dapat diberi highlight.
"""
import re
import unicodedata
from dataclasses import dataclass

_WORD_RE = re.compile(r"\w+", re.UNICODE)


@dataclass(frozen=True)
class Token:
    norm: str   # bentuk ternormalisasi untuk perbandingan
    start: int  # offset karakter pada teks asli
    end: int    # offset karakter akhir (eksklusif) pada teks asli


def normalize_word(word: str) -> str:
    """Normalisasi Unicode NFKC + casefold untuk perbandingan."""
    return unicodedata.normalize("NFKC", word).casefold()


def clean_whitespace(text: str) -> str:
    """Rapikan spasi berlebih (untuk teks perbandingan, bukan tampilan)."""
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> list[Token]:
    """Tokenisasi kata pada teks asli, dengan posisi karakter asli."""
    tokens = []
    for m in _WORD_RE.finditer(text):
        norm = normalize_word(m.group())
        if norm:
            tokens.append(Token(norm=norm, start=m.start(), end=m.end()))
    return tokens


def token_norms(tokens: list[Token]) -> list[str]:
    return [t.norm for t in tokens]
