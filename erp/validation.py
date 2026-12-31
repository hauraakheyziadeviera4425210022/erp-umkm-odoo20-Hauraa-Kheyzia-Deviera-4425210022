"""Aturan validasi yang dipakai seluruh repository.

Semua fungsi mengembalikan nilai yang sudah bersih atau melempar ValidationError,
sehingga data salah tidak pernah sampai ke database.
"""

from __future__ import annotations

from typing import Iterable


class ValidationError(ValueError):
    """Data masukan tidak memenuhi aturan bisnis."""


def require_text(value, field: str, max_length: int = 120) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} wajib diisi.")
    text = " ".join(value.split())
    if len(text) > max_length:
        raise ValidationError(f"{field} maksimal {max_length} karakter.")
    return text


def require_money(value, field: str) -> int:
    """Uang dalam rupiah penuh (bilangan bulat)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{field} harus bilangan bulat rupiah.")
    if value < 0:
        raise ValidationError(f"{field} tidak boleh negatif.")
    return value


def require_quantity(value, field: str, rounding: float = 1.0) -> float:
    """Jumlah barang harus positif dan kelipatan satuan terkecil."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{field} harus angka.")
    if value <= 0:
        raise ValidationError(f"{field} harus lebih dari nol.")
    qty = round(float(value) / rounding) * rounding
    if abs(qty - float(value)) > 1e-9:
        raise ValidationError(f"{field} harus kelipatan {rounding:g}.")
    return round(qty, 6)


def require_choice(value, field: str, choices: Iterable[str]) -> str:
    pilihan = tuple(choices)
    if value not in pilihan:
        raise ValidationError(f"{field} harus salah satu dari: {', '.join(pilihan)}.")
    return value


def require_id(value, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValidationError(f"{field} tidak valid.")
    return value
