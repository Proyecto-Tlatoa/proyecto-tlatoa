"""Servicio de datos históricos de Presidentes de México (Ejecutivo Federal)."""

import copy
import json
import logging
import threading
from typing import Any, Dict, List, Optional

from app.core.config import settings

logger = logging.getLogger(__name__)
_CACHE_LOCK = threading.Lock()
_CACHE_DATA: Optional[Dict[str, Any]] = None
_CACHE_MTIME: float = 0.0


def _load_data() -> Dict[str, Any]:
    global _CACHE_DATA, _CACHE_MTIME
    pres_file = settings.STORAGE_DATA_DIR / "ejecutivo" / "presidentes_detalle.json"
    if not pres_file.exists():
        return {"total": 0, "presidentes": []}

    with _CACHE_LOCK:
        try:
            mtime = pres_file.stat().st_mtime
            if _CACHE_DATA is not None and mtime <= _CACHE_MTIME:
                return _CACHE_DATA
            loaded = json.loads(pres_file.read_text(encoding="utf-8"))
            _CACHE_DATA = loaded if isinstance(loaded, dict) else {"total": 0, "presidentes": []}
            _CACHE_MTIME = mtime
            return _CACHE_DATA
        except Exception as exc:
            logger.warning("Error cargando presidentes_detalle.json: %s", exc)
            return _CACHE_DATA or {"total": 0, "presidentes": []}


def get_presidentes_list() -> List[Dict[str, Any]]:
    """Retorna una copia del catálogo completo de presidentes."""
    return copy.deepcopy(_load_data().get("presidentes", []))


def get_presidente_by_slug(slug: str) -> Optional[Dict[str, Any]]:
    """Busca un presidente por coincidencia exacta de slug (sin falsos positivos)."""
    target_slug = (slug or "").lower().strip()
    if not target_slug:
        return None
    for pres in _load_data().get("presidentes", []):
        if str(pres.get("slug", "")).lower() == target_slug:
            return copy.deepcopy(pres)
    return None


def get_semaforo_definiciones() -> Dict[str, str]:
    """Retorna las descripciones oficiales del semáforo de verificación."""
    data = _load_data()
    return dict(
        data.get(
            "semaforo_definicion",
            {
                "verde": "Información 100% oficial verificable en el DOF, Gob.mx y fuentes primarias.",
                "amarillo": "Citación periodística e independiente con múltiples fuentes coincidentes.",
                "rojo": "Afirmación sin respaldo probatorio documental o señalamiento no acreditado.",
            },
        )
    )
