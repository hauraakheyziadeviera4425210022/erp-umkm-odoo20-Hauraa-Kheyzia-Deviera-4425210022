https://nagih-taste-flow.base44.app
# ERP UMKM NagihTaste — Simulasi Python

## Deskripsi
Proyek tugas Basis Data ini membuat simulasi ERP UMKM NagihTaste dengan acuan konsep
arsitektur Odoo 20 Enterprise Edition. Cakupan proses meliputi Website, Sales, Purchase,
Inventory, Accounting, serta master data pelanggan, vendor, dan produk.

## Data usaha
NagihTaste menjual Spagheti Brulle, VietnamRoll, Curry Puff, Klapertart, Lasagna,
Ube Sago, Mango Sago, dan Brownies.

**Penting:** harga jual mengikuti data yang diberikan pemilik usaha. Harga beli dan stok awal
merupakan asumsi simulasi untuk kebutuhan pengujian tugas, bukan data operasional asli.
Brownies diasumsikan dijual per box.

## Cara menjalankan
1. Pastikan Python 3 sudah terpasang.
2. Buka terminal pada folder proyek.
3. Jalankan `python erp_umkm_odoo20.py`.

Program demo `erp_umkm_odoo20.py` masih menggunakan penyimpanan in-memory. Data akan kembali ke awal saat program dijalankan ulang.

## Database permanen (Tahap 2.1)
Database SQLite dibuat lewat migrasi di `erp/migrations`.

1. `python -m erp.db` — membuat atau memperbarui database.
2. `python -m erp.db status` — menampilkan versi skema dan jumlah data.
3. Lokasi berkas diatur lewat variabel `ERP_DB_PATH` (bawaan `data/erp.sqlite`).

Skema berisi 19 tabel: master partner/produk/satuan, buku besar stok, penjualan,
pembelian, produksi (resep/BOM), akuntansi berpasangan, dan penomoran dokumen.
Stok dihitung dari pergerakan stok (`stock_move`), bukan dari kolom stok, sehingga
selalu bisa ditelusuri. Data seed: 8 produk jadi, 15 bahan/kemasan, stok awal sesuai
tabel di atas, 6 akun, dan satu contoh resep Brownies (asumsi simulasi).

### Struktur paket
- `erp/db.py` — koneksi, migrasi, `transaction()`, dan `next_number()`.
- `erp/validation.py` — aturan validasi (teks, uang, jumlah, pilihan).
- `erp/repositories/` — akses data: `partner`, `product`, `stock`, `sales`, `purchase`.
- `tests/` — tes otomatis: `python -m unittest discover -s tests`.

## Struktur relasi (PK-FK)
| Tabel/Model | Primary Key | Foreign Key | Fungsi |
|---|---|---|---|
| `res_partner` | `id` | - | Master customer dan vendor |
| `product_product` | `id` | - | Master produk, harga, stok, publikasi website |
| `sale_order` | `id` | `partner_id` | Header pesanan penjualan |
| `sale_order_line` | `id` | `order_id`, `product_id` | Detail produk pada pesanan |
| `purchase_order` | `id` | `vendor_id` | Header pesanan pembelian |
| `purchase_order_line` | `id` | `order_id`, `product_id` | Detail produk pembelian |
| `stock_picking` | `id` | `product_id` | Catatan pergerakan stok IN/OUT |
| `account_move` | `id` | `partner_id` | Customer Invoice dan Vendor Bill |

## Alur integrasi
1. Website hanya menampilkan produk dengan `website_published = True`.
2. Pesanan dari Website atau input manual dicatat sebagai Quotation pada Sales.
3. Konfirmasi Sales memeriksa ketersediaan semua produk. Jika stok tidak cukup, transaksi ditolak.
4. Jika valid, stok Inventory berkurang dan Customer Invoice dibuat.
5. Purchase Order dibuat kepada Vendor. Saat barang diterima, stok Inventory bertambah dan Vendor Bill dibuat.
6. Dokumen akuntansi dapat ditandai Paid melalui fungsi `mark_paid()`.

## Catatan batasan
Kode ini merupakan simulasi konsep relasional dan alur bisnis untuk pembelajaran, bukan salinan
implementasi internal Odoo 20 EE. Program belum memakai PostgreSQL, belum terhubung ke server
Odoo, dan belum menerapkan jurnal debit-kredit lengkap.

## Identitas UMKM

Nama UMKM: NagihTaste
Bidang usaha: Makanan dan minuman

## Daftar Produk

1. Spagheti Brulle - Rp20.000
2. VietnamRoll - Rp25.000
3. Curry Puff - Rp5.000
4. Klapertart - Rp30.000
5. Lasagna - Rp20.000
6. Ube Sago - Rp10.000
7. Mango Sago - Rp10.000
8. Brownies - Rp90.000

## Modul ERP NagihTaste

1. Sales: Mengelola transaksi penjualan.
2. Purchase: Mengelola pembelian produk.
3. Inventory: Memantau persediaan dan stok.
4. Accounting: Mencatat invoice pelanggan dan tagihan vendor.
5. Dashboard: Menampilkan ringkasan aktivitas usaha.

## Tujuan Pengembangan

Membantu UMKM NagihTaste mengelola proses bisnis makanan dan minuman secara lebih terstruktur dan efisien.
