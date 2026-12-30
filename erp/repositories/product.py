"""Repository master produk, satuan, dan kategori."""

from __future__ import annotations

import sqlite3

from ..validation import (
    ValidationError,
    require_choice,
    require_id,
    require_money,
    require_text,
)

PRODUCT_TYPES = ("finished", "raw", "service")

_SELECT = """
SELECT p.*, u.name AS uom_name, u.rounding AS uom_rounding,
       c.name AS category_name
FROM product p
JOIN uom u ON u.id = p.uom_id
LEFT JOIN product_category c ON c.id = p.category_id
"""


def _require_uom(conn, uom_id: int) -> None:
    if conn.execute("SELECT 1 FROM uom WHERE id = ?", (require_id(uom_id, "Satuan"),)).fetchone() is None:
        raise ValidationError("Satuan tidak ditemukan.")


def _require_category(conn, category_id: int | None) -> None:
    if category_id is None:
        return
    if conn.execute("SELECT 1 FROM product_category WHERE id = ?", (require_id(category_id, "Kategori"),)).fetchone() is None:
        raise ValidationError("Kategori produk tidak ditemukan.")


def create(conn, name, category_id, product_type, uom_id,
           sale_price=0, purchase_price=0, website_published=1, track_lot=0) -> int:
    nama = require_text(name, "Nama produk")
    tipe = require_choice(product_type, "Tipe produk", PRODUCT_TYPES)
    _require_uom(conn, uom_id)
    _require_category(conn, category_id)
    harga_jual = require_money(sale_price, "Harga jual")
    harga_beli = require_money(purchase_price, "Harga beli")
    try:
        cur = conn.execute(
            "INSERT INTO product (name, category_id, product_type, uom_id, sale_price, "
            "purchase_price, website_published, track_lot) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (nama, category_id, tipe, uom_id, harga_jual, harga_beli,
             int(bool(website_published)), int(bool(track_lot))),
        )
    except sqlite3.IntegrityError as exc:
        raise ValidationError(f"Nama produk '{nama}' sudah dipakai.") from exc
    return cur.lastrowid


def get(conn, product_id: int) -> dict | None:
    row = conn.execute(_SELECT + " WHERE p.id = ?", (require_id(product_id, "Produk"),)).fetchone()
    return dict(row) if row else None


def list_by_type(conn, product_type: str | None = None, published_only: bool = False) -> list[dict]:
    syarat, params = ["p.is_active = 1"], []
    if product_type is not None:
        syarat.append("p.product_type = ?")
        params.append(require_choice(product_type, "Tipe produk", PRODUCT_TYPES))
    if published_only:
        syarat.append("p.website_published = 1")
    rows = conn.execute(_SELECT + " WHERE " + " AND ".join(syarat) + " ORDER BY p.name", params)
    return [dict(r) for r in rows]


def set_published(conn, product_id: int, published: bool) -> None:
    produk = get(conn, product_id)
    if produk is None:
        raise ValidationError("Produk tidak ditemukan.")
    conn.execute("UPDATE product SET website_published = ? WHERE id = ?",
                 (int(bool(published)), product_id))


def stock_on_hand(conn, product_id: int) -> float:
    row = conn.execute("SELECT qty_on_hand FROM product_stock WHERE product_id = ?",
                       (require_id(product_id, "Produk"),)).fetchone()
    if row is None:
        raise ValidationError("Produk tidak ditemukan.")
    return float(row["qty_on_hand"])
