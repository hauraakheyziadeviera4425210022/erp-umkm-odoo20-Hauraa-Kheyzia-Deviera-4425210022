-- 002_seed.sql — data awal NagihTaste (Tahap 2.1)
-- Harga jual mengikuti data pemilik usaha. Harga beli, stok awal, dan resep
-- adalah asumsi simulasi untuk pengujian, bukan data operasional asli.

INSERT INTO uom (id, name, rounding) VALUES
    (1, 'pcs', 1),
    (2, 'box', 1),
    (3, 'pack', 1),
    (4, 'cup', 1),
    (5, 'gram', 1),
    (6, 'ml', 1);

INSERT INTO product_category (id, name) VALUES
    (1, 'Makanan'),
    (2, 'Camilan'),
    (3, 'Dessert'),
    (4, 'Bahan Baku'),
    (5, 'Kemasan');

-- Produk jadi: harga jual sesuai README, satuan sesuai produk.
INSERT INTO product (id, name, category_id, product_type, uom_id,
                     sale_price, purchase_price, website_published, track_lot) VALUES
    (1, 'Spagheti Brulle', 1, 'finished', 2, 20000, 12000, 1, 1),
    (2, 'VietnamRoll',     2, 'finished', 3, 25000, 15000, 1, 1),
    (3, 'Curry Puff',      2, 'finished', 1,  5000,  2500, 1, 1),
    (4, 'Klapertart',      3, 'finished', 4, 30000, 18000, 1, 1),
    (5, 'Lasagna',         1, 'finished', 2, 20000, 12000, 1, 1),
    (6, 'Ube Sago',        3, 'finished', 4, 10000,  6000, 1, 1),
    (7, 'Mango Sago',      3, 'finished', 4, 10000,  6000, 1, 1),
    (8, 'Brownies',        3, 'finished', 2, 90000, 55000, 1, 1);

-- Bahan baku: harga beli per satuan dasar (gram/pcs/ml), bukan per kemasan.
INSERT INTO product (id, name, category_id, product_type, uom_id,
                     sale_price, purchase_price, website_published, track_lot) VALUES
    (101, 'Tepung Terigu',  4, 'raw', 5, 0,   15, 0, 0),
    (102, 'Gula Pasir',     4, 'raw', 5, 0,   18, 0, 0),
    (103, 'Telur',          4, 'raw', 1, 0, 2500, 0, 0),
    (104, 'Mentega',        4, 'raw', 5, 0,   60, 0, 0),
    (105, 'Cokelat Bubuk',  4, 'raw', 5, 0,   80, 0, 0),
    (106, 'Susu Cair',      4, 'raw', 6, 0,   20, 0, 0),
    (107, 'Krim',           4, 'raw', 6, 0,   45, 0, 0),
    (108, 'Mangga',         4, 'raw', 5, 0,   40, 0, 0),
    (109, 'Ubi Ungu',       4, 'raw', 5, 0,   25, 0, 0),
    (110, 'Sagu Mutiara',   4, 'raw', 5, 0,   30, 0, 0),
    (111, 'Keju',           4, 'raw', 5, 0,   90, 0, 0),
    (112, 'Kulit Pastry',   4, 'raw', 1, 0, 1200, 0, 0);

INSERT INTO product (id, name, category_id, product_type, uom_id,
                     sale_price, purchase_price, website_published, track_lot) VALUES
    (201, 'Box Makanan',   5, 'raw', 1, 0, 1500, 0, 0),
    (202, 'Cup Plastik',   5, 'raw', 1, 0,  800, 0, 0),
    (203, 'Pack Plastik',  5, 'raw', 1, 0,  200, 0, 0);

INSERT INTO stock_location (id, name, location_type) VALUES
    (1, 'Gudang',          'internal'),
    (2, 'Vendor',          'supplier'),
    (3, 'Pelanggan',       'customer'),
    (4, 'Produksi',        'production'),
    (5, 'Rusak/Expired',   'scrap'),
    (6, 'Saldo Awal',      'adjustment');

INSERT INTO partner (id, name, partner_type, phone, address) VALUES
    (1, 'Pelanggan Umum',          'customer', NULL, NULL),
    (2, 'Pemasok Bahan Baku',      'vendor',   NULL, NULL);

-- Stok awal barang jadi sesuai README (asumsi simulasi).
INSERT INTO stock_move (reference, product_id, location_from_id, location_to_id, quantity) VALUES
    ('OPENING', 1, 6, 1, 20),
    ('OPENING', 2, 6, 1, 20),
    ('OPENING', 3, 6, 1, 50),
    ('OPENING', 4, 6, 1, 15),
    ('OPENING', 5, 6, 1, 20),
    ('OPENING', 6, 6, 1, 25),
    ('OPENING', 7, 6, 1, 25),
    ('OPENING', 8, 6, 1, 10);

-- Contoh resep (ASUMSI): 1 box Brownies. Resep produk lain menunggu data asli pemilik.
INSERT INTO bom (id, product_id, qty_produced, uom_id) VALUES
    (1, 8, 1, 2);

INSERT INTO bom_line (bom_id, component_id, quantity) VALUES
    (1, 101, 150),   -- tepung 150 gram
    (1, 102, 200),   -- gula 200 gram
    (1, 103, 2),     -- telur 2 butir
    (1, 104, 150),   -- mentega 150 gram
    (1, 105, 100),   -- cokelat 100 gram
    (1, 201, 1);     -- box 1 buah

INSERT INTO account (id, code, name, account_type) VALUES
    (1, '1-1100', 'Kas',                   'asset'),
    (2, '1-1200', 'Piutang Usaha',         'asset'),
    (3, '1-1300', 'Persediaan',            'asset'),
    (4, '2-2100', 'Utang Usaha',           'liability'),
    (5, '4-4100', 'Pendapatan Penjualan',  'revenue'),
    (6, '5-5100', 'Harga Pokok Penjualan', 'expense');

INSERT INTO sequence (doc_type, prefix, next_value) VALUES
    ('sale',       'SO',   1),
    ('purchase',   'PO',   1),
    ('production', 'MO',   1),
    ('invoice',    'INV',  1),
    ('bill',       'BILL', 1);
