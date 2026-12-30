"""Koneksi, migrasi, dan inisialisasi database ERP NagihTaste.

Jalankan `python -m erp.db` untuk membuat atau memperbarui database.
Lokasi berkas diatur lewat variabel lingkungan ERP_DB_PATH.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MIGRATIONS_DIR = BASE_DIR / "migrations"
DEFAULT_DB_PATH = BASE_DIR.parent / "data" / "erp.sqlite"


def db_path() -> Path:
    """Lokasi berkas database; diarahkan lewat ERP_DB_PATH bila diisi."""
    return Path(os.environ.get("ERP_DB_PATH") or DEFAULT_DB_PATH).expanduser()


def connect(path: str | Path | None = None) -> sqlite3.Connection:
    """Buka koneksi dengan pengaturan yang menjaga konsistensi data."""
    target = Path(path) if path else db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection):
    """Satu transaksi tulis; galat apa pun membatalkan seluruh perubahan.

    Panggil hanya di tingkat teratas (jangan bersarang).
    """
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except Exception:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def next_number(conn: sqlite3.Connection, doc_type: str) -> str:
    """Ambil nomor dokumen berikutnya, mis. SO1. Harus di dalam transaksi."""
    row = conn.execute(
        "UPDATE sequence SET next_value = next_value + 1 "
        "WHERE doc_type = ? RETURNING prefix, next_value - 1 AS number",
        (doc_type,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Jenis dokumen '{doc_type}' tidak dikenal.")
    return f"{row['prefix']}{row['number']}"


def migration_files() -> list[tuple[int, Path]]:
    files = []
    for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
        prefix = path.name.split("_", 1)[0]
        if not prefix.isdigit():
            raise RuntimeError(f"Nama berkas migrasi harus diawali angka: {path.name}")
        files.append((int(prefix), path))
    return files


def migrate(conn: sqlite3.Connection) -> list[int]:
    """Jalankan migrasi yang belum pernah diterapkan; aman diulang."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_version (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            checksum TEXT NOT NULL,
            applied_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )
    applied = {
        row["version"]: row["checksum"]
        for row in conn.execute("SELECT version, checksum FROM schema_version")
    }
    ran = []
    for version, path in migration_files():
        sql = path.read_text(encoding="utf-8")
        checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
        if version in applied:
            if applied[version] != checksum:
                raise RuntimeError(
                    f"Migrasi {path.name} sudah pernah dijalankan lalu isinya diubah. "
                    "Buat migrasi baru, jangan ubah migrasi lama."
                )
            continue
        try:
            conn.executescript(
                "BEGIN;\n"
                + sql
                + "\nINSERT INTO schema_version (version, name, checksum) VALUES ("
                + f"{version}, '{path.name}', '{checksum}'"
                + ");\nCOMMIT;"
            )
        except Exception:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        ran.append(version)
    return ran


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Database ERP NagihTaste")
    parser.add_argument(
        "command", nargs="?", default="init", choices=["init", "status"],
        help="init: jalankan migrasi; status: tampilkan isi database",
    )
    args = parser.parse_args(argv)

    conn = connect()
    if args.command == "init":
        ran = migrate(conn)
        print(f"Database: {db_path()}")
        pesan = ", ".join(str(v) for v in ran) if ran else "tidak ada (sudah terbaru)"
        print(f"Migrasi dijalankan: {pesan}")

    versi = [row["version"] for row in conn.execute("SELECT version FROM schema_version ORDER BY version")]
    print(f"Versi skema: {versi}")
    for tabel in ("partner", "product", "stock_move", "sale_order",
                  "purchase_order", "production_order", "account_move"):
        jumlah = conn.execute(f"SELECT count(*) FROM {tabel}").fetchone()[0]
        print(f"  {tabel}: {jumlah} baris")
    stok = conn.execute(
        "SELECT count(*) FROM product_stock WHERE qty_on_hand > 0"
    ).fetchone()[0]
    print(f"  produk dengan stok: {stok}")
    conn.close()


if __name__ == "__main__":
    main()
