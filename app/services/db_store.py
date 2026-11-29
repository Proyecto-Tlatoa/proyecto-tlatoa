"""Acceso SQLite de solo lectura y bajo consumo de RAM sobre el índice unificado."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

from app.core.config import settings
from app.services.catalog_builder import ensure_index


class DbStore:
    """Administra conexiones de solo lectura a tlatoa_index.sqlite."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._custom_path = db_path

    @property
    def db_path(self) -> Path:
        return self._custom_path or settings.INDEX_DB_PATH

    def ensure_ready(self) -> Path:
        """Asegura que el índice SQLite exista y esté actualizado."""
        return ensure_index(self.db_path)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Abre conexión SQLite de solo lectura con Row factory."""
        path = self.ensure_ready()
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()


db_store = DbStore()
