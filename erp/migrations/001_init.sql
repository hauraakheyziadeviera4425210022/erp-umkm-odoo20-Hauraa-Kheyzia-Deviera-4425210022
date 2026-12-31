-- 001_init.sql — skema dasar ERP NagihTaste (Tahap 2.1)
-- Stok disimpan sebagai buku besar (stock_move), bukan kolom stok yang bisa melenceng.
-- Uang disimpan INTEGER rupiah; jumlah barang REAL sesuai satuan.

CREATE TABLE partner (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    partner_type TEXT NOT NULL CHECK (partner_type IN ('customer', 'vendor', 'both')),
    phone TEXT,
    email TEXT,
    address TEXT,
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
) STRICT;
CREATE UNIQUE INDEX ux_partner_name ON partner (lower(name));

CREATE TABLE uom (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    rounding REAL NOT NULL DEFAULT 1 CHECK (rounding > 0)
) STRICT;

CREATE TABLE product_category (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
) STRICT;

CREATE TABLE product (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    category_id INTEGER REFERENCES product_category (id),
    product_type TEXT NOT NULL CHECK (product_type IN ('finished', 'raw', 'service')),
    uom_id INTEGER NOT NULL REFERENCES uom (id),
    sale_price INTEGER NOT NULL DEFAULT 0 CHECK (sale_price >= 0),
    purchase_price INTEGER NOT NULL DEFAULT 0 CHECK (purchase_price >= 0),
    website_published INTEGER NOT NULL DEFAULT 1 CHECK (website_published IN (0, 1)),
    track_lot INTEGER NOT NULL DEFAULT 0 CHECK (track_lot IN (0, 1)),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
) STRICT;
CREATE UNIQUE INDEX ux_product_name ON product (lower(name));
CREATE INDEX ix_product_type ON product (product_type);

-- Lokasi stok: internal = gudang, adjustment = saldo awal/koreksi.
CREATE TABLE stock_location (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    location_type TEXT NOT NULL CHECK (
        location_type IN ('internal', 'supplier', 'customer', 'production', 'scrap', 'adjustment')
    )
) STRICT;

CREATE TABLE stock_lot (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES product (id),
    lot_name TEXT NOT NULL,
    expiry_date TEXT,
    UNIQUE (product_id, lot_name)
) STRICT;

CREATE TABLE stock_move (
    id INTEGER PRIMARY KEY,
    reference TEXT NOT NULL,
    product_id INTEGER NOT NULL REFERENCES product (id),
    location_from_id INTEGER NOT NULL REFERENCES stock_location (id),
    location_to_id INTEGER NOT NULL REFERENCES stock_location (id),
    quantity REAL NOT NULL CHECK (quantity > 0),
    lot_id INTEGER REFERENCES stock_lot (id),
    move_date TEXT NOT NULL DEFAULT (datetime('now')),
    CHECK (location_from_id <> location_to_id)
) STRICT;
CREATE INDEX ix_stock_move_product ON stock_move (product_id);
CREATE INDEX ix_stock_move_reference ON stock_move (reference);

CREATE VIEW product_stock AS
SELECT p.id AS product_id,
       p.name AS name,
       COALESCE(SUM(
           CASE WHEN lt.location_type = 'internal' THEN m.quantity
                WHEN lf.location_type = 'internal' THEN -m.quantity
                ELSE 0 END), 0) AS qty_on_hand
FROM product p
LEFT JOIN stock_move m ON m.product_id = p.id
LEFT JOIN stock_location lt ON lt.id = m.location_to_id
LEFT JOIN stock_location lf ON lf.id = m.location_from_id
GROUP BY p.id, p.name;

-- Penjaga terakhir: database menolak gerakan yang membuat stok gudang negatif.
CREATE TRIGGER trg_stock_move_no_negative
BEFORE INSERT ON stock_move
WHEN (
    SELECT COALESCE(SUM(
        CASE WHEN lt.location_type = 'internal' THEN m.quantity
             WHEN lf.location_type = 'internal' THEN -m.quantity
             ELSE 0 END), 0)
    FROM stock_move m
    JOIN stock_location lt ON lt.id = m.location_to_id
    JOIN stock_location lf ON lf.id = m.location_from_id
    WHERE m.product_id = NEW.product_id
) + (
    CASE (SELECT location_type FROM stock_location WHERE id = NEW.location_to_id)
        WHEN 'internal' THEN NEW.quantity ELSE 0 END
) - (
    CASE (SELECT location_type FROM stock_location WHERE id = NEW.location_from_id)
        WHEN 'internal' THEN NEW.quantity ELSE 0 END
) < 0
BEGIN
    SELECT RAISE(ABORT, 'stok tidak cukup untuk produk ini');
END;

CREATE TABLE sale_order (
    id INTEGER PRIMARY KEY,
    number TEXT NOT NULL UNIQUE,
    partner_id INTEGER NOT NULL REFERENCES partner (id),
    source TEXT NOT NULL CHECK (source IN ('website', 'manual')),
    state TEXT NOT NULL DEFAULT 'draft'
        CHECK (state IN ('draft', 'confirmed', 'done', 'cancelled')),
    order_date TEXT NOT NULL DEFAULT (datetime('now')),
    confirmed_at TEXT
) STRICT;
CREATE INDEX ix_sale_order_partner ON sale_order (partner_id);
CREATE INDEX ix_sale_order_state ON sale_order (state);

