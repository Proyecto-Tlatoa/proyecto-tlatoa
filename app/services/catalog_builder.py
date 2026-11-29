"""Compilador único de índice SQLite (FTS5 + capas + explorador) con cero dependencias externas."""

import json
import logging
import os
import sqlite3
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, Optional

from app.core.config import settings
from app.services.catalog_federal import process_federal
from app.services.catalog_local_exec import populate_map_layers, process_executive_and_municipal
from app.services.party_utils import normalize_text, slugify

logger = logging.getLogger(__name__)
SCHEMA_VERSION = "2026.11.v1"
_BUILD_LOCK = threading.Lock()


def compute_source_fingerprint(data_dir: Path) -> str:
    """Calcula huella rápida sobre JSONs activos para reconstruir solo cuando cambien."""
    if not data_dir.exists():
        return f"{SCHEMA_VERSION}:empty"
    count = 0
    max_mtime = 0
    total_size = 0
    for fp in data_dir.rglob("*.json"):
        try:
            st = fp.stat()
            count += 1
            total_size += st.st_size
            mt = int(st.st_mtime)
            if mt > max_mtime:
                max_mtime = mt
        except OSError:
            continue
    return f"{SCHEMA_VERSION}:{count}:{total_size}:{max_mtime}"


def _init_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute("PRAGMA journal_mode = OFF;")
    cur.execute("PRAGMA synchronous = 0;")
    cur.execute("PRAGMA page_size = 4096;")
    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS politicos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT UNIQUE NOT NULL,
            nombre_completo TEXT NOT NULL,
            nombre_natural TEXT NOT NULL,
            search_norm TEXT NOT NULL,
            partido TEXT NOT NULL,
            partido_slug TEXT NOT NULL,
            partido_color TEXT NOT NULL,
            cargo TEXT NOT NULL,
            categoria TEXT NOT NULL,
            nivel TEXT NOT NULL,
            camara TEXT NOT NULL,
            entidad TEXT NOT NULL,
            entidad_slug TEXT NOT NULL,
            municipio TEXT NOT NULL,
            legislatura INTEGER NOT NULL,
            es_activo INTEGER NOT NULL DEFAULT 1,
            principio_tipo TEXT NOT NULL,
            licencia_tipo TEXT NOT NULL,
            es_reelecto INTEGER NOT NULL DEFAULT 0,
            tiene_transicion INTEGER NOT NULL DEFAULT 0,
            grado_academico TEXT NOT NULL,
            grado_codigo TEXT NOT NULL,
            disciplina TEXT NOT NULL,
            institucion_tipo TEXT NOT NULL,
            periodo TEXT NOT NULL,
            foto_url TEXT NOT NULL,
            fuente_url TEXT NOT NULL,
            datos_json TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_pol_nombre ON politicos(nombre_completo);
        CREATE INDEX IF NOT EXISTS idx_pol_entidad ON politicos(entidad_slug);
        CREATE INDEX IF NOT EXISTS idx_pol_partido ON politicos(partido_slug);
        CREATE INDEX IF NOT EXISTS idx_pol_cat_act ON politicos(categoria, es_activo);
        CREATE INDEX IF NOT EXISTS idx_pol_leg ON politicos(legislatura);

        CREATE VIRTUAL TABLE IF NOT EXISTS politicos_fts USING fts5(
            slug UNINDEXED,
            nombre,
            partido,
            cargo,
            entidad,
            tokenize = 'unicode61 remove_diacritics 2'
        );

        CREATE TABLE IF NOT EXISTS politicos_leg (
            legislatura INTEGER NOT NULL,
            slug TEXT NOT NULL,
            camara TEXT NOT NULL,
            entidad_slug TEXT NOT NULL,
            partido TEXT NOT NULL,
            datos_json TEXT NOT NULL,
            PRIMARY KEY (legislatura, slug, camara)
        );
        CREATE INDEX IF NOT EXISTS idx_polleg_leg ON politicos_leg(legislatura);
        CREATE INDEX IF NOT EXISTS idx_polleg_ent ON politicos_leg(legislatura, entidad_slug);

        CREATE TABLE IF NOT EXISTS trayectorias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slug TEXT NOT NULL,
            nombre_completo TEXT NOT NULL,
            cargo TEXT NOT NULL,
            categoria TEXT NOT NULL,
            camara TEXT NOT NULL,
            partido TEXT NOT NULL,
            entidad TEXT NOT NULL,
            legislatura INTEGER NOT NULL,
            periodo TEXT NOT NULL,
            es_activo INTEGER NOT NULL DEFAULT 0,
            fuente_url TEXT NOT NULL,
            UNIQUE(slug, cargo, periodo)
        );
        CREATE INDEX IF NOT EXISTS idx_tray_slug ON trayectorias(slug);

        CREATE TABLE IF NOT EXISTS mapa_capas (
            legislatura INTEGER NOT NULL,
            capa TEXT NOT NULL,
            estado_slug TEXT NOT NULL,
            estado_nombre TEXT NOT NULL,
            partido_mayoria TEXT NOT NULL,
            color_mayoria TEXT NOT NULL,
            total_actores INTEGER NOT NULL DEFAULT 0,
            resumen_json TEXT NOT NULL,
            PRIMARY KEY (legislatura, capa, estado_slug)
        );

        CREATE TABLE IF NOT EXISTS comisiones (
            legislatura INTEGER NOT NULL,
            slug TEXT NOT NULL,
            nombre TEXT NOT NULL,
            camara TEXT NOT NULL,
            total_integrantes INTEGER NOT NULL DEFAULT 0,
            datos_json TEXT NOT NULL,
            PRIMARY KEY (legislatura, slug)
        );

        CREATE TABLE IF NOT EXISTS explorador_items (
            id TEXT PRIMARY KEY,
            slug TEXT NOT NULL,
            nombre TEXT NOT NULL,
            nombre_completo TEXT NOT NULL,
            search_norm TEXT NOT NULL,
            nivel_tipo TEXT NOT NULL,
            cargo_tipo TEXT NOT NULL,
            entidad_slug TEXT NOT NULL,
            partido_slug TEXT NOT NULL,
            tiene_transicion INTEGER NOT NULL DEFAULT 0,
            principio_tipo TEXT NOT NULL,
            licencia_tipo TEXT NOT NULL,
            es_reelecto INTEGER NOT NULL DEFAULT 0,
            periodo TEXT NOT NULL,
            legislatura INTEGER NOT NULL DEFAULT 0,
            es_actual INTEGER NOT NULL DEFAULT 0,
            grado_codigo TEXT NOT NULL,
            datos_json TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_exp_filtros ON explorador_items(nivel_tipo, cargo_tipo, entidad_slug, partido_slug);
        """
    )
    conn.commit()


def _upsert_politico(cur: sqlite3.Cursor, seen_slugs: set, rec: Dict[str, Any]) -> bool:
    slug = rec["slug"]
    nombre = rec["nombre_completo"]
    if not slug or not nombre:
        return False

    cur.execute(
        """
        INSERT OR IGNORE INTO trayectorias (slug, nombre_completo, cargo, categoria, camara, partido, entidad, legislatura, periodo, es_activo, fuente_url)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            slug, nombre, rec["cargo"], rec["categoria"], rec["camara"],
            rec["partido"], rec["entidad"], rec["legislatura"], rec["periodo"],
            rec["es_activo"], rec["fuente_url"],
        ),
    )
    if slug in seen_slugs:
        return False
    seen_slugs.add(slug)

    search_norm = normalize_text(
        f"{nombre} {rec['nombre_natural']} {rec['partido']} {rec['cargo']} {rec['entidad']} {rec['municipio']}"
    )
    cur.execute(
        """
        INSERT INTO politicos (
            slug, nombre_completo, nombre_natural, search_norm, partido, partido_slug,
            partido_color, cargo, categoria, nivel, camara, entidad, entidad_slug,
            municipio, legislatura, es_activo, principio_tipo, licencia_tipo,
            es_reelecto, tiene_transicion, grado_academico, grado_codigo, disciplina,
            institucion_tipo, periodo, foto_url, fuente_url, datos_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            slug, nombre, rec["nombre_natural"], search_norm, rec["partido"],
            slugify(rec["partido"]), rec["partido_color"], rec["cargo"], rec["categoria"],
            rec["nivel"], rec["camara"], rec["entidad"], rec["entidad_slug"],
            rec["municipio"], rec["legislatura"], rec["es_activo"], rec["principio_tipo"],
            rec["licencia_tipo"], rec["es_reelecto"], rec["tiene_transicion"],
            rec["grado_academico"], rec["grado_codigo"], rec["disciplina"],
            rec["institucion_tipo"], rec["periodo"], rec["foto_url"],
            rec["fuente_url"], json.dumps(rec["raw_json"], ensure_ascii=False),
        ),
    )
    cur.execute(
        "INSERT INTO politicos_fts (slug, nombre, partido, cargo, entidad) VALUES (?, ?, ?, ?, ?)",
        (slug, f"{nombre} {rec['nombre_natural']}", rec["partido"], rec["cargo"], rec["entidad"]),
    )
    return True


def _insert_explorador(cur: sqlite3.Cursor, seen_exp: set, item: Dict[str, Any]) -> None:
    item_id = item["id"]
    if not item_id or item_id in seen_exp:
        return
    seen_exp.add(item_id)
    search_norm = normalize_text(
        f"{item.get('nombre', '')} {item.get('nombre_completo', '')} {item.get('cargo', '')} "
        f"{item.get('entidad', '')} {item.get('municipio', '')} {item.get('partido_actual', '')} "
        f"{item.get('transicion_texto', '')} {item.get('principio_eleccion', '')}"
    )
    cur.execute(
        """
        INSERT INTO explorador_items (
            id, slug, nombre, nombre_completo, search_norm, nivel_tipo, cargo_tipo,
            entidad_slug, partido_slug, tiene_transicion, principio_tipo, licencia_tipo,
            es_reelecto, periodo, legislatura, es_actual, grado_codigo, datos_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            item_id, item["slug"], item["nombre"], item["nombre_completo"], search_norm,
            item["nivel_tipo"], item["cargo_tipo"], item["entidad_slug"], item["partido_slug"],
            1 if item.get("tiene_transicion") else 0, item["principio_tipo"], item["licencia_tipo"],
            1 if item.get("es_reelecto") else 0, item.get("periodo", ""),
            int(item.get("legislatura") or 0), 1 if item.get("es_actual") else 0,
            item.get("grado_codigo", "sin_registro"), json.dumps(item, ensure_ascii=False),
        ),
    )


