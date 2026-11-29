"""Servicio modular de capas del mapa interactivo, estados y radiografía 360°."""

import json
from typing import Any, Dict, List

from app.services.catalog_sources import LEGISLATURAS_CATALOG, build_estados_base
from app.services.db_store import db_store
from app.services.education_service import education_service
from app.services.party_utils import get_canonical_party_name, get_party_color, normalizar_entidad
from app.services.politicos_service import get_by_estado


def get_estados_data(legislatura: int = 66) -> Dict[str, Dict[str, Any]]:
    """Retorna distribución de curules federales y escolaridad por estado (<15ms)."""
    estados = build_estados_base()
    with db_store.connect() as conn:
        rows = conn.execute(
            "SELECT entidad_slug, partido, datos_json FROM politicos_leg WHERE legislatura = ?",
            (legislatura,),
        ).fetchall()

    por_estado: Dict[str, List[Dict[str, Any]]] = {}
    for r in rows:
        e_slug = r["entidad_slug"]
        if e_slug in estados:
            por_estado.setdefault(e_slug, []).append(json.loads(r["datos_json"]))

    for slug, est in estados.items():
        pols = por_estado.get(slug, [])
        conteo: Dict[str, int] = {}
        for p in pols:
            part = get_canonical_party_name(p.get("partido") or "Sin datos")
            conteo[part] = conteo.get(part, 0) + 1
        sorted_conteo = dict(sorted(conteo.items(), key=lambda x: x[1], reverse=True))
        est["total_representantes"] = len(pols)
        est["partido_mayoria"] = next(iter(sorted_conteo), "Sin datos")
        est["conteo_partidos"] = sorted_conteo
        m_esc = education_service.generar_metricas(pols)
        est["escolaridad"] = {
            "posgrados": m_esc.get("resumen_posgrados", {}).get("total", 0),
            "licenciaturas": m_esc.get("resumen_licenciaturas", {}).get("total", 0),
            "media_trunca": m_esc.get("resumen_media_trunca", {}).get("total", 0),
            "pct_posgrados": m_esc.get("resumen_posgrados", {}).get("porcentaje", 0.0),
            "pct_licenciaturas": m_esc.get("resumen_licenciaturas", {}).get("porcentaje", 0.0),
            "pct_media_trunca": m_esc.get("resumen_media_trunca", {}).get("porcentaje", 0.0),
        }
    return estados


def get_estado_by_slug(slug: str, legislatura: int = 66) -> Dict[str, Any] | None:
    norm = normalizar_entidad(slug)
    estados = get_estados_data(legislatura)
    estado = estados.get(norm)
    if not estado:
        return None
    out = dict(estado)
    pols = get_by_estado(norm, legislatura)
    out["diputados"] = [p for p in pols if p.get("camara") == "Diputados"]
    out["senadores"] = [p for p in pols if p.get("camara") == "Senadores"]
    out["todos"] = pols
    out["escolaridad_stats"] = education_service.generar_metricas(pols)
    return out


def get_mapa_capas(legislatura: int = 66) -> Dict[str, Any]:
    """Lee las 4 capas precalculadas desde SQLite para la legislatura solicitada."""
    target_leg = legislatura if legislatura in LEGISLATURAS_CATALOG else 66
    with db_store.connect() as conn:
        rows = conn.execute(
            "SELECT capa, estado_slug, partido_mayoria, resumen_json FROM mapa_capas WHERE legislatura = ?",
            (target_leg,),
        ).fetchall()

    por_capa: Dict[str, Dict[str, Any]] = {"gobernadores": {}, "alcaldias": {}, "congresos_locales": {}, "federal": {}}
    ranking_cnt: Dict[str, Dict[str, int]] = {"gobernadores": {}, "alcaldias": {}, "congresos_locales": {}, "federal": {}}
    for r in rows:
        capa = r["capa"]
        if capa in por_capa:
            por_capa[capa][r["estado_slug"]] = json.loads(r["resumen_json"])
            p_may = r["partido_mayoria"] or "Sin datos"
            ranking_cnt[capa][p_may] = ranking_cnt[capa].get(p_may, 0) + 1

    meta_leg = LEGISLATURAS_CATALOG.get(target_leg, LEGISLATURAS_CATALOG[66])
    return {
        "gobernadores": {
            "id": "gobernadores",
            "titulo": "Gobernadores y Jefatura de Gobierno",
            "badge": "Poder Ejecutivo Estatal (32)",
            "descripcion": "Titulares del Poder Ejecutivo Estatal en las 32 entidades federativas.",
            "icono": "bi-person-badge-fill",
            "estados": por_capa["gobernadores"],
            "fuerza_nacional": sorted(ranking_cnt["gobernadores"].items(), key=lambda x: x[1], reverse=True),
            "label_fuerza": "Gobiernos Estatales",
        },
        "alcaldias": {
            "id": "alcaldias",
            "titulo": "Alcaldías y Presidencias Municipales",
            "badge": "+2,470 Ayuntamientos",
            "descripcion": "Fuerza política predominante en los ayuntamientos y cabildos municipales.",
            "icono": "bi-building",
            "estados": por_capa["alcaldias"],
            "fuerza_nacional": sorted(ranking_cnt["alcaldias"].items(), key=lambda x: x[1], reverse=True),
            "label_fuerza": "Mayoría Municipal por Entidad",
        },
        "congresos_locales": {
            "id": "congresos_locales",
            "titulo": "Congresos de los Estados (Diputados Locales)",
            "badge": "32 Legislaturas Estatales",
            "descripcion": "Fuerza parlamentaria mayoritaria en las asambleas y legislaturas de los estados.",
            "icono": "bi-journal-bookmark-fill",
            "estados": por_capa["congresos_locales"],
            "fuerza_nacional": sorted(ranking_cnt["congresos_locales"].items(), key=lambda x: x[1], reverse=True),
            "label_fuerza": "Mayoría Parlamentaria Local",
        },
        "federal": {
            "id": "federal",
            "titulo": f"Congreso de la Unión ({meta_leg['romano']} Legislatura)",
            "badge": "San Lázaro & Senado",
            "descripcion": "Distribución de Diputados Federales y Senadores de la República.",
            "icono": "bi-bank",
            "estados": por_capa["federal"],
            "fuerza_nacional": sorted(ranking_cnt["federal"].items(), key=lambda x: x[1], reverse=True),
            "label_fuerza": "Primera Fuerza Federal",
        },
    }


