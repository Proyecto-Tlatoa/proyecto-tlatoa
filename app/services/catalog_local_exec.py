"""Ingesta ejecutiva, municipal, local y pre-cálculo neutral de capas de mapa."""

import json
import logging
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable, Dict, Tuple

from app.services.catalog_sources import (
    LEGISLATURAS_CATALOG,
    build_estados_base,
    categorize_cargo,
    extract_leg_num,
    is_executive_mandate_active,
    load_historical_local_set,
    load_json_fast,
)
from app.services.party_utils import get_canonical_party_name, get_party_color, normalizar_entidad, slugify

logger = logging.getLogger(__name__)


def process_executive_and_municipal(
    cur: sqlite3.Cursor,
    data_dir: Path,
    seen_slugs: set,
    seen_exp: set,
    upsert_politico: Callable[[sqlite3.Cursor, set, Dict[str, Any]], bool],
    insert_explorador: Callable[[sqlite3.Cursor, set, Dict[str, Any]], None],
) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Counter], Dict[str, Dict[str, Any]]]:
    """Indexa presidentes, gobernadores, CDMX, alcaldes vigentes y congresos locales."""
    gov_active: Dict[str, Dict[str, Any]] = {}
    alc_conteo: Dict[str, Counter] = defaultdict(Counter)
    loc_conteo: Dict[str, Dict[str, Any]] = {}

    dir_ejec = data_dir / "ejecutivo"
    if dir_ejec.exists():
        pres_det_file = dir_ejec / "presidentes_detalle.json"
        if pres_det_file.exists():
            try:
                raw_pd = load_json_fast(pres_det_file)
                for p in raw_pd.get("presidentes", []):
                    nombre = (p.get("nombre_completo") or "").strip()
                    slug = f"{p.get('slug') or slugify(nombre)}-mexico"
                    partido = get_canonical_party_name(p.get("partido") or "Sin datos")
                    periodo = p.get("periodo") or ""
                    es_act = 1 if ("2030" in periodo or "2024–2030" in periodo or "2024-2030" in periodo) else 0
                    cargo = "Presidenta de los Estados Unidos Mexicanos" if "claudia" in slug else "Presidente de los Estados Unidos Mexicanos"
                    fuentes = p.get("fuentes_oficiales") or []
                    fuente = fuentes[0].get("url", "") if isinstance(fuentes, list) and fuentes else ""
                    upsert_politico(cur, seen_slugs, {
                        "slug": slug, "nombre_completo": nombre, "nombre_natural": nombre,
                        "partido": partido, "partido_color": get_party_color(partido),
                        "cargo": cargo, "categoria": "presidente", "nivel": "Federal",
                        "camara": "Ejecutivo Federal", "entidad": "México", "entidad_slug": "mexico",
                        "municipio": "", "legislatura": 66 if es_act else 0, "es_activo": es_act,
                        "principio_tipo": "mayoria", "licencia_tipo": "en_funciones" if es_act else "historico",
                        "es_reelecto": 0, "tiene_transicion": 0, "grado_academico": "Posgrado / Licenciatura",
                        "grado_codigo": "licenciatura", "disciplina": "Gobierno", "institucion_tipo": "publica",
                        "periodo": periodo, "foto_url": p.get("foto_url") or "", "fuente_url": fuente, "raw_json": p,
                    })
            except Exception as exc:
                logger.warning("Error leyendo presidentes_detalle.json: %s", exc)

        ejec_files = sorted(
            dir_ejec.glob("*.json"),
            key=lambda p: (
                0 if p.name.startswith("presidencia_") else (1 if p.name.startswith(("jefes_gobierno_", "gobernadores_")) else 2),
                p.name,
            ),
        )
        for ef in ejec_files:
            if ef.name == "presidentes_detalle.json":
                continue
            try:
                raw = load_json_fast(ef)
            except Exception as exc:
                logger.warning("Omitiendo %s: %s", ef.name, exc)
                continue
            if not isinstance(raw, dict):
                continue
            entidad = raw.get("entidad") or "México"
            ent_slug = normalizar_entidad(entidad) or "mexico"
            mandatarios = raw.get("mandatarios") or []
            for idx, m in enumerate(reversed(mandatarios)):
                if not isinstance(m, dict):
                    continue
                nombre = (m.get("nombre_completo") or m.get("nombre") or "").strip()
                if not nombre:
                    continue
                es_act = 1 if is_executive_mandate_active(ef.name, idx, m) else 0
                is_fed = ef.name.startswith("presidencia_") or raw.get("nivel") == "federal"
                cam_ej = "Ejecutivo Federal" if is_fed else "Ejecutivo Estatal"
                cargo_base = m.get("cargo_oficial") or ("Jefa de Gobierno de la Ciudad de México" if ent_slug == "ciudad-de-mexico" else f"Gobernador(a) de {entidad}")
                cargo = cargo_base if es_act else f"Ex {cargo_base}"
                partido = get_canonical_party_name(m.get("partido") or "Sin datos")
                slug = m.get("slug") or slugify(f"{nombre}-{entidad}")
                ini = str(m.get("fecha_inicio") or "")[:4]
                fin = str(m.get("fecha_conclusion") or "")[:4]
                periodo = f"{ini}–{fin}" if ini or fin else ""
                fuente = m.get("fuente_url") or (m.get("metadata") or {}).get("fuente_url") or raw.get("portal_oficial") or ""
                foto = m.get("foto_url") or m.get("foto_oficial_url") or ""

                upsert_politico(cur, seen_slugs, {
                    "slug": slug, "nombre_completo": nombre, "nombre_natural": nombre,
                    "partido": partido, "partido_color": get_party_color(partido),
                    "cargo": cargo, "categoria": categorize_cargo(cargo, cam_ej),
                    "nivel": "Federal" if is_fed else "Estatal", "camara": cam_ej,
                    "entidad": entidad, "entidad_slug": ent_slug, "municipio": "",
                    "legislatura": 66 if es_act else 0, "es_activo": es_act,
                    "principio_tipo": "mayoria", "licencia_tipo": "en_funciones" if es_act else "historico",
                    "es_reelecto": 0, "tiene_transicion": 0, "grado_academico": "Sin Registro",
                    "grado_codigo": "sin_registro", "disciplina": "-", "institucion_tipo": "no_determinada",
                    "periodo": periodo, "foto_url": foto, "fuente_url": fuente, "raw_json": m,
                })

                if es_act and not is_fed and ent_slug not in gov_active:
                    gov_active[ent_slug] = {
                        "titular": nombre, "cargo": cargo_base, "partido": partido,
                        "color": get_party_color(partido), "periodo": periodo,
                    }

                if not is_fed and idx == 0 and es_act:
                    insert_explorador(cur, seen_exp, {
                        "id": f"gob_{ent_slug}_{slug}", "slug": slug, "nombre": nombre,
                        "nombre_completo": nombre, "foto_url": foto, "nivel": "Estatal", "nivel_tipo": "estatal",
                        "cargo": cargo_base, "cargo_tipo": "gobernador", "entidad": entidad, "entidad_slug": ent_slug,
                        "municipio": "", "partido_actual": partido, "partido_actual_color": get_party_color(partido),
                        "partido_slug": slugify(partido), "transicion_lista": [partido], "tiene_transicion": False,
                        "transicion_texto": f"{partido} (Fiel)", "transicion_badges": [{"nombre": partido, "color": get_party_color(partido)}],
                        "principio_eleccion": "Elección Popular Directa", "principio_tipo": "mayoria",
                        "estatus_licencia": "En Funciones (Titular)", "licencia_tipo": "en_funciones",
                        "licencia_badge": "bg-success-subtle text-success border border-success-subtle",
                        "tiene_licencia": False, "es_suplente": False, "suplente_nombre": None, "suplente_slug": None,
                        "titular_nombre": None, "titular_slug": None, "es_reelecto": False,
                        "reeleccion_texto": "Primer Periodo", "asistencia_pct": None, "asistencia_pct_fmt": "-",
                        "asistencia_sesiones": "-", "asistencia_semaforo": "gris", "iniciativas_total": 0,
                        "grado_academico": "Sin Registro", "grado_codigo": "sin_registro", "disciplina": "-",
                        "comisiones_total": 0, "preside_comision": False, "presidencias_str": "",
                        "periodo": periodo or "2024–2030", "legislatura": 66, "es_actual": True,
                        "url": f"/politicos/{slug}", "fuente_url": fuente,
                    })

    alc_file = data_dir / "alcaldes" / "directorio_nacional_alcaldes_vigentes.json"
    if alc_file.exists():
        try:
            raw_alc = load_json_fast(alc_file)
            alcaldes = raw_alc.get("alcaldes") or {}
            items = alcaldes.values() if isinstance(alcaldes, dict) else alcaldes
            for a in items:
                if not isinstance(a, dict):
                    continue
                nombre = (a.get("nombre_completo") or a.get("nombre") or "").strip()
                if not nombre:
                    continue
                ent = a.get("entidad") or "México"
                ent_slug = normalizar_entidad(ent)
                mun = (a.get("municipio") or "").strip()
                slug = a.get("slug") or slugify(f"{nombre}-{mun}-{ent}")
                raw_p = a.get("partido")
                if ent_slug == "oaxaca" and (not raw_p or "UYC" in str(raw_p).upper() or str(raw_p).strip() in ("Sin Partido", "")):
                    partido = "Usos y Costumbres (SNI)"
                else:
                    partido = get_canonical_party_name(raw_p or "Sin datos")
                if ent_slug:
                    alc_conteo[ent_slug][partido] += 1
                cargo = a.get("tipo_cargo") or (f"Presidente(a) Municipal de {mun}" if mun else "Presidente(a) Municipal")
                fuente = (a.get("metadata") or {}).get("fuente_url") or ""
                if "github.com/emagar" in fuente and "INAFED" in fuente:
                    fuente = ""

                upsert_politico(cur, seen_slugs, {
                    "slug": slug, "nombre_completo": nombre, "nombre_natural": nombre,
                    "partido": partido, "partido_color": get_party_color(partido),
                    "cargo": cargo, "categoria": "alcalde", "nivel": "Municipal",
                    "camara": "Municipal", "entidad": ent, "entidad_slug": ent_slug,
                    "municipio": mun, "legislatura": 66, "es_activo": 1,
                    "principio_tipo": "mayoria", "licencia_tipo": "en_funciones",
                    "es_reelecto": 1 if a.get("reeleccion") else 0, "tiene_transicion": 0,
                    "grado_academico": "Sin Registro", "grado_codigo": "sin_registro",
                    "disciplina": "-", "institucion_tipo": "no_determinada",
                    "periodo": a.get("periodo") or "2024–2027", "foto_url": a.get("foto_url") or "",
                    "fuente_url": fuente, "raw_json": a,
                })
                insert_explorador(cur, seen_exp, {
                    "id": f"alcalde_{a.get('cvegeo') or slug}", "slug": slug, "nombre": nombre,
                    "nombre_completo": nombre, "foto_url": a.get("foto_url") or "", "nivel": "Municipal", "nivel_tipo": "municipal",
                    "cargo": cargo, "cargo_tipo": "alcalde", "entidad": ent, "entidad_slug": ent_slug,
                    "municipio": mun, "partido_actual": partido, "partido_actual_color": get_party_color(partido),
                    "partido_slug": slugify(partido), "transicion_lista": [partido], "tiene_transicion": False,
                    "transicion_texto": f"{partido} (Fiel)", "transicion_badges": [{"nombre": partido, "color": get_party_color(partido)}],
                    "principio_eleccion": "Mayoría Relativa", "principio_tipo": "mayoria",
                    "estatus_licencia": "En Funciones (Titular)", "licencia_tipo": "en_funciones",
                    "licencia_badge": "bg-success-subtle text-success border border-success-subtle",
                    "tiene_licencia": False, "es_suplente": False, "suplente_nombre": None, "suplente_slug": None,
                    "titular_nombre": None, "titular_slug": None, "es_reelecto": bool(a.get("reeleccion")),
                    "reeleccion_texto": "Reelecto Consecutivo" if a.get("reeleccion") else "Primer Periodo",
                    "asistencia_pct": None, "asistencia_pct_fmt": "-", "asistencia_sesiones": "-",
                    "asistencia_semaforo": "gris", "iniciativas_total": 0,
                    "grado_academico": "Sin Registro", "grado_codigo": "sin_registro", "disciplina": "-",
                    "comisiones_total": 0, "preside_comision": False, "presidencias_str": "",
                    "periodo": a.get("periodo") or "2024–2027", "legislatura": 0, "es_actual": True,
                    "url": f"/politicos/{slug}", "fuente_url": fuente,
                })
        except Exception as exc:
            logger.warning("Error procesando alcaldes: %s", exc)

    historical = load_historical_local_set()
    local_files = sorted(
        [p for p in data_dir.glob("congreso_*_leg_*.json") if not p.name.startswith("congreso_union_")],
        key=lambda p: (0 if f"json/{p.name}" not in historical else 1, -extract_leg_num(p)),
    )
    for cf in local_files:
        try:
            c_data = load_json_fast(cf)
            dips = (c_data.get("legisladores") or c_data.get("diputados") or c_data.get("integrantes") or []) if isinstance(c_data, dict) else c_data
            meta_ent = (c_data.get("metadata") or {}).get("entidad") or c_data.get("entidad") or "Congreso Local" if isinstance(c_data, dict) else "Congreso Local"
            es_act = 1 if f"json/{cf.name}" not in historical else 0
            ent_slug_f = normalizar_entidad(meta_ent)
            if es_act and ent_slug_f and ent_slug_f not in loc_conteo and dips:
                c = Counter(get_canonical_party_name(d.get("partido") or "Sin datos") for d in dips if isinstance(d, dict))
                loc_conteo[ent_slug_f] = {"leg": extract_leg_num(cf), "total": len(dips), "conteo": dict(c.most_common())}
            for d in dips or []:
                if not isinstance(d, dict):
                    continue
                nombre = (d.get("nombre_completo") or d.get("nombre") or "").strip()
                if not nombre:
                    continue
                ent = d.get("entidad") or meta_ent
                ent_slug = normalizar_entidad(ent)
                partido = get_canonical_party_name(d.get("partido") or "Sin datos")
                slug = d.get("slug") or slugify(nombre)
                cargo = f"Diputado(a) Local ({ent})" if ent != "Congreso Local" else "Diputado(a) Local"
                fuente = d.get("fuente_url") or (d.get("metadata") or {}).get("fuente_url") or ""
                upsert_politico(cur, seen_slugs, {
                    "slug": slug, "nombre_completo": nombre, "nombre_natural": nombre,
                    "partido": partido, "partido_color": get_party_color(partido),
                    "cargo": cargo, "categoria": "diputado_local", "nivel": "Estatal",
                    "camara": "Congreso Local", "entidad": ent, "entidad_slug": ent_slug,
                    "municipio": "", "legislatura": extract_leg_num(cf), "es_activo": es_act,
                    "principio_tipo": "mayoria", "licencia_tipo": "en_funciones" if es_act else "historico",
                    "es_reelecto": 0, "tiene_transicion": 0, "grado_academico": "Sin Registro",
                    "grado_codigo": "sin_registro", "disciplina": "-", "institucion_tipo": "no_determinada",
                    "periodo": "2024–2027" if es_act else "Histórico",
                    "foto_url": d.get("foto_oficial_url") or d.get("foto_url") or "",
                    "fuente_url": fuente, "raw_json": d,
                })
        except Exception as exc:
            logger.warning("Omitiendo %s: %s", cf.name, exc)

    # 5. Historico multinivel para Explorador (congresos locales y alcaldias previas)
    multi_file = data_dir / "indice_cargos_multinivel.json"
    if multi_file.exists():
        try:
            raw_m = load_json_fast(multi_file)
            for p_slug, hitos in (raw_m.get("indice") or {}).items():
                row_p = cur.execute(
                    "SELECT nombre_completo, nombre_natural, grado_academico, grado_codigo, disciplina, foto_url FROM politicos WHERE slug = ?",
                    (p_slug,),
                ).fetchone()
                base_nom = row_p[0] if row_p else p_slug.replace("-", " ").title()
                nat_nom = row_p[1] if row_p else base_nom
                grado_lbl = row_p[2] if row_p else "Sin Registro"
                grado_cod = row_p[3] if row_p else "sin_registro"
                disc_lbl = row_p[4] if row_p else "-"
                foto_u = row_p[5] if row_p else ""
                for hito in hitos or []:
                    h_niv = hito.get("nivel")
                    if h_niv in ("legislativo_federal", "ejecutivo_estatal"):
                        continue
                    h_ent = hito.get("entidad") or "México"
                    h_ent_s = normalizar_entidad(h_ent) or slugify(h_ent)
                    h_mun = hito.get("municipio") or ""
                    del_ano = hito.get("del_ano") or 0
                    canon_k = f"hist_mun_{h_ent_s}_{slugify(h_mun)}_{del_ano}" if h_niv == "municipal" else f"hist_loc_{h_ent_s}_{del_ano}_{'-'.join(sorted(p_slug.split('-')))}"
                    h_p = get_canonical_party_name(hito.get("partido") or "Sin datos")
                    insert_explorador(cur, seen_exp, {
                        "id": canon_k, "slug": p_slug, "nombre": nat_nom, "nombre_completo": base_nom,
                        "foto_url": foto_u, "nivel": "Municipal" if h_niv == "municipal" else "Estatal",
                        "nivel_tipo": "municipal" if h_niv == "municipal" else "estatal",
                        "cargo": hito.get("cargo") or "", "cargo_tipo": "alcalde" if h_niv == "municipal" else "diputado_local",
                        "entidad": h_ent, "entidad_slug": h_ent_s, "municipio": h_mun,
                        "partido_actual": h_p, "partido_actual_color": get_party_color(h_p), "partido_slug": slugify(h_p),
                        "transicion_lista": [h_p], "tiene_transicion": False, "transicion_texto": f"{h_p} (Fiel)",
                        "transicion_badges": [{"nombre": h_p, "color": get_party_color(h_p)}],
                        "principio_eleccion": "Elección Popular Directa", "principio_tipo": "mayoria",
                        "estatus_licencia": "Histórico / Concluido", "licencia_tipo": "historico",
                        "licencia_badge": "bg-secondary-subtle text-secondary border",
                        "tiene_licencia": False, "es_suplente": False, "suplente_nombre": None, "suplente_slug": None,
                        "titular_nombre": None, "titular_slug": None, "es_reelecto": False,
                        "reeleccion_texto": "Mandato Registrado", "asistencia_pct": None, "asistencia_pct_fmt": "-",
                        "asistencia_sesiones": "-", "asistencia_semaforo": "gris", "iniciativas_total": 0,
                        "grado_academico": grado_lbl, "grado_codigo": grado_cod, "disciplina": disc_lbl,
                        "comisiones_total": 0, "preside_comision": False, "presidencias_str": "",
                        "periodo": hito.get("periodo") or "Histórico", "legislatura": 0, "es_actual": False,
                        "url": f"/politicos/{p_slug}", "fuente_url": hito.get("fuente") or "",
                    })
        except Exception as exc:
            logger.warning("Error procesando indice_cargos_multinivel.json: %s", exc)

    return gov_active, alc_conteo, loc_conteo


