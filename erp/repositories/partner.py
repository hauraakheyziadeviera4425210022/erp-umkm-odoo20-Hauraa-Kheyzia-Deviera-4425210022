"""Repository master partner (pelanggan dan vendor)."""

from __future__ import annotations

import sqlite3

from ..validation import ValidationError, require_choice, require_id, require_text

PARTNER_TYPES = ("customer", "vendor", "both")


def create(conn, name, partner_type, phone=None, email=None, address=None) -> int:
    nama = require_text(name, "Nama partner")
    tipe = require_choice(partner_type, "Tipe partner", PARTNER_TYPES)
    try:
        cur = conn.execute(
            "INSERT INTO partner (name, partner_type, phone, email, address) "
            "VALUES (?, ?, ?, ?, ?)",
            (nama, tipe, phone, email, address),
        )
    except sqlite3.IntegrityError as exc:
        raise ValidationError(f"Nama partner '{nama}' sudah dipakai.") from exc
    return cur.lastrowid


def get(conn, partner_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM partner WHERE id = ?", (require_id(partner_id, "Partner"),)).fetchone()
    return dict(row) if row else None


def list_all(conn, partner_type: str | None = None) -> list[dict]:
    if partner_type is None:
        rows = conn.execute("SELECT * FROM partner WHERE is_active = 1 ORDER BY name")
    else:
        tipe = require_choice(partner_type, "Tipe partner", PARTNER_TYPES)
        rows = conn.execute(
            "SELECT * FROM partner WHERE is_active = 1 AND partner_type IN (?, 'both') ORDER BY name",
            (tipe,),
        )
    return [dict(r) for r in rows]


def require_role(conn, partner_id: int, role: str) -> dict:
    """Pastikan partner ada dan boleh dipakai sebagai customer/vendor."""
    data = get(conn, partner_id)
    if data is None:
        raise ValidationError("Partner tidak ditemukan.")
    if not data["is_active"]:
        raise ValidationError(f"Partner '{data['name']}' tidak aktif.")
    if role not in (data["partner_type"], "both"):
        raise ValidationError(f"Partner '{data['name']}' bukan {role}.")
    return data
