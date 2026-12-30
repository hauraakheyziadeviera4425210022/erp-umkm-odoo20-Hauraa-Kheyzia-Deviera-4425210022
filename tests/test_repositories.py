"""Tes lapisan database, repository, dan validasi (Tahap 2.2)."""

import tempfile
import unittest
from pathlib import Path

from erp import db
from erp.repositories import partner, product, purchase, sales, stock
from erp.validation import ValidationError


class RepositoryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.conn = db.connect(Path(self.tmp.name) / "test.sqlite")
        db.migrate(self.conn)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()

    def test_seed_tersedia(self):
        self.assertEqual(8, len(product.list_by_type(self.conn, "finished")))
        self.assertEqual(23, len(product.list_by_type(self.conn)))
        self.assertEqual(10.0, stock.on_hand(self.conn, 8))
        self.assertEqual(50.0, stock.on_hand(self.conn, 3))

    def test_partner_validasi(self):
        pid = partner.create(self.conn, "  Bu  Rina ", "customer", phone="0812")
        self.assertEqual("Bu Rina", partner.get(self.conn, pid)["name"])
        with self.assertRaises(ValidationError):
            partner.create(self.conn, "   ", "customer")
        with self.assertRaises(ValidationError):
            partner.create(self.conn, "Toko X", "reseller")
        with self.assertRaises(ValidationError):
            partner.create(self.conn, "bu rina", "customer")
        with self.assertRaises(ValidationError):
            partner.require_role(self.conn, 2, "customer")

    def test_produk_validasi(self):
        pid = product.create(self.conn, "Puding Cokelat", 3, "finished", 4, 15000, 8000)
        self.assertEqual(15000, product.get(self.conn, pid)["sale_price"])
        with self.assertRaises(ValidationError):
            product.create(self.conn, "Tanpa Harga", 3, "finished", 4, -1, 0)
        with self.assertRaises(ValidationError):
            product.create(self.conn, "Tanpa Satuan", 3, "finished", 99, 1000, 0)
        with self.assertRaises(ValidationError):
            product.create(self.conn, "Tipe Salah", 3, "bundle", 4, 1000, 0)

    def test_pesanan_draft(self):
        with db.transaction(self.conn):
            oid = sales.create(self.conn, 1, [(8, 1), (6, 2)])
        data = sales.get(self.conn, oid)
        self.assertEqual("SO1", data["number"])
        self.assertEqual("draft", data["state"])
        self.assertEqual(110000, data["total"])
        self.assertEqual(2, len(data["lines"]))

    def test_pesanan_menolak_produk_ganda(self):
        with self.assertRaises(ValidationError):
            with db.transaction(self.conn):
                sales.create(self.conn, 1, [(8, 1), (8, 1)])
        self.assertEqual([], sales.list_orders(self.conn))

    def test_pesanan_menolak_produk_tidak_tayang_dan_partner_salah(self):
        with self.assertRaises(ValidationError):
            with db.transaction(self.conn):
                sales.create(self.conn, 1, [(101, 100)])
        with self.assertRaises(ValidationError):
            with db.transaction(self.conn):
                sales.create(self.conn, 2, [(8, 1)])
        self.assertEqual([], sales.list_orders(self.conn))

    def test_jumlah_pecahan_ditolak(self):
        with self.assertRaises(ValidationError):
            with db.transaction(self.conn):
                sales.create(self.conn, 1, [(8, 1.5)])

    def test_stok_dari_buku_besar(self):
        gudang = stock.location_by_name(self.conn, "Gudang")
        pelanggan = stock.location_by_name(self.conn, "Pelanggan")
        with db.transaction(self.conn):
            stock.add_move(self.conn, "SO1", 8, gudang["id"], pelanggan["id"], 4)
        self.assertEqual(6.0, stock.on_hand(self.conn, 8))
        with self.assertRaises(ValidationError):
            with db.transaction(self.conn):
                stock.add_move(self.conn, "SO2", 8, gudang["id"], pelanggan["id"], 999)
        self.assertEqual(6.0, stock.on_hand(self.conn, 8))

    def test_transaksi_gagal_tidak_menyisakan_data(self):
        with self.assertRaises(RuntimeError):
            with db.transaction(self.conn):
                sales.create(self.conn, 1, [(8, 1)])
                raise RuntimeError("gagal setelah menyimpan")
        self.assertEqual([], sales.list_orders(self.conn))
        with db.transaction(self.conn):
            oid = sales.create(self.conn, 1, [(8, 1)])
        self.assertEqual("SO1", sales.get(self.conn, oid)["number"])

    def test_pembelian_rfq(self):
        with db.transaction(self.conn):
            poid = purchase.create(self.conn, 2, [(101, 5000)])
        data = purchase.get(self.conn, poid)
        self.assertEqual("PO1", data["number"])
        self.assertEqual("rfq", data["state"])
        self.assertEqual(5000 * 15, data["total"])
        with self.assertRaises(ValidationError):
            with db.transaction(self.conn):
                purchase.create(self.conn, 1, [(101, 100)])


if __name__ == "__main__":
    unittest.main()
