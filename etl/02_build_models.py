"""
02_build_models.py
------------------
Tahap TRANSFORM: menjalankan semua file models/*.sql berurutan (staging -> dimension -> fact -> mart)
untuk membangun star schema di warehouse SQLite. Mirip `dbt run`, tanpa dependensi eksternal.
"""
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "warehouse" / "ncg_warehouse.db"

with sqlite3.connect(DB) as con:
    for f in sorted((ROOT / "models").glob("*.sql")):
        table = f.read_text().split("CREATE TABLE")[1].split()[0]
        con.execute(f"DROP TABLE IF EXISTS {table}")
        con.executescript(f.read_text())
        n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  built {table:30s} {n:>7,} rows   <- models/{f.name}")
