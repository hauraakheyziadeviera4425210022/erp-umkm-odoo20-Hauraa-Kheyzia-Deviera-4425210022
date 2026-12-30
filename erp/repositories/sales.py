"""Repository pesanan penjualan (header dan baris)."""

from __future__ import annotations

from ..db import next_number
from ..validation import ValidationError, require_choice, require_id, require_quantity
from . import partner as partner_repo
from . import product as product_repo

SOURCES = ("website", "manual")


def _normalise_items(conn, items, source: str) -> list[tuple[int, float, int]]:
    if not items:
        raise ValidationError("Pesanan tidak boleh kosong.")
    hasil, terlihat = [], set()
    for product_id, quantity in items:
        pid = require_id(product_id, "Produk")
        produk = product_repo.get(conn, pid)
        if produk is None or not produk["is_active"]:
            raise ValidationError(f"Produk ID {pid} tidak ditemukan.")
        if source == "website" and not produk["website_published"]:
            raise ValidationError(f"{produk['name']} belum tayang di Website.")
        if pid in terlihat:
            raise ValidationError(f"Produk {produk['name']} muncul lebih dari sekali dalam pesanan.")
        terlihat.add(pid)
        qty = require_quantity(quantity, f"Jumlah {produk['name']}", produk["uom_rounding"])
        hasil.append((pid, qty, produk["sale_price"]))
    return hasil


def create(conn, partner_id: int, items, source: str = "website") -> int:
    partner_repo.require_role(conn, partner_id, "customer")
    sumber = require_choice(source, "Sumber pesanan", SOURCES)
    baris = _normalise_items(conn, items, sumber)

    nomor = next_number(conn, "sale")
    cur = conn.execute(
        "INSERT INTO sale_order (number, partner_id, source) VALUES (?, ?, ?)",
        (nomor, partner_id, sumber),
    )
    order_id = cur.lastrowid
    for pid, qty, harga in baris:
        conn.execute(
            "INSERT INTO sale_order_line (order_id, product_id, quantity, unit_price) "
            "VALUES (?, ?, ?, ?)",
            (order_id, pid, qty, harga),
        )
    return order_id


def get(conn, order_id: int) -> dict | None:
    row = conn.execute(
        "SELECT o.*, p.name AS partner_name, "
        "COALESCE((SELECT SUM(subtotal) FROM sale_order_line WHERE order_id = o.id), 0) AS total "
        "FROM sale_order o JOIN partner p ON p.id = o.partner_id WHERE o.id = ?",
        (require_id(order_id, "Pesanan"),),
    ).fetchone()
    if row is None:
        return None
    data = dict(row)
    data["lines"] = [
        dict(r) for r in conn.execute(
            "SELECT l.*, pr.name AS product_name FROM sale_order_line l "
            "JOIN product pr ON pr.id = l.product_id WHERE l.order_id = ? ORDER BY l.id",
            (order_id,),
        )
    ]
    return data


def list_orders(conn, state: str | None = None) -> list[dict]:
    sql = (
        "SELECT o.*, p.name AS partner_name, "
        "COALESCE((SELECT SUM(subtotal) FROM sale_order_line WHERE order_id = o.id), 0) AS total "
        "FROM sale_order o JOIN partner p ON p.id = o.partner_id"
    )
    params: list = []
    if state is not None:
        sql += " WHERE o.state = ?"
        params.append(state)
    sql += " ORDER BY o.id"
    return [dict(r) for r in conn.execute(sql, params)]