def build_index_db(target_db: Path, data_dir: Optional[Path] = None, force: bool = False) -> Dict[str, Any]:
    """Compila el índice SQLite unificado de forma atómica."""
    src_dir = data_dir or settings.STORAGE_DATA_DIR
    fingerprint = compute_source_fingerprint(src_dir)

    if not force and target_db.exists():
        try:
            ro = sqlite3.connect(f"file:{target_db}?mode=ro", uri=True)
            row = ro.execute("SELECT value FROM meta WHERE key = 'fingerprint'").fetchone()
            ro.close()
            if row and row[0] == fingerprint:
                return {"rebuilt": False, "fingerprint": fingerprint}
        except sqlite3.Error:
            pass

    target_db.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_tlatoa_", suffix=".sqlite", dir=str(target_db.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)

    try:
        conn = sqlite3.connect(str(tmp_path))
        _init_schema(conn)
        cur = conn.cursor()
        seen_slugs: set = set()
        seen_exp: set = set()

        fed_conteo = process_federal(cur, src_dir, seen_slugs, seen_exp, _upsert_politico, _insert_explorador)
        gov_active, alc_conteo, loc_conteo = process_executive_and_municipal(
            cur, src_dir, seen_slugs, seen_exp, _upsert_politico, _insert_explorador
        )
        populate_map_layers(cur, fed_conteo, gov_active, alc_conteo, loc_conteo)

        cur.execute("INSERT OR REPLACE INTO meta VALUES ('fingerprint', ?)", (fingerprint,))
        cur.execute("INSERT OR REPLACE INTO meta VALUES ('schema_version', ?)", (SCHEMA_VERSION,))
        conn.commit()
        cur.execute("ANALYZE;")
        conn.commit()

        integrity = cur.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"integrity_check falló: {integrity}")
        total = cur.execute("SELECT COUNT(*) FROM politicos").fetchone()[0]
        conn.close()

        os.replace(tmp_path, target_db)
        logger.info("Índice SQLite compilado (%s registros) en %s", total, target_db)
        return {"rebuilt": True, "total": total, "fingerprint": fingerprint}
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def ensure_index(target_db: Optional[Path] = None) -> Path:
    """Garantiza que el índice SQLite exista y esté sincronizado con los JSON."""
    db_path = target_db or settings.INDEX_DB_PATH
    with _BUILD_LOCK:
        build_index_db(db_path, settings.STORAGE_DATA_DIR, force=False)
    return db_path
