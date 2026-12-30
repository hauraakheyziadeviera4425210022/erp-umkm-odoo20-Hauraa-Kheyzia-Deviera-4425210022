"""
ERP UMKM NagihTaste - Simulasi Python
Acuan konsep: Odoo 20 Enterprise Edition
Modul: Website, Sales, Purchase, Inventory, Accounting.

CATATAN:
- Harga beli dan stok awal di bawah adalah DATA SIMULASI untuk tugas.
- Brownies diasumsikan dijual per box dengan harga Rp90.000; silakan ubah
  jika satuan sebenarnya berbeda.
- Program menggunakan penyimpanan in-memory, bukan database PostgreSQL.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List


@dataclass
class Partner:  # konsep res.partner
    id: int
    name: str
    partner_type: str  # Customer / Vendor / Both


@dataclass
class Product:  # konsep product.product
    id: int
    name: str
    category: str
    sale_price: int
    purchase_price: int
    stock_qty: int
    unit: str = "pcs"
    website_published: bool = True


@dataclass
class SaleOrderLine:
    id: int
    order_id: int
    product_id: int
    quantity: int
    unit_price: int

    @property
    def subtotal(self):
        return self.quantity * self.unit_price


@dataclass
class SaleOrder:  # konsep sale.order
    id: int
    partner_id: int
    source: str
    state: str = "Quotation"
    lines: List[SaleOrderLine] = field(default_factory=list)


@dataclass
class PurchaseOrderLine:
    id: int
    order_id: int
    product_id: int
    quantity: int
    unit_price: int

    @property
    def subtotal(self):
        return self.quantity * self.unit_price


@dataclass
class PurchaseOrder:  # konsep purchase.order
    id: int
    vendor_id: int
    state: str = "RFQ"
    lines: List[PurchaseOrderLine] = field(default_factory=list)


@dataclass
class StockPicking:  # konsep stock.picking / stock.move
    id: int
    origin: str
    picking_type: str  # IN / OUT
    product_id: int
    quantity: int
    state: str = "Done"


@dataclass
class AccountMove:  # konsep account.move
    id: int
    partner_id: int
    move_type: str  # Customer Invoice / Vendor Bill
    origin: str
    amount: int
    state: str = "Posted"
    payment_state: str = "Not Paid"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))


class NagihTasteERP:
    def __init__(self):
        self.partners: Dict[int, Partner] = {}
        self.products: Dict[int, Product] = {}
        self.sale_orders: Dict[int, SaleOrder] = {}
        self.purchase_orders: Dict[int, PurchaseOrder] = {}
        self.stock_pickings: Dict[int, StockPicking] = {}
        self.account_moves: Dict[int, AccountMove] = {}
        self.seq = {k: 1 for k in (
            "partner", "product", "sale", "sale_line",
            "purchase", "purchase_line", "picking", "move"
        )}

    def _id(self, key):
        result = self.seq[key]
        self.seq[key] += 1
        return result

    def add_partner(self, name, partner_type):
        if partner_type not in ("Customer", "Vendor", "Both"):
            raise ValueError("Tipe partner harus Customer, Vendor, atau Both.")
        pid = self._id("partner")
        self.partners[pid] = Partner(pid, name, partner_type)
        return pid

    def add_product(self, name, category, sale_price, purchase_price,
                    stock_qty, unit="pcs", website_published=True):
        if min(sale_price, purchase_price, stock_qty) < 0:
            raise ValueError("Harga dan stok tidak boleh negatif.")
        pid = self._id("product")
        self.products[pid] = Product(
            pid, name, category, sale_price, purchase_price,
            stock_qty, unit, website_published
        )
        return pid

    def website_catalog(self):
        return [p for p in self.products.values() if p.website_published]

    def create_sale_order(self, customer_id, items, source="Website"):
        customer = self.partners.get(customer_id)
        if not customer or customer.partner_type not in ("Customer", "Both"):
            raise ValueError("Customer tidak ditemukan atau tipe partner tidak sesuai.")
        if source not in ("Website", "Manual"):
            raise ValueError("Sumber pesanan harus Website atau Manual.")
        if not items:
            raise ValueError("Pesanan tidak boleh kosong.")

        oid = self._id("sale")
        order = SaleOrder(oid, customer_id, source)
        for product_id, qty in items:
            product = self.products.get(product_id)
            if not product:
                raise ValueError(f"Produk ID {product_id} tidak ditemukan.")
            if qty <= 0:
                raise ValueError("Jumlah pesanan harus lebih dari nol.")
            if source == "Website" and not product.website_published:
                raise ValueError(f"{product.name} belum tayang di Website.")
            order.lines.append(SaleOrderLine(
                self._id("sale_line"), oid, product_id, qty, product.sale_price
            ))
        self.sale_orders[oid] = order
        return oid

    def confirm_sale(self, order_id):
        order = self.sale_orders.get(order_id)
        if not order or order.state != "Quotation":
            raise ValueError("Quotation tidak ditemukan atau sudah diproses.")

        # Validasi semua item dahulu agar stok tidak berubah sebagian.
        for line in order.lines:
            product = self.products[line.product_id]
            if product.stock_qty < line.quantity:
                raise ValueError(
                    f"Stok {product.name} tidak cukup. "
                    f"Tersedia {product.stock_qty}, diminta {line.quantity}."
                )

        total = sum(line.subtotal for line in order.lines)
        for line in order.lines:
            product = self.products[line.product_id]
            product.stock_qty -= line.quantity
            pick_id = self._id("picking")
            self.stock_pickings[pick_id] = StockPicking(
                pick_id, f"SO{order_id}", "OUT", line.product_id, line.quantity
            )

        order.state = "Sales Order"
        move_id = self._id("move")
        self.account_moves[move_id] = AccountMove(
            move_id, order.partner_id, "Customer Invoice", f"SO{order_id}", total
        )
        return move_id

    def create_purchase_order(self, vendor_id, items):
        vendor = self.partners.get(vendor_id)
        if not vendor or vendor.partner_type not in ("Vendor", "Both"):
            raise ValueError("Vendor tidak ditemukan atau tipe partner tidak sesuai.")
        if not items:
            raise ValueError("Purchase Order tidak boleh kosong.")

        oid = self._id("purchase")
        order = PurchaseOrder(oid, vendor_id)
        for product_id, qty in items:
            product = self.products.get(product_id)
            if not product:
                raise ValueError(f"Produk ID {product_id} tidak ditemukan.")
            if qty <= 0:
                raise ValueError("Jumlah pembelian harus lebih dari nol.")
            order.lines.append(PurchaseOrderLine(
                self._id("purchase_line"), oid, product_id,
                qty, product.purchase_price
            ))
        self.purchase_orders[oid] = order
        return oid

    def receive_purchase(self, order_id):
        order = self.purchase_orders.get(order_id)
        if not order or order.state != "RFQ":
            raise ValueError("RFQ tidak ditemukan atau sudah diterima.")

        total = sum(line.subtotal for line in order.lines)
        for line in order.lines:
            self.products[line.product_id].stock_qty += line.quantity
            pick_id = self._id("picking")
            self.stock_pickings[pick_id] = StockPicking(
                pick_id, f"PO{order_id}", "IN", line.product_id, line.quantity
            )

        order.state = "Purchase Order Received"
        move_id = self._id("move")
        self.account_moves[move_id] = AccountMove(
            move_id, order.vendor_id, "Vendor Bill", f"PO{order_id}", total
        )
        return move_id

    def mark_paid(self, move_id):
        move = self.account_moves.get(move_id)
        if not move:
            raise ValueError("Dokumen akuntansi tidak ditemukan.")
        move.payment_state = "Paid"

    def accounting_summary(self):
        income = sum(m.amount for m in self.account_moves.values()
                     if m.move_type == "Customer Invoice" and m.state == "Posted")
        expense = sum(m.amount for m in self.account_moves.values()
                      if m.move_type == "Vendor Bill" and m.state == "Posted")
        return {
            "Total Customer Invoice": income,
            "Total Vendor Bill": expense,
            "Selisih sederhana (bukan laba bersih)": income - expense
        }

    def dashboard(self):
        print("\\n========== DASHBOARD NAGIHTASTE ==========")
        print(f"Jumlah produk       : {len(self.products)}")
        print(f"Jumlah partner      : {len(self.partners)}")
        print(f"Jumlah Sales Order  : {len(self.sale_orders)}")
        print(f"Jumlah Purchase     : {len(self.purchase_orders)}")
        print("\\nSTOK PRODUK")
        for p in self.products.values():
            print(f"- {p.name}: {p.stock_qty} {p.unit}")
        print("\\nRINGKASAN AKUNTANSI")
        for label, value in self.accounting_summary().items():
            print(f"- {label}: Rp{value:,.0f}")
        print("==========================================\\n")


def seed_nagih_taste(erp):
    """Data produk NagihTaste. Harga beli dan stok adalah asumsi simulasi."""
    products = [
        ("Spagheti Brulle", "Makanan", 20000, 12000, 20, "box"),
        ("VietnamRoll", "Camilan", 25000, 15000, 20, "pack"),
        ("Curry Puff", "Camilan", 5000, 2500, 50, "pcs"),
        ("Klapertart", "Dessert", 30000, 18000, 15, "cup"),
        ("Lasagna", "Makanan", 20000, 12000, 20, "box"),
        ("Ube Sago", "Dessert", 10000, 6000, 25, "cup"),
        ("Mango Sago", "Dessert", 10000, 6000, 25, "cup"),
        # Asumsi sementara: brownies Rp90.000 per box.
        ("Brownies", "Dessert", 90000, 55000, 10, "box"),
    ]
    product_ids = {}
    for name, category, sale, purchase, stock, unit in products:
        product_ids[name] = erp.add_product(
            name, category, sale, purchase, stock, unit, True
        )
    return product_ids


def demo():
    erp = NagihTasteERP()
    product_ids = seed_nagih_taste(erp)

    customer_id = erp.add_partner("Pelanggan NagihTaste", "Customer")
    vendor_id = erp.add_partner("Pemasok Bahan Baku NagihTaste", "Vendor")

    print("KATALOG WEBSITE NAGIHTASTE")
    for product in erp.website_catalog():
        print(f"- {product.name}: Rp{product.sale_price:,.0f} / {product.unit}")

    # Simulasi pembelian bahan/produk dari vendor: stok bertambah.
    po_id = erp.create_purchase_order(
        vendor_id, [(product_ids["Curry Puff"], 20)]
    )
    vendor_bill_id = erp.receive_purchase(po_id)
    print(f"\\nPO{po_id} diterima. Vendor Bill ID: {vendor_bill_id}")

    # Simulasi pesanan Website: stok berkurang dan invoice dibuat.
    so_id = erp.create_sale_order(
        customer_id,
        [(product_ids["Spagheti Brulle"], 2),
         (product_ids["Ube Sago"], 1)],
        source="Website"
    )
    invoice_id = erp.confirm_sale(so_id)
    print(f"SO{so_id} dikonfirmasi. Customer Invoice ID: {invoice_id}")

    erp.dashboard()


if __name__ == "__main__":
    demo()