def get_resumen_360_estados(legislatura: int = 66) -> Dict[str, Dict[str, Any]]:
    """Calcula radiografía multinivel de los 32 estados sin leer JSONs de disco."""
    capas = get_mapa_capas(legislatura)
    estados_cat = build_estados_base()
    with db_store.connect() as conn:
        exp_rows = conn.execute(
            "SELECT entidad_slug, tiene_transicion, grado_codigo FROM explorador_items"
        ).fetchall()
        fed_rows = conn.execute(
            "SELECT entidad_slug, camara FROM politicos_leg WHERE legislatura = ?",
            (legislatura,),
        ).fetchall()

    exp_stats: Dict[str, Dict[str, int]] = {}
    for r in exp_rows:
        es = r["entidad_slug"]
        st = exp_stats.setdefault(es, {"total": 0, "chap": 0, "sup": 0, "pos": 0})
        st["total"] += 1
        if r["tiene_transicion"]:
            st["chap"] += 1
        if r["grado_codigo"] in ("licenciatura", "maestria", "doctorado"):
            st["sup"] += 1
        if r["grado_codigo"] in ("maestria", "doctorado"):
            st["pos"] += 1

    fed_counts: Dict[str, Dict[str, int]] = {}
    for r in fed_rows:
        es = r["entidad_slug"]
        fc = fed_counts.setdefault(es, {"dip": 0, "sen": 0})
        if r["camara"] == "Senadores":
            fc["sen"] += 1
        else:
            fc["dip"] += 1

    resumen: Dict[str, Dict[str, Any]] = {}
    for slug, est_meta in estados_cat.items():
        gov = capas["gobernadores"]["estados"].get(slug, {})
        alc = capas["alcaldias"]["estados"].get(slug, {})
        cong_loc = capas["congresos_locales"]["estados"].get(slug, {})
        fed = capas["federal"]["estados"].get(slug, {})

        fc = fed_counts.get(slug, {"dip": 0, "sen": 0})
        total_fed = fc["dip"] + fc["sen"]
        alc_total = alc.get("total_representantes", 0)
        loc_total = cong_loc.get("total_representantes", 0)
        st = exp_stats.get(slug, {"total": 0, "chap": 0, "sup": 0, "pos": 0})
        tot_ev = st["total"]

        resumen[slug] = {
            "slug": slug,
            "nombre": est_meta["nombre"],
            "abbr": est_meta["abbr"],
            "total_cargos": (1 if gov.get("total_representantes") else 0) + alc_total + loc_total + total_fed,
            "total_evaluados": tot_ev,
            "gobernador": {
                "titular": gov.get("titular") or "Sin registro",
                "partido": gov.get("partido_mayoria") or "Sin datos",
                "color": gov.get("color_mayoria") or get_party_color("Sin datos"),
                "periodo": gov.get("periodo") or "",
            },
            "alcaldias": {
                "total": alc_total,
                "partido": alc.get("partido_mayoria") or "Sin datos",
                "color": alc.get("color_mayoria") or get_party_color("Sin datos"),
            },
            "congreso_local": {
                "total": loc_total,
                "partido": cong_loc.get("partido_mayoria") or "Sin datos",
                "color": cong_loc.get("color_mayoria") or get_party_color("Sin datos"),
            },
            "federal": {
                "total": total_fed,
                "diputados": fc["dip"],
                "senadores": fc["sen"],
                "partido": fed.get("partido_mayoria") or "Sin datos",
                "color": fed.get("color_mayoria") or get_party_color("Sin datos"),
            },
            "estudios": {
                "superiores_total": st["sup"],
                "superiores_pct": round((st["sup"] / tot_ev) * 100, 1) if tot_ev else 0.0,
                "posgrados_total": st["pos"],
                "posgrados_pct": round((st["pos"] / tot_ev) * 100, 1) if tot_ev else 0.0,
            },
            "chapulines": {
                "total": st["chap"],
                "pct": round((st["chap"] / tot_ev) * 100, 1) if tot_ev else 0.0,
                "fieles_total": max(0, tot_ev - st["chap"]),
            },
            "explorador_url": f"/explorador?entidad={slug}",
            "chapulines_url": f"/explorador?entidad={slug}&transicion=con_cambio",
            "estudios_url": f"/explorador?entidad={slug}&educacion=maestria",
            "alcaldias_url": f"/explorador?entidad={slug}&cargo=alcalde",
            "federal_url": f"/estados/{slug}",
        }
    return resumen
