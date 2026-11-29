#!/usr/bin/env python3
"""
tools/build_mobile_db.py — Compilador unificado de Base de Datos SQLite (Proyecto Tlatoa)
Delega en app.services.catalog_builder para garantizar 100% paridad entre FastAPI,
GitHub Pages y los clientes Alpha (Android / Rust Desktop), conservando las guardas
de sobreescritura segura y respaldo automático.
"""

import argparse
import os
import shutil
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.services.catalog_builder import build_index_db  # noqa: E402
from app.services.catalog_sources import load_historical_local_set as historical_local_files  # noqa: E402
from app.services.party_utils import slugify  # noqa: E402

DATA_DIR = BASE_DIR / "storage" / "data" / "json"
OUTPUT_DB = BASE_DIR / "storage" / "tlatoa.db"
DB_BACKUP_DIR = BASE_DIR / "storage" / "backup"


def is_federal_executive(json_path, data):
    """Indica si el JSON ejecutivo corresponde a la Presidencia federal (y no a una entidad)."""
    return (
        "presidencia" in Path(json_path).name.lower()
        or str((data or {}).get("nivel") or "").lower() == "federal"
    )


def previous_total():
    """Total de politicos en la DB anterior, o None si no existe o esta rota."""
    if not OUTPUT_DB.exists():
        return None
    try:
        conn = sqlite3.connect(f"file:{OUTPUT_DB}?mode=ro", uri=True)
        try:
            return conn.execute("SELECT COUNT(*) FROM politicos").fetchone()[0]
        finally:
            conn.close()
    except sqlite3.Error:
        return None


def check_counts(old_total, new_total, allow_drop_pct=5.0, min_total=15000):
    """Aborta si el total nuevo es demasiado bajo o la caida supera el umbral."""
    if new_total < min_total:
        raise SystemExit(
            f"ABORTADO: total nuevo {new_total} < minimo {min_total}; "
            "la DB anterior queda intacta"
        )
    if old_total is not None and old_total > 0:
        drop_pct = (old_total - new_total) / old_total * 100
        if drop_pct > allow_drop_pct:
            raise SystemExit(
                f"ABORTADO: caida de {old_total} a {new_total} "
                f"({drop_pct:.1f}% > {allow_drop_pct}% permitido); "
                "la DB anterior queda intacta"
            )
    return True


def backup_db():
    """Copia la DB actual a storage/backup/ con sello de tiempo."""
    DB_BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = DB_BACKUP_DIR / f"{OUTPUT_DB.stem}.{stamp}{OUTPUT_DB.suffix}"
    shutil.copy2(OUTPUT_DB, backup)
    return backup


def build_database(allow_drop_pct=5.0, min_total=15000, backup=True, dry_run=False):
    old_total = previous_total()
    OUTPUT_DB.parent.mkdir(parents=True, exist_ok=True)
    tmp_db = OUTPUT_DB.with_suffix(".db.tmp")
    tmp_db.unlink(missing_ok=True)

    print(f">>> Compilando índice unificado SQLite en: {OUTPUT_DB}")
    build_index_db(tmp_db, DATA_DIR, force=True)

    conn = sqlite3.connect(f"file:{tmp_db}?mode=ro", uri=True)
    try:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise SystemExit(f"ABORTADO: integrity_check fallo: {integrity}")
        fts_hits = conn.execute(
            "SELECT COUNT(*) FROM politicos_fts WHERE politicos_fts MATCH ?",
            ("lopez",),
        ).fetchone()[0]
        if fts_hits <= 0:
            raise SystemExit("ABORTADO: prueba FTS5 fallo (MATCH 'lopez' devolvio 0 filas)")
        total = conn.execute("SELECT COUNT(*) FROM politicos").fetchone()[0]
    finally:
        conn.close()

    try:
        check_counts(old_total, total, allow_drop_pct, min_total)
    except SystemExit:
        tmp_db.unlink(missing_ok=True)
        raise

    if dry_run:
        tmp_db.unlink(missing_ok=True)
        print(f"DRY-RUN: total={total}, fts('lopez')={fts_hits}; DB anterior intacta.")
        return {"total": total}

    if backup and OUTPUT_DB.exists():
        backup_db()

    os.replace(tmp_db, OUTPUT_DB)
    size_mb = OUTPUT_DB.stat().st_size / (1024 * 1024)
    print(f"✅ Base de datos SQLite unificada compilada: {total:,} registros ({size_mb:.2f} MB)")
    return {"total": total}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compila storage/tlatoa.db con guardas seguras")
    parser.add_argument("--backup", dest="backup", action="store_true", default=True)
    parser.add_argument("--no-backup", dest="backup", action="store_false")
    parser.add_argument("--allow-drop-pct", type=float, default=5.0)
    parser.add_argument("--min-total", type=int, default=15000)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    build_database(
        allow_drop_pct=args.allow_drop_pct,
        min_total=args.min_total,
        backup=args.backup,
        dry_run=args.dry_run,
    )
