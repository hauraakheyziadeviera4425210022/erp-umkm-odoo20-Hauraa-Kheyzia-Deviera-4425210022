"""Repository pesanan pembelian (header dan baris)."""

from __future__ import annotations

from ..db import next_number
from ..validation import ValidationError, require_id, require_quantity
from . import partner as partner_repo
from . import product as product_repo


def _normalise_items(conn, items) -> list[tuple[int, float, int]]:
    if not items:
        raise ValidationError("Purchase Order tidak boleh kosong.")
    hasil, terlihat = [], set()
    for product_id, quantity in items:
        pid = require_id(product_id, "Produk")
        produk = product_repo.get(conn, pid)
        if produk is None or not produk["is_active"]:
            raise ValidationError(f"Produk ID {pid} tidak ditemukan.")
        if pid in terlihat:
            raise ValidationError(f"Produk {produk['name']} muncul lebih dari sekali dalam pembelian.")
        terlihat.add(pid)
        qty = require_quantity(quantity, f"Jumlah {produk['name']}", produk["uom_rounding"])
        hasil.append((pid, qty, produk["purchase_price"]))
    return hasil


def create(conn, vendor_id: int, items) -> int:
    partner_repo.require_role(conn, vendor_id, "vendor")
    baris = _normalise_items(conn, items)

    nomor = next_number(conn, "purchase")
    cur = conn.execute(
        "INSERT INTO purchase_order (number, vendor_id) VALUES (?, ?)",
        (nomor, vendor_id),
    )
    order_id = cur.lastrowid
    for pid, qty, harga in baris:
        conn.execute(
            "INSERT INTO purchase_order_line (order_id, product_id, quantity, unit_price) "
            "VALUES (?, ?, ?, ?)",
            (order_id, pid, qty, harga),
        )
    return order_id


def get(conn, order_id: int) -> dict | None:
    row = conn.execute(
        "SELECT o.*, p.name AS vendor_name, "
        "COALESCE((SELECT SUM(subtotal) FROM purchase_order_line WHERE order_id = o.id), 0) AS total "
        "FROM purchase_order o JOIN partner p ON p.id = o.vendor_id WHERE o.id = ?",
        (require_id(order_id, "Pembelian"),),
    ).fetchone()
    if row is None:
        return None
    data = dict(row)
    data["lines"] = [
        dict(r) for r in conn.execute(
            "SELECT l.*, pr.name AS product_name FROM purchase_order_line l "
            "JOIN product pr ON pr.id = l.product_id WHERE l.order_id = ? ORDER BY l.id",
            (order_id,),
        )
    ]
    return data


def list_orders(conn, state: str | None = None) -> list[dict]:
    sql = (
        "SELECT o.*, p.name AS vendor_name, "
        "COALESCE((SELECT SUM(subtotal) FROM purchase_order_line WHERE order_id = o.id), 0) AS total "
        "FROM purchase_order o JOIN partner p ON p.id = o.vendor_id"
    )
    params: list = []
    if state is not None:
        sql += " WHERE o.state = ?"
        params.append(state)
    sql += " ORDER BY o.id"
    return [dict(r) for r in conn.execute(sql, params)]
