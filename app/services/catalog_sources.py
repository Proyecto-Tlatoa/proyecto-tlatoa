"""Lectores y normalizadores de fuentes JSON para el compilador único de catálogo."""

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from app.core.config import settings
from app.services.education_service import education_service
from app.services.party_utils import (
    ESTADOS_RAW,
    calcular_edad,
    detect_party_from_text,
    formatear_nombre_natural,
    get_canonical_party_name,
    get_party_color,
    normalizar_entidad,
    normalize_text,
    slugify,
)

try:
    import orjson

    def load_json_fast(path: Path) -> Any:
        return orjson.loads(path.read_bytes())
except ImportError:
    def load_json_fast(path: Path) -> Any:
        return json.loads(path.read_text(encoding="utf-8", errors="replace"))

logger = logging.getLogger(__name__)

LEGISLATURAS_CATALOG: Dict[int, Dict[str, Any]] = {
    66: {"numero": 66, "romano": "LXVI", "periodo": "2024–2027", "periodo_senado": "2024–2030", "estatus": "activa", "estatus_label": "Actual • En Funciones", "descripcion": "Periodo constitucional en funciones del Congreso de la Unión (2024–2027)."},
    65: {"numero": 65, "romano": "LXV", "periodo": "2021–2024", "periodo_senado": "2018–2024", "estatus": "historica", "estatus_label": "Periodo Concluido", "descripcion": "Periodo constitucional anterior de la Cámara de Diputados (2021–2024)."},
    64: {"numero": 64, "romano": "LXIV", "periodo": "2018–2021", "periodo_senado": "2018–2024", "estatus": "historica", "estatus_label": "Periodo Concluido", "descripcion": "Legislatura federal del periodo 2018–2021."},
    63: {"numero": 63, "romano": "LXIII", "periodo": "2015–2018", "periodo_senado": "2012–2018", "estatus": "historica", "estatus_label": "Periodo Histórico", "descripcion": "Legislatura federal del periodo 2015–2018."},
    62: {"numero": 62, "romano": "LXII", "periodo": "2012–2015", "periodo_senado": "2012–2018", "estatus": "historica", "estatus_label": "Periodo Histórico", "descripcion": "Legislatura federal del periodo 2012–2015."},
    61: {"numero": 61, "romano": "LXI", "periodo": "2009–2012", "periodo_senado": "2006–2012", "estatus": "historica", "estatus_label": "Periodo Histórico", "descripcion": "Periodo parlamentario federal 2009–2012."},
    60: {"numero": 60, "romano": "LX", "periodo": "2006–2009", "periodo_senado": "2006–2012", "estatus": "historica", "estatus_label": "Periodo Histórico", "descripcion": "Periodo legislativo federal 2006–2009."},
    59: {"numero": 59, "romano": "LIX", "periodo": "2003–2006", "periodo_senado": "2000–2006", "estatus": "historica", "estatus_label": "Periodo Histórico", "descripcion": "Periodo legislativo federal 2003–2006."},
    58: {"numero": 58, "romano": "LVIII", "periodo": "2000–2003", "periodo_senado": "2000–2006", "estatus": "historica", "estatus_label": "Periodo Histórico", "descripcion": "Periodo legislativo federal 2000–2003."},
    57: {"numero": 57, "romano": "LVII", "periodo": "1997–2000", "periodo_senado": "1997–2000", "estatus": "historica", "estatus_label": "Periodo Histórico", "descripcion": "Periodo legislativo federal 1997–2000."},
}

_ESTUDIO_RE = re.compile(
    r"(licenciatura|maestr[ií]a|doctorado|posgrado|especialidad|diplomado|ingenier[ií]a|"
    r"carrera|estudios|escuela|universidad|facultad|preparatoria|bachillerato|secundaria|"
    r"primaria|t[eé]cnico|normalista|seminario|curso|taller|pasante|trunca|titulad[oa]|"
    r"egresad[oa]|unam|ipn|itam|itesm|ibero|uam|udeg|uanl|buap|uabc)",
    re.I,
)
_EXCLUSION_HIST_RE = re.compile(
    r"(cónyuge|esposa|esposo|hijo|hija|madre|padre|socio|propietario de|dueño de|empresa|"
    r"restaurante|tienda|rancho|comercializadora|consultor privado)",
    re.I,
)
_LEG_NUM_RE = re.compile(r"_leg_(\d+)\.json$")


