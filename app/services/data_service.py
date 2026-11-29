"""Fachada ligera y compatible de acceso a datos sobre servicios SQLite modulares."""

import json
import logging
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.services import (
    comisiones_service,
    explorador_service,
    mapa_service,
    politicos_service,
)
from app.services.catalog_sources import LEGISLATURAS_CATALOG, build_estados_base
from app.services.db_store import db_store
from app.services.education_service import education_service
from app.services.party_utils import (
    calcular_edad,
    detect_party_from_text,
    formatear_nombre_natural,
    get_canonical_party_name,
    get_party_color,
    get_party_meta,
    get_party_micro_icon,
    normalizar_entidad,
    render_party_badge,
    render_party_timeline_badge,
    slugify,
)

logger = logging.getLogger(__name__)


class DataService:
    """Fachada liviana que delega en servicios modulares sin cargar JSONs al importar."""

    LEGISLATURAS_CATALOG = LEGISLATURAS_CATALOG

    def __init__(self) -> None:
        self.estados_catalog = build_estados_base()
        self.politicos_by_leg = {leg: True for leg in LEGISLATURAS_CATALOG}
        self._mexico_paths: Optional[List[Dict[str, Any]]] = None

    def ensure_ready(self) -> None:
        """Inicializa/verifica el índice SQLite en el lifespan de FastAPI."""
        db_store.ensure_ready()

    @property
    def mexico_paths(self) -> List[Dict[str, Any]]:
        if self._mexico_paths is None:
            paths_file = settings.BASE_DIR / "storage" / "data" / "mexico_paths.json"
            if paths_file.exists():
                try:
                    self._mexico_paths = json.loads(paths_file.read_text(encoding="utf-8"))
                except Exception as exc:
                    logger.warning("Error leyendo mexico_paths.json: %s", exc)
                    self._mexico_paths = []
            else:
                self._mexico_paths = []
        return self._mexico_paths

    def get_total_politicos(self) -> int:
        return politicos_service.total_politicos_count()

    def get_politicos(self, legislatura: int = 66) -> List[Dict[str, Any]]:
        return politicos_service.get_politicos_by_leg(legislatura)

    def get_directorio_paginado(self, **kwargs: Any) -> Dict[str, Any]:
        return politicos_service.query_directorio_paginado(**kwargs)

    def get_directorio_estudios_paginado(
        self,
        q: str = "",
        categoria: str = "todos",
        cargos: str = "todos",
        estado: str = "todos",
        partido: str = "todos",
        disciplina: str = "todas",
        institucion: str = "todas",
        solo_activos: bool = False,
        page: int = 1,
        limit: int = 32,
    ) -> Dict[str, Any]:
        base = politicos_service.query_directorio_paginado(
            q=q, estado=estado, partido=partido, solo_activos=solo_activos, page=1, limit=20000
        )["items"]
        cargos_set = {c.strip().lower() for c in cargos.split(",") if c.strip()} if cargos and cargos != "todos" else set()
        filtrados = []
        for pol in base:
            if cargos_set:
                roles = pol.get("roles_flags") or {}
                if not any(roles.get(c) for c in cargos_set):
                    continue
            acad = pol.get("analisis_academico") or {}
            if disciplina != "todas" and acad.get("disciplina_principal") != disciplina:
                continue
            if institucion != "todas" and (acad.get("institucion_resumen") or {}).get("tipo_predominante") != institucion:
                continue
            filtrados.append(pol)

        total_u = len(filtrados)
        pos_c = sum(1 for p in filtrados if p.get("categoria_grupo") == "posgrados")
        lic_c = sum(1 for p in filtrados if p.get("categoria_grupo") == "licenciatura")
        med_c = sum(1 for p in filtrados if p.get("categoria_grupo") == "media-trunca")
        items = [p for p in filtrados if categoria == "todos" or p.get("categoria_grupo") == categoria]
        total_m = len(items)
        total_pages = (total_m + limit - 1) // limit if limit > 0 else 1
        offset = max(0, (page - 1) * limit)
        return {
            "total_filtrados": total_m,
            "total_universo": total_u,
            "total_pages": total_pages,
            "has_more": page < total_pages,
            "items": items[offset:offset + limit],
            "stats": {
                "total": total_u,
                "posgrados": pos_c,
                "pct_posgrados": round(pos_c / total_u * 100, 1) if total_u else 0.0,
                "licenciaturas": lic_c,
                "pct_licenciaturas": round(lic_c / total_u * 100, 1) if total_u else 0.0,
                "media_trunca": med_c,
                "pct_media_trunca": round(med_c / total_u * 100, 1) if total_u else 0.0,
                "por_categoria": {"todos": total_u, "posgrados": pos_c, "licenciatura": lic_c, "media-trunca": med_c},
            },
        }

    def get_politico_by_slug(self, slug: str, legislatura: Optional[int] = None) -> Optional[Dict[str, Any]]:
        return politicos_service.get_politico_by_slug(slug, legislatura=legislatura)

    def get_by_estado(self, estado_slug: str, legislatura: int = 66) -> List[Dict[str, Any]]:
        return politicos_service.get_by_estado(estado_slug, legislatura=legislatura)

    def get_estado_by_slug(self, slug: str, legislatura: int = 66) -> Optional[Dict[str, Any]]:
        return mapa_service.get_estado_by_slug(slug, legislatura=legislatura)

    def get_estados_data(self, legislatura: int = 66) -> Dict[str, Dict[str, Any]]:
        return mapa_service.get_estados_data(legislatura)

    def get_mapa_capas(self, legislatura: int = 66) -> Dict[str, Any]:
        return mapa_service.get_mapa_capas(legislatura)

    def get_resumen_360_estados(self, legislatura: int = 66) -> Dict[str, Dict[str, Any]]:
        return mapa_service.get_resumen_360_estados(legislatura)

    def get_comisiones(self, legislatura: Optional[int] = 66) -> Dict[str, Dict[str, Any]]:
        return comisiones_service.get_comisiones(legislatura)

    def get_comision_by_slug(self, slug: str, legislatura: Optional[int] = None) -> Optional[Dict[str, Any]]:
        return comisiones_service.get_comision_by_slug(slug, legislatura=legislatura)

    def buscar(self, query: str, legislatura: int = 66, limite: int = 20) -> List[Dict[str, Any]]:
        return politicos_service.buscar_rapido(query, legislatura=legislatura, limite=limite)

    def consultar_explorador(self, **kwargs: Any) -> Dict[str, Any]:
        return explorador_service.consultar_explorador(**kwargs)

    @staticmethod
    def normalizar_entidad(entidad: str) -> str:
        return normalizar_entidad(entidad)


data_service = DataService()
