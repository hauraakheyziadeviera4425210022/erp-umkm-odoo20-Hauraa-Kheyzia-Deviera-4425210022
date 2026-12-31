"""Repository buku besar stok (stock_move) dan lokasi."""

from __future__ import annotations

import sqlite3

from ..validation import ValidationError, require_id, require_quantity, require_text


def locations(conn) -> list[dict]:
    rows = conn.execute("SELECT * FROM stock_location ORDER BY id")
    return [dict(r) for r in rows]


def location_by_name(conn, name: str) -> dict:
    row = conn.execute("SELECT * FROM stock_location WHERE name = ?",
                       (require_text(name, "Nama lokasi"),)).fetchone()
    if row is None:
        raise ValidationError(f"Lokasi '{name}' tidak ditemukan.")
    return dict(row)


def location_by_type(conn, location_type: str) -> dict:
    row = conn.execute("SELECT * FROM stock_location WHERE location_type = ? ORDER BY id LIMIT 1",
                       (require_text(location_type, "Tipe lokasi"),)).fetchone()
    if row is None:
        raise ValidationError(f"Lokasi bertipe '{location_type}' tidak ditemukan.")
    return dict(row)


def on_hand(conn, product_id: int) -> float:
    row = conn.execute("SELECT qty_on_hand FROM product_stock WHERE product_id = ?",
                       (require_id(product_id, "Produk"),)).fetchone()
    if row is None:
        raise ValidationError("Produk tidak ditemukan.")
    return float(row["qty_on_hand"])


def on_hand_all(conn) -> list[dict]:
    rows = conn.execute(
        "SELECT ps.product_id, ps.name, ps.qty_on_hand, u.name AS uom_name "
        "FROM product_stock ps "
        "JOIN product p ON p.id = ps.product_id "
        "JOIN uom u ON u.id = p.uom_id "
        "WHERE p.is_active = 1 ORDER BY ps.name"
    )
    return [dict(r) for r in rows]


def add_move(conn, reference, product_id, from_location_id, to_location_id,
             quantity, lot_id=None) -> int:
    ref = require_text(reference, "Referensi")
    pid = require_id(product_id, "Produk")
    asal = require_id(from_location_id, "Lokasi asal")
    tujuan = require_id(to_location_id, "Lokasi tujuan")
    if asal == tujuan:
        raise ValidationError("Lokasi asal dan tujuan tidak boleh sama.")
    qty = require_quantity(quantity, "Jumlah")
    try:
        cur = conn.execute(
            "INSERT INTO stock_move (reference, product_id, location_from_id, "
            "location_to_id, quantity, lot_id) VALUES (?, ?, ?, ?, ?, ?)",
            (ref, pid, asal, tujuan, qty, lot_id),
        )
    except sqlite3.IntegrityError as exc:
        if "stok tidak cukup" in str(exc):
            nama = conn.execute("SELECT name FROM product WHERE id = ?", (pid,)).fetchone()["name"]
            raise ValidationError(
                f"Stok {nama} tidak cukup: tersedia {on_hand(conn, pid):g}, diminta {qty:g}."
            ) from exc
        raise
    return cur.lastrowid


def history(conn, product_id: int, limit: int = 50) -> list[dict]:
    rows = conn.execute(
        "SELECT m.*, lf.name AS from_name, lt.name AS to_name "
        "FROM stock_move m "
        "JOIN stock_location lf ON lf.id = m.location_from_id "
        "JOIN stock_location lt ON lt.id = m.location_to_id "
        "WHERE m.product_id = ? ORDER BY m.id DESC LIMIT ?",
        (require_id(product_id, "Produk"), limit),
    )
    return [dict(r) for r in rows]


def create_lot(conn, product_id: int, lot_name: str, expiry_date: str | None = None) -> int:
    try:
        cur = conn.execute(
            "INSERT INTO stock_lot (product_id, lot_name, expiry_date) VALUES (?, ?, ?)",
            (require_id(product_id, "Produk"), require_text(lot_name, "Nomor batch"), expiry_date),
        )
    except sqlite3.IntegrityError as exc:
        raise ValidationError(f"Batch '{lot_name}' sudah ada untuk produk ini.") from exc
    return cur.lastrowid