def populate_map_layers(
    cur: sqlite3.Cursor,
    fed_conteo_por_leg: Dict[int, Dict[str, Counter]],
    gov_active: Dict[str, Dict[str, Any]],
    alc_conteo: Dict[str, Counter],
    loc_conteo: Dict[str, Dict[str, Any]],
) -> None:
    """Precalcula las 4 capas del mapa por legislatura con fallback neutral ('Sin datos')."""
    estados = build_estados_base()
    for leg_num in LEGISLATURAS_CATALOG:
        for slug, est in estados.items():
            g = gov_active.get(slug)
            gov_p = g["partido"] if g else "Sin datos"
            gov_c = g["color"] if g else get_party_color("Sin datos")
            gov_res = {
                "slug": slug, "nombre": est["nombre"], "abbr": est["abbr"],
                "titular": g["titular"] if g else "Sin registro",
                "cargo": g["cargo"] if g else ("Jefa de Gobierno" if slug == "ciudad-de-mexico" else "Gobernador(a) Constitucional"),
                "periodo": g["periodo"] if g else "",
                "partido_mayoria": gov_p, "color_mayoria": gov_c, "total_representantes": 1 if g else 0,
                "subtitulo_card": "Poder Ejecutivo Estatal",
                "mayoria_label": f"Mandato Constitucional {g['periodo']}" if (g and g["periodo"]) else "Sin datos registrados",
                "conteo_partidos": {gov_p: 1} if g else {},
                "boton_url": f"/politicos?q={slugify(g['titular'])}" if g else f"/estados/{slug}",
                "boton_text": f"Ver perfil de {g['titular']}" if g else f"Explorar {est['nombre']}",
            }
            cur.execute(
                "INSERT OR REPLACE INTO mapa_capas VALUES (?, 'gobernadores', ?, ?, ?, ?, ?, ?)",
                (leg_num, slug, est["nombre"], gov_p, gov_c, gov_res["total_representantes"], json.dumps(gov_res, ensure_ascii=False)),
            )

            a_cnt = dict(alc_conteo.get(slug, Counter()).most_common())
            alc_p = next(iter(a_cnt), "Sin datos")
            alc_c = get_party_color(alc_p)
            alc_tot = sum(a_cnt.values())
            alc_res = {
                "slug": slug, "nombre": est["nombre"], "abbr": est["abbr"],
                "partido_mayoria": alc_p, "color_mayoria": alc_c, "total_representantes": alc_tot,
                "subtitulo_card": f"{alc_tot} alcaldías y presidencias municipales",
                "mayoria_label": f"{a_cnt.get(alc_p, 0)} de {alc_tot} municipios" if alc_tot else "Sin datos municipales",
                "conteo_partidos": a_cnt,
                "boton_url": f"/explorador?nivel=municipal&entidad={slug}",
                "boton_text": f"Explorar alcaldías de {est['nombre']}",
            }
            cur.execute(
                "INSERT OR REPLACE INTO mapa_capas VALUES (?, 'alcaldias', ?, ?, ?, ?, ?, ?)",
                (leg_num, slug, est["nombre"], alc_p, alc_c, alc_tot, json.dumps(alc_res, ensure_ascii=False)),
            )

            l_info = loc_conteo.get(slug)
            l_cnt = l_info["conteo"] if l_info else {}
            loc_p = next(iter(l_cnt), "Sin datos")
            loc_c = get_party_color(loc_p)
            loc_tot = l_info["total"] if l_info else 0
            loc_res = {
                "slug": slug, "nombre": est["nombre"], "abbr": est["abbr"],
                "partido_mayoria": loc_p, "color_mayoria": loc_c, "total_representantes": loc_tot,
                "subtitulo_card": f"{loc_tot} diputados locales" if loc_tot else "Congreso Local sin datos",
                "mayoria_label": f"{l_cnt.get(loc_p, 0)} de {loc_tot} curules locales" if loc_tot else "Sin datos registrados",
                "conteo_partidos": l_cnt,
                "boton_url": f"/explorador?nivel=estatal&entidad={slug}",
                "boton_text": f"Ver diputados locales de {est['nombre']}",
            }
            cur.execute(
                "INSERT OR REPLACE INTO mapa_capas VALUES (?, 'congresos_locales', ?, ?, ?, ?, ?, ?)",
                (leg_num, slug, est["nombre"], loc_p, loc_c, loc_tot, json.dumps(loc_res, ensure_ascii=False)),
            )

            f_cnt = dict(fed_conteo_por_leg.get(leg_num, {}).get(slug, Counter()).most_common())
            fed_p = next(iter(f_cnt), "Sin datos")
            fed_c = get_party_color(fed_p)
            fed_tot = sum(f_cnt.values())
            fed_res = {
                "slug": slug, "nombre": est["nombre"], "abbr": est["abbr"],
                "partido_mayoria": fed_p, "color_mayoria": fed_c, "total_representantes": fed_tot,
                "subtitulo_card": f"{fed_tot} representantes federales",
                "mayoria_label": f"{f_cnt.get(fed_p, 0)} de {fed_tot} curules federales" if fed_tot else "Sin datos registrados",
                "conteo_partidos": f_cnt,
                "boton_url": f"/estados/{slug}" + (f"?leg={leg_num}" if leg_num != 66 else ""),
                "boton_text": f"Ver los {fed_tot} legisladores",
            }
            cur.execute(
                "INSERT OR REPLACE INTO mapa_capas VALUES (?, 'federal', ?, ?, ?, ?, ?, ?)",
                (leg_num, slug, est["nombre"], fed_p, fed_c, fed_tot, json.dumps(fed_res, ensure_ascii=False)),
            )