def extract_leg_num(path: Path) -> int:
    m = _LEG_NUM_RE.search(path.name)
    return int(m.group(1)) if m else 0


def categorize_cargo(cargo: str, camara: str) -> str:
    """Clasifica cargo en categoría canónica sin sesgo de género."""
    c_low = normalize_text(cargo)
    cam_low = normalize_text(camara)
    if "senador" in c_low:
        return "senador"
    if "diputado(a) federal" in c_low or "diputado federal" in c_low or "diputada federal" in c_low or cam_low == "diputados":
        return "diputado_federal"
    if "gobernador" in c_low or "jefe de gobierno" in c_low or "jefa de gobierno" in c_low or "regente" in c_low:
        return "gobernador"
    if "president" in c_low and "municipal" not in c_low:
        return "presidente"
    if "municipal" in c_low or "alcalde" in c_low or "alcaldesa" in c_low:
        return "alcalde"
    if "local" in c_low or "congreso local" in cam_low:
        return "diputado_local"
    return "otros"


def build_estados_base() -> Dict[str, Dict[str, Any]]:
    """Construye catálogo base neutral para las 32 entidades federativas."""
    return {
        slug: {
            "id": item_id,
            "nombre": nombre,
            "slug": slug,
            "abbr": abbr,
            "total_representantes": 0,
            "partido_mayoria": "Sin datos",
            "conteo_partidos": {},
            "disponible": True,
        }
        for item_id, nombre, slug, abbr in ESTADOS_RAW
    }


def _upgrade_sil_url(url: str) -> str:
    if not url:
        return ""
    clean = str(url).strip()
    if clean.startswith("http://sil.gobernacion.gob.mx"):
        return "https://" + clean[len("http://"):]
    return clean


def process_timeline_and_education(pol: Dict[str, Any]) -> Dict[str, Any]:
    """Extrae línea de tiempo pública y estudios académicos deduplicados."""
    escolaridad_map: Dict[str, Dict[str, Any]] = {}
    historial_map: Dict[str, Dict[str, Any]] = {}

    for key in ("trayectoria_politica", "trayectoria_legislativa", "trayectoria_administrativa", "escolaridad_detalle"):
        for item in pol.get(key) or []:
            if not isinstance(item, dict):
                continue
            exp = (item.get("experiencia") or item.get("cargo") or "").strip()
            if not exp:
                continue
            exp_clean = re.sub(r"^(?:[\d\w]+(?:\s*-\s*[\d\w]+)?)\s*\|\s*", "", exp).strip()
            exp_key = exp_clean.lower()
            if key == "escolaridad_detalle" or _ESTUDIO_RE.search(exp_clean):
                escolaridad_map.setdefault(exp_key, {
                    "periodo": item.get("periodo", ""),
                    "del_ano": item.get("del_ano", ""),
                    "al_ano": item.get("al_ano", ""),
                    "experiencia": exp_clean,
                })
                continue
            if _EXCLUSION_HIST_RE.search(exp_clean):
                continue
            p_detect = item.get("partido") or detect_party_from_text(exp_clean)
            entry = {
                "periodo": item.get("periodo", ""),
                "del_ano": item.get("del_ano", ""),
                "al_ano": item.get("al_ano", ""),
                "experiencia": exp_clean,
                "partido": p_detect,
                "partido_color": get_party_color(p_detect) if p_detect else None,
                "es_reciente": False,
                "es_cargo_actual": False,
            }
            if exp_key not in historial_map:
                historial_map[exp_key] = entry
            elif p_detect and not historial_map[exp_key].get("partido"):
                historial_map[exp_key]["partido"] = p_detect
                historial_map[exp_key]["partido_color"] = get_party_color(p_detect)

    def _sort_key(it: Dict[str, Any]) -> int:
        for field in ("al_ano", "del_ano"):
            val = str(it.get(field) or "")
            if val.isdigit():
                return int(val)
        return 0

    historial = sorted(historial_map.values(), key=_sort_key, reverse=True)
    leg_num = int(pol.get("legislatura") or 66)
    leg_romano = LEGISLATURAS_CATALOG.get(leg_num, {}).get("romano", str(leg_num))
    es_actual = leg_num == 66
    camara = pol.get("camara", "Diputados")
    partido_act = pol.get("partido") or "Sin Partido"
    cargo_str = (
        f"{'Senador(a) de la República' if camara == 'Senadores' else 'Diputado(a) Federal'} "
        f"({leg_romano} Legislatura)"
    )

    ya_existe = False
    for hf in historial:
        exp_txt = hf.get("experiencia", "")
        if f"{leg_romano} Legislatura" in exp_txt or f"{leg_num} Legislatura" in exp_txt:
            ya_existe = True
            hf["es_cargo_actual"] = es_actual
            hf["es_reciente"] = es_actual
            if not hf.get("partido"):
                hf["partido"] = partido_act
                hf["partido_color"] = get_party_color(partido_act)
            break

    if not ya_existe:
        periodo = LEGISLATURAS_CATALOG.get(leg_num, {}).get("periodo", "2024–2027")
        historial.insert(0, {
            "periodo": periodo,
            "del_ano": periodo[:4] if len(periodo) >= 4 else "2024",
            "al_ano": periodo[-4:] if len(periodo) >= 4 else "2027",
            "experiencia": cargo_str,
            "partido": partido_act,
            "partido_color": get_party_color(partido_act),
            "es_cargo_actual": es_actual,
            "es_reciente": es_actual,
        })

    return {"linea_tiempo": historial, "escolaridad_items": list(escolaridad_map.values())}


