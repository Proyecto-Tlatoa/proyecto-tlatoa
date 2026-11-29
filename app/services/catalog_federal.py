"""Ingesta de Congreso Federal (legisladores LXVI–LVII, comisiones e iniciativas)."""

import json
import logging
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable, Dict, List, Tuple

from app.services.catalog_sources import (
    LEGISLATURAS_CATALOG,
    categorize_cargo,
    load_asistencias_iniciativas,
    load_json_fast,
    process_timeline_and_education,
    resolve_local_photo,
)
from app.services.education_service import education_service
from app.services.party_utils import (
    calcular_edad,
    formatear_nombre_natural,
    get_canonical_party_name,
    get_party_color,
    normalizar_entidad,
    normalize_text,
    slugify,
)

logger = logging.getLogger(__name__)


def process_federal(
    cur: sqlite3.Cursor,
    data_dir: Path,
    seen_slugs: set,
    seen_exp: set,
    upsert_politico: Callable[[sqlite3.Cursor, set, Dict[str, Any]], bool],
    insert_explorador: Callable[[sqlite3.Cursor, set, Dict[str, Any]], None],
) -> Dict[int, Dict[str, Counter]]:
    """Indexa legisladores federales (LVII–LXVI), comisiones y métricas del Explorador."""
    asistencias, iniciativas_idx = load_asistencias_iniciativas(data_dir)
    fed_conteo_por_leg: Dict[int, Dict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
    mandatos_by_slug: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    comisiones_by_leg: Dict[int, Dict[str, Dict[str, Any]]] = defaultdict(dict)
    comisiones_master: Dict[str, Dict[str, Any]] = {}
    fed_66_records: List[Dict[str, Any]] = []

    for leg_num in sorted(LEGISLATURAS_CATALOG.keys(), reverse=True):
        files: List[Path] = []
        consolidado = data_dir / f"congreso_union_leg_{leg_num}.json"
        if consolidado.exists():
            files.append(consolidado)
        files.extend(sorted(data_dir.glob(f"legisladores_entidad_*_leg_{leg_num}.json")))

        dedup_leg = set()
        for fp in files:
            try:
                if fp.stat().st_size < 200:
                    continue
                raw = load_json_fast(fp)
            except Exception as exc:
                logger.warning("Omitiendo %s: %s", fp.name, exc)
                continue
            if not isinstance(raw, dict):
                continue

            for camara, lista in (("Diputados", raw.get("diputados", [])), ("Senadores", raw.get("senadores", []))):
                for leg in lista or []:
                    if not isinstance(leg, dict):
                        continue
                    nombre = (leg.get("nombre_completo") or leg.get("nombre") or "").strip()
                    if not nombre:
                        continue
                    ref = str(leg.get("referencia_sil") or "")
                    dedup_key = f"{ref}_{nombre}_{camara}"
                    if dedup_key in dedup_leg:
                        continue
                    dedup_leg.add(dedup_key)

                    slug = leg.get("slug") or slugify(nombre)
                    leg["slug"] = slug
                    leg["legislatura"] = leg_num
                    leg["camara"] = camara
                    ent_raw = leg.get("entidad") or "Nacional"
                    ent_slug = normalizar_entidad(ent_raw)
                    if ent_slug == "ciudad-de-mexico" and ("Distrito Federal" in ent_raw or "DF" in ent_raw):
                        leg["entidad"] = "Ciudad de México"
                    leg["entidad_slug"] = ent_slug
                    leg["nombre_natural"] = formatear_nombre_natural(nombre)
                    leg["edad"] = calcular_edad(leg.get("fecha_nacimiento"))

                    tipo_cargo = leg.get("tipo_cargo") or "Propietario"
                    leg["tiene_licencia"] = (
                        "Licencia" in tipo_cargo
                        or (leg.get("metadata") or {}).get("estatus_licencia") == "Con Licencia"
                        or bool(leg.get("licencias"))
                    )
                    hist = process_timeline_and_education(leg)
                    leg["linea_tiempo"] = hist["linea_tiempo"]
                    leg["escolaridad_items"] = hist["escolaridad_items"]
                    perfil_acad = education_service.clasificar_politico(leg)
                    leg["perfil_academico"] = perfil_acad

                    asist_info = asistencias.get(slug)
                    if asist_info:
                        pct = float(asist_info.get("porcentaje", 0))
                        leg["asistencia_kpi"] = {
                            "porcentaje": pct,
                            "asistencias": asist_info.get("asistencias", 0),
                            "faltas": asist_info.get("faltas", 0),
                            "total_sesiones": asist_info.get("total_sesiones", 0),
                            "semaforo": "verde" if pct >= 90 else ("amarillo" if pct >= 75 else "rojo"),
                        }

                    leg["iniciativas"] = iniciativas_idx.get(slugify(nombre), [])
                    foto_url, tiene_foto_local = resolve_local_photo(ref, leg.get("foto_local_path"), leg.get("foto_oficial_url"))
                    leg["foto_url"] = foto_url
                    leg["tiene_foto_local"] = tiene_foto_local

                    partido_can = get_canonical_party_name(leg.get("partido") or "Sin Partido")
                    if ent_slug:
                        fed_conteo_por_leg[leg_num][ent_slug][partido_can] += 1

                    romano = LEGISLATURAS_CATALOG[leg_num]["romano"]
                    periodo = LEGISLATURAS_CATALOG[leg_num]["periodo_senado" if camara == "Senadores" else "periodo"]
                    mandatos_by_slug[slug].append({
                        "legislatura": leg_num, "romano": romano, "periodo": periodo,
                        "camara": camara, "partido": leg.get("partido") or "Sin Partido",
                        "principio_eleccion": leg.get("principio_eleccion") or "Mayoría Relativa",
                        "entidad": leg.get("entidad") or "Nacional",
                    })

                    cur.execute(
                        "INSERT OR IGNORE INTO politicos_leg (legislatura, slug, camara, entidad_slug, partido, datos_json) VALUES (?, ?, ?, ?, ?, ?)",
                        (leg_num, slug, camara, ent_slug, partido_can, json.dumps(leg, ensure_ascii=False)),
                    )

                    for com in leg.get("comisiones") or []:
                        c_nombre = (com.get("comision") or com.get("nombre") or "").strip()
                        if not c_nombre:
                            continue
                        c_slug = slugify(c_nombre)
                        com["slug"] = c_slug
                        m_rec = {
                            "nombre_completo": nombre, "slug": slug, "referencia_sil": ref,
                            "partido": partido_can, "foto_oficial_url": leg.get("foto_oficial_url"),
                            "foto_local_path": leg.get("foto_local_path"), "foto_url": foto_url,
                            "puesto": com.get("puesto") or "Integrante", "camara": camara,
                            "entidad": leg.get("entidad") or "", "legislatura": leg_num, "romano": romano,
                        }
                        comisiones_by_leg[leg_num].setdefault(
                            c_slug, {"nombre": c_nombre, "slug": c_slug, "camara": camara, "integrantes": []}
                        )["integrantes"].append(m_rec)
                        comisiones_master.setdefault(
                            c_slug, {"nombre": c_nombre, "slug": c_slug, "camara": camara, "integrantes": []}
                        )["integrantes"].append(m_rec)

                    if leg_num == 66:
                        fed_66_records.append(leg)
                    else:
                        cargo_lbl = "Senador(a) de la República" if camara == "Senadores" else "Diputado(a) Federal"
                        fuente = f"https://sil.gobernacion.gob.mx/Librerias/pp_PerfilLegislador.php?Referencia={ref}" if ref else ""
                        upsert_politico(cur, seen_slugs, {
                            "slug": slug, "nombre_completo": nombre, "nombre_natural": leg["nombre_natural"],
                            "partido": partido_can, "partido_color": get_party_color(partido_can),
                            "cargo": cargo_lbl, "categoria": categorize_cargo(cargo_lbl, camara),
                            "nivel": "Federal", "camara": camara, "entidad": leg.get("entidad") or "Nacional",
                            "entidad_slug": ent_slug, "municipio": leg.get("distrito") or "",
                            "legislatura": leg_num, "es_activo": 0, "principio_tipo": "mayoria",
                            "licencia_tipo": "historico", "es_reelecto": 0, "tiene_transicion": 0,
                            "grado_academico": perfil_acad["grado_info"]["label"],
                            "grado_codigo": perfil_acad["grado_maximo"],
                            "disciplina": perfil_acad["disciplina_principal"],
                            "institucion_tipo": perfil_acad["institucion_resumen"]["tipo_predominante"],
                            "periodo": periodo, "foto_url": foto_url, "fuente_url": fuente, "raw_json": leg,
                        })

    for leg in fed_66_records:
        slug = leg["slug"]
        mandatos = mandatos_by_slug.get(slug, [])
        leg["mandatos_historicos"] = mandatos
        legs_set = {m["legislatura"] for m in mandatos}
        partidos_cron = [get_canonical_party_name(m["partido"]) for m in sorted(mandatos, key=lambda x: x["legislatura"]) if m.get("partido")]
        dedup_p: List[str] = []
        for p_n in partidos_cron:
            if p_n not in ("Sin Partido", "Independiente", "Sin datos") and (not dedup_p or dedup_p[-1] != p_n):
                dedup_p.append(p_n)
        partido_can = get_canonical_party_name(leg.get("partido") or "Sin Partido")
        if not dedup_p:
            dedup_p = [partido_can]
        tiene_trans = len(dedup_p) > 1
        es_reelecto = 66 in legs_set and 65 in legs_set
        camara = leg["camara"]
        cargo_lbl = "Senador(a) de la República" if camara == "Senadores" else "Diputado(a) Federal"
        ref = str(leg.get("referencia_sil") or "")
        fuente = f"https://sil.gobernacion.gob.mx/Librerias/pp_PerfilLegislador.php?Referencia={ref}" if ref else ""
        pe_low = normalize_text(leg.get("principio_eleccion") or "")
        p_tipo = "plurinominal" if ("proporcional" in pe_low or "pluri" in pe_low) else ("primera_minoria" if "primera minor" in pe_low else "mayoria")
        lic_tipo = "con_licencia" if leg["tiene_licencia"] else ("suplente" if "suplente" in str(leg.get("tipo_cargo", "")).lower() else "en_funciones")
        perfil_acad = leg["perfil_academico"]
        periodo = LEGISLATURAS_CATALOG[66]["periodo_senado" if camara == "Senadores" else "periodo"]

        upsert_politico(cur, seen_slugs, {
            "slug": slug, "nombre_completo": leg["nombre_completo"], "nombre_natural": leg["nombre_natural"],
            "partido": partido_can, "partido_color": get_party_color(partido_can),
            "cargo": cargo_lbl, "categoria": categorize_cargo(cargo_lbl, camara),
            "nivel": "Federal", "camara": camara, "entidad": leg.get("entidad") or "Nacional",
            "entidad_slug": leg["entidad_slug"], "municipio": leg.get("distrito") or "",
            "legislatura": 66, "es_activo": 1, "principio_tipo": p_tipo, "licencia_tipo": lic_tipo,
            "es_reelecto": 1 if es_reelecto else 0, "tiene_transicion": 1 if tiene_trans else 0,
            "grado_academico": perfil_acad["grado_info"]["label"],
            "grado_codigo": perfil_acad["grado_maximo"],
            "disciplina": perfil_acad["disciplina_principal"],
            "institucion_tipo": perfil_acad["institucion_resumen"]["tipo_predominante"],
            "periodo": periodo, "foto_url": leg["foto_url"], "fuente_url": fuente, "raw_json": leg,
        })

        insert_explorador(cur, seen_exp, {
            "id": slug, "slug": slug, "nombre": leg["nombre_natural"], "nombre_completo": leg["nombre_completo"],
            "foto_url": leg["foto_url"], "nivel": "Federal", "nivel_tipo": "federal",
            "cargo": cargo_lbl, "cargo_tipo": "senador" if camara == "Senadores" else "diputado_federal",
            "entidad": leg.get("entidad") or "México", "entidad_slug": leg["entidad_slug"],
            "municipio": leg.get("distrito") or "", "partido_actual": partido_can,
            "partido_actual_color": get_party_color(partido_can), "partido_slug": slugify(partido_can),
            "transicion_lista": dedup_p, "tiene_transicion": tiene_trans,
            "transicion_texto": " ➔ ".join(dedup_p) if tiene_trans else f"{dedup_p[0]} (Fiel)",
            "transicion_badges": [{"nombre": pn, "color": get_party_color(pn)} for pn in dedup_p],
            "principio_eleccion": leg.get("principio_eleccion") or "Mayoría Relativa",
            "principio_tipo": p_tipo,
            "estatus_licencia": "Con Licencia" if lic_tipo == "con_licencia" else ("Suplente en Funciones" if lic_tipo == "suplente" else "En Funciones (Titular)"),
            "licencia_tipo": lic_tipo,
            "licencia_badge": "bg-warning-subtle text-warning-emphasis border border-warning-subtle" if lic_tipo == "con_licencia" else ("bg-purple-subtle text-purple border" if lic_tipo == "suplente" else "bg-success-subtle text-success border border-success-subtle"),
            "tiene_licencia": leg["tiene_licencia"], "es_suplente": lic_tipo == "suplente",
            "suplente_nombre": leg.get("suplente_nombre"),
            "suplente_slug": slugify(leg["suplente_nombre"]) if leg.get("suplente_nombre") else None,
            "titular_nombre": (leg.get("metadata") or {}).get("titular_nombre") or leg.get("titular_nombre"),
            "titular_slug": slugify((leg.get("metadata") or {}).get("titular_nombre") or leg.get("titular_nombre") or "") or None,
            "es_reelecto": es_reelecto, "reeleccion_texto": "Reelecto (LXV ➔ LXVI)" if es_reelecto else "Primer Periodo",
            "asistencia_pct": (leg.get("asistencia_kpi") or {}).get("porcentaje"),
            "asistencia_pct_fmt": f"{round(leg['asistencia_kpi']['porcentaje'], 1)}%" if leg.get("asistencia_kpi") else "Sin registro",
            "asistencia_sesiones": f"{leg['asistencia_kpi'].get('asistencias', 0)}/{leg['asistencia_kpi'].get('total_sesiones', 0)}" if leg.get("asistencia_kpi") else "-",
            "asistencia_semaforo": (leg.get("asistencia_kpi") or {}).get("semaforo", "gris"),
            "iniciativas_total": len(leg.get("iniciativas") or []),
            "grado_academico": perfil_acad["grado_info"]["label"],
            "grado_codigo": perfil_acad["grado_maximo"],
            "disciplina": perfil_acad["disciplina_principal"],
            "comisiones_total": len(leg.get("comisiones") or []),
            "preside_comision": any("President" in (c.get("puesto") or "") for c in (leg.get("comisiones") or [])),
            "presidencias_str": ", ".join(c.get("comision") or c.get("nombre") or "" for c in (leg.get("comisiones") or []) if "President" in (c.get("puesto") or "")),
            "periodo": periodo, "legislatura": 66, "es_actual": True,
            "url": f"/politicos/{slug}", "fuente_url": fuente,
        })

    for leg_num, com_dict in comisiones_by_leg.items():
        for c_slug, com in com_dict.items():
            cur.execute(
                "INSERT OR REPLACE INTO comisiones (legislatura, slug, nombre, camara, total_integrantes, datos_json) VALUES (?, ?, ?, ?, ?, ?)",
                (leg_num, c_slug, com["nombre"], com["camara"], len(com["integrantes"]), json.dumps(com, ensure_ascii=False)),
            )
    for c_slug, com in comisiones_master.items():
        cur.execute(
            "INSERT OR REPLACE INTO comisiones (legislatura, slug, nombre, camara, total_integrantes, datos_json) VALUES (?, ?, ?, ?, ?, ?)",
            (0, c_slug, com["nombre"], com["camara"], len(com["integrantes"]), json.dumps(com, ensure_ascii=False)),
        )

    return fed_conteo_por_leg