CREATE TABLE sale_order_line (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES sale_order (id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES product (id),
    quantity REAL NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price >= 0),
    subtotal INTEGER GENERATED ALWAYS AS (CAST(round(quantity * unit_price) AS INTEGER)) VIRTUAL
) STRICT;
-- Satu produk hanya boleh satu baris per pesanan: mencegah stok terpotong dua kali.
CREATE UNIQUE INDEX ux_sale_line_product ON sale_order_line (order_id, product_id);

CREATE TABLE purchase_order (
    id INTEGER PRIMARY KEY,
    number TEXT NOT NULL UNIQUE,
    vendor_id INTEGER NOT NULL REFERENCES partner (id),
    state TEXT NOT NULL DEFAULT 'rfq'
        CHECK (state IN ('rfq', 'confirmed', 'received', 'cancelled')),
    order_date TEXT NOT NULL DEFAULT (datetime('now')),
    received_at TEXT
) STRICT;
CREATE INDEX ix_purchase_order_vendor ON purchase_order (vendor_id);

CREATE TABLE purchase_order_line (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES purchase_order (id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES product (id),
    quantity REAL NOT NULL CHECK (quantity > 0),
    unit_price INTEGER NOT NULL CHECK (unit_price >= 0),
    subtotal INTEGER GENERATED ALWAYS AS (CAST(round(quantity * unit_price) AS INTEGER)) VIRTUAL
) STRICT;
CREATE UNIQUE INDEX ux_purchase_line_product ON purchase_order_line (order_id, product_id);

CREATE TABLE account (
    id INTEGER PRIMARY KEY,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    account_type TEXT NOT NULL
        CHECK (account_type IN ('asset', 'liability', 'equity', 'revenue', 'expense'))
) STRICT;

CREATE TABLE account_move (
    id INTEGER PRIMARY KEY,
    number TEXT NOT NULL UNIQUE,
    partner_id INTEGER REFERENCES partner (id),
    move_type TEXT NOT NULL CHECK (
        move_type IN ('customer_invoice', 'vendor_bill', 'payment',
                      'stock_valuation', 'production')
    ),
    origin_type TEXT,
    origin_id INTEGER,
    state TEXT NOT NULL DEFAULT 'draft' CHECK (state IN ('draft', 'posted', 'cancelled')),
    payment_state TEXT NOT NULL DEFAULT 'unpaid'
        CHECK (payment_state IN ('unpaid', 'partial', 'paid')),
    move_date TEXT NOT NULL DEFAULT (datetime('now')),
    -- Konfirmasi ganda tidak boleh membuat dokumen dobel.
    UNIQUE (move_type, origin_type, origin_id)
) STRICT;
CREATE INDEX ix_account_move_partner ON account_move (partner_id);

CREATE TABLE account_move_line (
    id INTEGER PRIMARY KEY,
    move_id INTEGER NOT NULL REFERENCES account_move (id) ON DELETE CASCADE,
    account_id INTEGER NOT NULL REFERENCES account (id),
    partner_id INTEGER REFERENCES partner (id),
    product_id INTEGER REFERENCES product (id),
    debit INTEGER NOT NULL DEFAULT 0 CHECK (debit >= 0),
    credit INTEGER NOT NULL DEFAULT 0 CHECK (credit >= 0),
    CHECK (debit = 0 OR credit = 0)
) STRICT;
CREATE INDEX ix_account_move_line_move ON account_move_line (move_id);

CREATE TABLE bom (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES product (id),
    qty_produced REAL NOT NULL CHECK (qty_produced > 0),
    uom_id INTEGER NOT NULL REFERENCES uom (id),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
) STRICT;

CREATE TABLE bom_line (
    id INTEGER PRIMARY KEY,
    bom_id INTEGER NOT NULL REFERENCES bom (id) ON DELETE CASCADE,
    component_id INTEGER NOT NULL REFERENCES product (id),
    quantity REAL NOT NULL CHECK (quantity > 0),
    UNIQUE (bom_id, component_id)
) STRICT;

CREATE TABLE production_order (
    id INTEGER PRIMARY KEY,
    number TEXT NOT NULL UNIQUE,
    bom_id INTEGER NOT NULL REFERENCES bom (id),
    product_id INTEGER NOT NULL REFERENCES product (id),
    qty_planned REAL NOT NULL CHECK (qty_planned > 0),
    qty_produced REAL NOT NULL DEFAULT 0 CHECK (qty_produced >= 0),
    state TEXT NOT NULL DEFAULT 'draft'
        CHECK (state IN ('draft', 'confirmed', 'done', 'cancelled')),
    planned_date TEXT,
    done_at TEXT
) STRICT;

-- Penomoran dokumen berurutan tanpa lubang, diambil di dalam transaksi.
CREATE TABLE sequence (
    doc_type TEXT PRIMARY KEY,
    prefix TEXT NOT NULL,
    next_value INTEGER NOT NULL DEFAULT 1 CHECK (next_value > 0)
) STRICT;