def load_asistencias_iniciativas(data_dir: Path) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, List[Dict[str, Any]]]]:
    """Carga asistencias e indexa iniciativas por nombre normalizado para evitar O(N*M)."""
    asistencias: Dict[str, Dict[str, Any]] = {}
    for af in data_dir.glob("asistencias_*_leg_66.json"):
        try:
            raw = load_json_fast(af)
            col = raw.get("diputados") or raw.get("senadores") or {}
            if isinstance(col, dict):
                asistencias.update(col)
        except Exception as exc:
            logger.warning("Error leyendo %s: %s", af.name, exc)

    iniciativas_idx: Dict[str, List[Dict[str, Any]]] = {}
    ini_file = data_dir / "iniciativas_bc.json"
    if ini_file.exists():
        try:
            raw_ini = load_json_fast(ini_file)
            if isinstance(raw_ini, list):
                for ini in raw_ini:
                    prom = slugify(ini.get("promovente_principal", ""))
                    if prom:
                        iniciativas_idx.setdefault(prom, []).append(ini)
        except Exception as exc:
            logger.warning("Error leyendo iniciativas_bc.json: %s", exc)
    return asistencias, iniciativas_idx


def load_historical_local_set() -> Set[str]:
    """Retorna set de rutas históricas marcadas en storage/data/historico.json."""
    hist_path = settings.BASE_DIR / "storage" / "data" / "historico.json"
    if not hist_path.exists():
        return set()
    try:
        raw = load_json_fast(hist_path)
        return {x["archivo"] for x in raw.get("archivos", []) if isinstance(x, dict) and x.get("archivo")}
    except Exception as exc:
        logger.warning("Error leyendo historico.json: %s", exc)
        return set()


def resolve_local_photo(ref_sil: str, foto_local: Optional[str], foto_oficial: Optional[str]) -> Tuple[str, bool]:
    """Resuelve ruta de foto local verificada o URL oficial HTTPS sin proxies externos."""
    if ref_sil and (settings.STORAGE_RAW_PHOTOS / f"{ref_sil}.jpg").exists():
        return f"/photos/{ref_sil}.jpg", True
    if foto_local:
        cleaned = str(foto_local).replace("\\", "/").lstrip("/")
        if ".." not in cleaned and (settings.BASE_DIR / cleaned).exists():
            return f"/{cleaned}", True
    return _upgrade_sil_url(foto_oficial or ""), False


def is_executive_mandate_active(filename: str, idx_from_end: int, item: Dict[str, Any]) -> bool:
    """Determina vigencia real evitando marcar regentes o cronologías cerradas como activos."""
    lower_name = filename.lower()
    if "regentes_" in lower_name or "historico" in lower_name:
        return False
    conclusion = str(item.get("fecha_conclusion") or item.get("al_ano") or "")
    m_year = re.search(r"(\d{4})", conclusion)
    if m_year and int(m_year.group(1)) < 2024:
        return False
    if idx_from_end == 0 and ("presidencia_" in lower_name or "gobernadores_" in lower_name or "jefes_gobierno_" in lower_name):
        return True
    return False
