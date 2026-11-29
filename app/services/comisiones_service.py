"""Servicio modular de comisiones parlamentarias (con coincidencia estricta de slug)."""

import json
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.services.catalog_sources import LEGISLATURAS_CATALOG
from app.services.db_store import db_store
from app.services.party_utils import get_party_color, slugify


def _enrich_comision(com_dict: Dict[str, Any]) -> Dict[str, Any]:
    nombre = com_dict.get("nombre", "")
    cam = com_dict.get("camara", "")
    cam_upper = nombre.upper()
    if "DIPUTADOS" in cam_upper or cam == "Diputados":
        camara_tag = "Diputados"
    elif "SENAD" in cam_upper or cam == "Senadores":
        camara_tag = "Senadores"
    else:
        camara_tag = "Congreso"

    integrantes = com_dict.get("integrantes") or []
    presidencia = com_dict.get("presidente")
    if not presidencia:
        for it in integrantes:
            if "PRESID" in str(it.get("puesto", "")).upper():
                presidencia = it
                break

    foto_pres = ""
    if presidencia:
        ref_sil = str(presidencia.get("referencia_sil") or "")
        if ref_sil and (settings.STORAGE_RAW_PHOTOS / f"{ref_sil}.jpg").exists():
            foto_pres = f"/photos/{ref_sil}.jpg"
        elif presidencia.get("foto_oficial_url"):
            foto_pres = presidencia["foto_oficial_url"]

    partidos_conteo: Dict[str, int] = {}
    for it in integrantes:
        p = (it.get("partido") or "Sin datos").strip()
        partidos_conteo[p] = partidos_conteo.get(p, 0) + 1

    partidos_sorted = sorted(partidos_conteo.items(), key=lambda x: x[1], reverse=True)
    com_dict["camara_tag"] = camara_tag
    com_dict["total_integrantes"] = len(integrantes)
    com_dict["presidente"] = presidencia
    com_dict["foto_presidencia"] = foto_pres
    com_dict["top_partidos"] = [
        {"nombre": p_name, "count": p_count, "color": get_party_color(p_name)}
        for p_name, p_count in partidos_sorted[:4]
    ]
    com_dict["partidos_conteo"] = partidos_conteo
    return com_dict


def get_comisiones(legislatura: Optional[int] = 66) -> Dict[str, Dict[str, Any]]:
    target_leg = 0 if legislatura == 0 else (legislatura if legislatura in LEGISLATURAS_CATALOG else 66)
    with db_store.connect() as conn:
        rows = conn.execute(
            "SELECT slug, datos_json FROM comisiones WHERE legislatura = ? ORDER BY nombre ASC",
            (target_leg,),
        ).fetchall()
    return {r["slug"]: _enrich_comision(json.loads(r["datos_json"])) for r in rows}


def get_comision_by_slug(slug: str, legislatura: Optional[int] = None) -> Optional[Dict[str, Any]]:
    """Retorna una comisión solo por coincidencia exacta de slug (404 si no existe)."""
    target_norm = slugify(slug)
    if not target_norm:
        return None

    with db_store.connect() as conn:
        avail_rows = conn.execute(
            "SELECT legislatura FROM comisiones WHERE slug = ? AND legislatura > 0 ORDER BY legislatura DESC",
            (target_norm,),
        ).fetchall()
        legs_disponibles = [int(r["legislatura"]) for r in avail_rows]

        active_leg = legislatura
        row = None
        if legislatura is not None:
            row = conn.execute(
                "SELECT datos_json FROM comisiones WHERE legislatura = ? AND slug = ?",
                (legislatura, target_norm),
            ).fetchone()
        elif 66 in legs_disponibles:
            active_leg = 66
            row = conn.execute(
                "SELECT datos_json FROM comisiones WHERE legislatura = 66 AND slug = ?",
                (target_norm,),
            ).fetchone()
        elif legs_disponibles:
            active_leg = legs_disponibles[0]
            row = conn.execute(
                "SELECT datos_json FROM comisiones WHERE legislatura = ? AND slug = ?",
                (active_leg, target_norm),
            ).fetchone()
        if not row:
            row = conn.execute(
                "SELECT datos_json FROM comisiones WHERE legislatura = 0 AND slug = ?",
                (target_norm,),
            ).fetchone()
            active_leg = 0

    if not row:
        return None

    raw_com = json.loads(row["datos_json"])
    todos_integrantes = list(raw_com.get("integrantes") or [])

    seen = set()
    dedup_integrantes: List[Dict[str, Any]] = []
    for m in todos_integrantes:
        k = (m.get("slug"), m.get("legislatura", 0), m.get("puesto"))
        if k not in seen:
            seen.add(k)
            ref = str(m.get("referencia_sil") or "")
            if not m.get("foto_url"):
                if ref and (settings.STORAGE_RAW_PHOTOS / f"{ref}.jpg").exists():
                    m["foto_url"] = f"/photos/{ref}.jpg"
                elif m.get("foto_oficial_url"):
                    m["foto_url"] = m["foto_oficial_url"]
                else:
                    m["foto_url"] = ""
            dedup_integrantes.append(m)

    def _rank_puesto(puesto_str: str) -> int:
        up = (puesto_str or "").upper()
        if "PRESID" in up:
            return 0
        if "SECRET" in up:
            return 1
        return 2

    dedup_integrantes.sort(
        key=lambda m: (_rank_puesto(m.get("puesto", "")), -int(m.get("legislatura") or 0), m.get("nombre_completo", ""))
    )

    partidos_conteo: Dict[str, int] = {}
    for m in dedup_integrantes:
        part = (m.get("partido") or "Sin datos").strip()
        partidos_conteo[part] = partidos_conteo.get(part, 0) + 1
    partidos_conteo = dict(sorted(partidos_conteo.items(), key=lambda x: x[1], reverse=True))
    total_int = len(dedup_integrantes)

    return {
        "nombre": raw_com.get("nombre"),
        "slug": raw_com.get("slug"),
        "camara": raw_com.get("camara", "Congreso"),
        "total_integrantes": total_int,
        "integrantes": dedup_integrantes,
        "presidencia": [m for m in dedup_integrantes if _rank_puesto(m.get("puesto", "")) == 0],
        "secretarias": [m for m in dedup_integrantes if _rank_puesto(m.get("puesto", "")) == 1],
        "resto_integrantes": [m for m in dedup_integrantes if _rank_puesto(m.get("puesto", "")) == 2],
        "partidos_conteo": partidos_conteo,
        "partidos_stats": [
            {"partido": p, "cantidad": qty, "porcentaje": round((qty / total_int) * 100, 1) if total_int else 0.0, "color": get_party_color(p)}
            for p, qty in partidos_conteo.items()
        ],
        "legislatura": active_leg if active_leg is not None else 66,
        "meta_legislatura": LEGISLATURAS_CATALOG.get(active_leg if active_leg else 66, {"romano": "Histórico", "periodo": "1997–2027"}),
        "legislaturas_disponibles": legs_disponibles,
    }
