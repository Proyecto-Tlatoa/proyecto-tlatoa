"""Servicio modular de consulta de políticos, perfiles y directorios paginados."""

import json
import re
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.security import resolve_safe_path
from app.services.catalog_sources import LEGISLATURAS_CATALOG, resolve_local_photo
from app.services.db_store import db_store
from app.services.education_service import education_service
from app.services.party_utils import (
    formatear_nombre_natural,
    get_canonical_party_name,
    get_party_color,
    normalizar_entidad,
    normalize_text,
    slugify,
)

_TRAILING_DIGITS_RE = re.compile(r"-\d+$")


def _safe_flat_rel_summary(row: Any) -> Dict[str, Any]:
    """Construye resumen plano no-recursivo para evitar referencias circulares."""
    return {
        "slug": row["slug"],
        "nombre_completo": row["nombre_completo"],
        "nombre_natural": row["nombre_natural"],
        "partido": row["partido"],
        "camara": row["camara"],
        "entidad": row["entidad"],
        "foto_url": row["foto_url"],
    }


def _row_to_director_item(row: Any) -> Dict[str, Any]:
    raw = json.loads(row["datos_json"]) if row["datos_json"] else {}
    cargo_act = row["cargo"]
    es_activo = bool(row["es_activo"])
    leg_num = int(row["legislatura"] or 0)
    romano = LEGISLATURAS_CATALOG.get(leg_num, {}).get("romano", str(leg_num) if leg_num else "Constitucional")
    cargo_resumen = (
        f"{cargo_act} • {romano} Legislatura" if leg_num
        else f"{cargo_act} • {row['periodo'] or 'Vigente'}"
    )
    roles_flags = {
        "senador": row["categoria"] == "senador",
        "diputado_federal": row["categoria"] == "diputado_federal",
        "diputado_local": row["categoria"] == "diputado_local",
        "alcalde": row["categoria"] == "alcalde",
        "edil": False,
        "gobernador": row["categoria"] == "gobernador",
    }
    badges = []
    if roles_flags["senador"]:
        badges.append({"label": "Senador", "icono": "bi-bank", "tipo": "senador", "badge_class": "bg-info-subtle text-info-emphasis border border-info-subtle"})
    elif roles_flags["diputado_federal"]:
        badges.append({"label": "Dip. Federal", "icono": "bi-building", "tipo": "diputado_federal", "badge_class": "bg-primary-subtle text-primary border border-primary-subtle"})
    elif roles_flags["diputado_local"]:
        badges.append({"label": "Dip. Local", "icono": "bi-geo-alt", "tipo": "diputado_local", "badge_class": "bg-secondary-subtle text-secondary border border-secondary-subtle"})
    elif roles_flags["alcalde"]:
        lbl = f"Alcalde • {row['municipio']}" if row["municipio"] else "Alcalde"
        badges.append({"label": lbl, "icono": "bi-houses", "tipo": "alcalde", "badge_class": "bg-warning-subtle text-warning-emphasis border border-warning-subtle"})
    elif roles_flags["gobernador"]:
        badges.append({"label": "Gobernador", "icono": "bi-shield-shaded", "tipo": "gobernador", "badge_class": "bg-danger-subtle text-danger border border-danger-subtle"})

    perfil_acad = raw.get("perfil_academico") or education_service.clasificar_politico(raw or {"nombre_completo": row["nombre_completo"]})
    grado_cod = perfil_acad.get("grado_maximo", row["grado_codigo"])
    return {
        "slug": row["slug"],
        "nombre_completo": row["nombre_completo"],
        "nombre_natural": row["nombre_natural"],
        "partido": row["partido"],
        "partido_slug": row["partido_slug"],
        "partido_color": row["partido_color"],
        "cargo": cargo_act,
        "categoria": row["categoria"],
        "camara": row["camara"],
        "entidad": row["entidad"],
        "entidad_slug": row["entidad_slug"],
        "municipio_alcalde": row["municipio"] or "",
        "legislatura": leg_num,
        "legislaturas_lista": [leg_num] if leg_num else [],
        "es_activo": es_activo,
        "cargo_resumen": cargo_resumen,
        "foto_url": row["foto_url"],
        "fuente_url": row["fuente_url"],
        "roles_flags": roles_flags,
        "cargos_badges": badges,
        "analisis_academico": perfil_acad,
        "perfil_academico": perfil_acad,
        "categoria_grupo": education_service.determinar_categoria_agrupada(grado_cod),
        "search_corpus": row["search_norm"],
        "ultimo_grado_estudios": raw.get("ultimo_grado_estudios") or row["grado_academico"],
        "asistencia_kpi": raw.get("asistencia_kpi"),
        "iniciativas": raw.get("iniciativas", []),
        "comisiones": raw.get("comisiones", []),
    }


def _build_politico_filters(
    q: str = "",
    leg: Optional[int] = None,
    cargo: str = "todos",
    estado: str = "todos",
    partido: str = "todos",
    solo_activos: bool = False,
) -> tuple[str, List[Any]]:
    clauses: List[str] = ["1=1"]
    params: List[Any] = []
    if q and q.strip():
        clauses.append("search_norm LIKE ?")
        params.append(f"%{normalize_text(q)}%")
    if leg and leg > 0:
        clauses.append("legislatura = ?")
        params.append(leg)
    if solo_activos:
        clauses.append("es_activo = 1")
    if cargo and cargo != "todos":
        clauses.append("categoria = ?")
        params.append(cargo.strip().lower())
    if estado and estado != "todos":
        clauses.append("entidad_slug = ?")
        params.append(normalizar_entidad(estado))
    if partido and partido != "todos":
        p_norm = slugify(partido)
        clauses.append("partido_slug LIKE ?")
        params.append(f"%{p_norm}%")
    return " AND ".join(clauses), params


def query_directorio_paginado(
    q: str = "",
    leg: Optional[int] = None,
    cargo: str = "todos",
    estado: str = "todos",
    partido: str = "todos",
    solo_activos: bool = False,
    page: int = 1,
    limit: int = 32,
) -> Dict[str, Any]:
    """Consulta paginada directa en SQLite para /politicos y /partials/politicos."""
    where_sql, params = _build_politico_filters(q, leg, cargo, estado, partido, solo_activos)
    offset = max(0, (page - 1) * limit)
    with db_store.connect() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM politicos WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"""
            SELECT * FROM politicos
            WHERE {where_sql}
            ORDER BY es_activo DESC, nombre_completo ASC
            LIMIT ? OFFSET ?
            """,
            [*params, limit, offset],
        ).fetchall()
    items = [_row_to_director_item(r) for r in rows]
    total_pages = (total + limit - 1) // limit if limit > 0 else 1
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "has_more": page < total_pages,
        "items": items,
    }


def get_politicos_by_leg(legislatura: int = 66) -> List[Dict[str, Any]]:
    """Retorna legisladores federales de la legislatura indicada."""
    with db_store.connect() as conn:
        rows = conn.execute(
            "SELECT datos_json FROM politicos_leg WHERE legislatura = ? ORDER BY camara, slug",
            (legislatura,),
        ).fetchall()
    return [json.loads(r["datos_json"]) for r in rows]


def get_by_estado(estado_slug: str, legislatura: int = 66) -> List[Dict[str, Any]]:
    norm = normalizar_entidad(estado_slug)
    with db_store.connect() as conn:
        rows = conn.execute(
            "SELECT datos_json FROM politicos_leg WHERE legislatura = ? AND entidad_slug = ?",
            (legislatura, norm),
        ).fetchall()
    return [json.loads(r["datos_json"]) for r in rows]


def get_politico_by_slug(slug: str, legislatura: Optional[int] = None) -> Optional[Dict[str, Any]]:
    """Búsqueda estricta por slug devolviendo copia limpia sin ciclos de memoria."""
    raw_slug = (slug or "").strip()
    norm_slug = slugify(raw_slug)
    clean_slug = _TRAILING_DIGITS_RE.sub("", norm_slug)
    if not norm_slug:
        return None

    with db_store.connect() as conn:
        row_leg = None
        if legislatura and legislatura > 0:
            row_leg = conn.execute(
                "SELECT datos_json FROM politicos_leg WHERE legislatura = ? AND slug IN (?, ?, ?) LIMIT 1",
                (legislatura, raw_slug, norm_slug, clean_slug),
            ).fetchone()

        row = conn.execute(
            "SELECT * FROM politicos WHERE slug IN (?, ?, ?) LIMIT 1",
            (raw_slug, norm_slug, clean_slug),
        ).fetchone()

        if not row and not row_leg:
            return None

        if row_leg:
            perfil = json.loads(row_leg["datos_json"])
        else:
            raw_data = json.loads(row["datos_json"]) if row["datos_json"] else {}
            perfil = dict(raw_data)
            perfil.setdefault("slug", row["slug"])
            perfil.setdefault("nombre_completo", row["nombre_completo"])
            perfil.setdefault("nombre_natural", row["nombre_natural"])
            perfil.setdefault("cargo", row["cargo"])
            perfil.setdefault("camara", row["camara"])
            perfil.setdefault("nivel", row["nivel"])
            perfil.setdefault("partido", row["partido"])
            perfil.setdefault("partido_actual_color", row["partido_color"])
            perfil.setdefault("entidad", row["entidad"])
            perfil.setdefault("entidad_slug", row["entidad_slug"])
            perfil.setdefault("municipio", row["municipio"])
            perfil.setdefault("periodo", row["periodo"])
            perfil.setdefault("legislatura", row["legislatura"])
            perfil.setdefault("es_actual", bool(row["es_activo"]))
            perfil.setdefault("fuente_url", row["fuente_url"])

        real_slug = perfil.get("slug") or (row["slug"] if row else norm_slug)
        tray_rows = conn.execute(
            "SELECT legislatura, periodo, camara, partido, entidad, cargo, es_activo FROM trayectorias WHERE slug = ? ORDER BY es_activo DESC, legislatura DESC",
            (real_slug,),
        ).fetchall()
        if tray_rows and not perfil.get("mandatos_historicos"):
            perfil["mandatos_historicos"] = [
                {
                    "legislatura": tr["legislatura"],
                    "romano": LEGISLATURAS_CATALOG.get(tr["legislatura"], {}).get("romano", str(tr["legislatura"]) if tr["legislatura"] else "Constitucional"),
                    "periodo": tr["periodo"],
                    "camara": tr["camara"],
                    "partido": tr["partido"],
                    "principio_eleccion": perfil.get("principio_eleccion") or "Mayoría Relativa",
                    "entidad": tr["entidad"],
                }
                for tr in tray_rows
            ]
        perfil["legislaturas_disponibles"] = sorted(
            {int(m["legislatura"]) for m in (perfil.get("mandatos_historicos") or []) if m.get("legislatura")},
            reverse=True,
        )

        # Resolver suplente/titular como resumen plano (cero referencias circulares)
        suplente_nom = (perfil.get("suplente_nombre") or "").strip()
        if suplente_nom:
            s_slug = slugify(suplente_nom)
            s_row = conn.execute("SELECT * FROM politicos WHERE slug = ? LIMIT 1", (s_slug,)).fetchone()
            perfil["suplente_politico"] = _safe_flat_rel_summary(s_row) if s_row else None
            perfil["suplente_slug"] = s_row["slug"] if s_row else s_slug

        titular_nom = ((perfil.get("metadata") or {}).get("titular_nombre") or perfil.get("titular_nombre") or "").strip()
        if titular_nom:
            t_slug = slugify(titular_nom)
            t_row = conn.execute("SELECT * FROM politicos WHERE slug = ? LIMIT 1", (t_slug,)).fetchone()
            perfil["titular_politico"] = _safe_flat_rel_summary(t_row) if t_row else None
            perfil["titular_slug"] = t_row["slug"] if t_row else t_slug

    # Foto segura sin sondeo fuera de BASE_DIR ni proxies externos
    ref_sil = str(perfil.get("referencia_sil") or "")
    foto_local = perfil.get("foto_local_path")
    safe_local = resolve_safe_path(settings.BASE_DIR, str(foto_local).lstrip("/\\")) if foto_local else None
    if ref_sil and (settings.STORAGE_RAW_PHOTOS / f"{ref_sil}.jpg").exists():
        perfil["foto_url"] = f"/photos/{ref_sil}.jpg"
        perfil["tiene_foto_local"] = True
    elif safe_local and safe_local.exists():
        perfil["foto_url"] = f"/{str(foto_local).replace(chr(92), '/').lstrip('/')}"
        perfil["tiene_foto_local"] = True
    else:
        foto_url, local_ok = resolve_local_photo(ref_sil, None, perfil.get("foto_oficial_url") or perfil.get("foto_url"))
        perfil["foto_url"] = foto_url
        perfil["tiene_foto_local"] = local_ok

    if "perfil_academico" not in perfil:
        perfil["perfil_academico"] = education_service.clasificar_politico(perfil)
    if "nombre_natural" not in perfil:
        perfil["nombre_natural"] = formatear_nombre_natural(perfil.get("nombre_completo", ""))
    return perfil


def buscar_rapido(query: str, legislatura: int = 66, limite: int = 20) -> List[Dict[str, Any]]:
    """Búsqueda rápida para Spotlight y /api/buscar usando texto normalizado."""
    q_norm = normalize_text(query)
    if len(q_norm) < 2:
        return []
    resultados: List[Dict[str, Any]] = []
    with db_store.connect() as conn:
        rows = conn.execute(
            """
            SELECT slug, nombre_completo, nombre_natural, camara, partido, entidad
            FROM politicos
            WHERE search_norm LIKE ?
            ORDER BY CASE WHEN legislatura = ? THEN 0 ELSE 1 END, es_activo DESC, nombre_completo ASC
            LIMIT ?
            """,
            (f"%{q_norm}%", legislatura, limite),
        ).fetchall()
        for r in rows:
            resultados.append({
                "nombre": r["nombre_natural"] or r["nombre_completo"],
                "slug": r["slug"],
                "camara": r["camara"],
                "partido": r["partido"],
                "entidad": r["entidad"],
                "url": f"/politicos/{r['slug']}",
            })
        if len(resultados) < limite:
            c_rows = conn.execute(
                "SELECT slug, nombre, camara, total_integrantes FROM comisiones WHERE legislatura = 0 AND lower(nombre) LIKE ? LIMIT ?",
                (f"%{q_norm}%", limite - len(resultados)),
            ).fetchall()
            for cr in c_rows:
                resultados.append({
                    "nombre": cr["nombre"],
                    "slug": cr["slug"],
                    "camara": cr["camara"],
                    "partido": f"{cr['total_integrantes']} integrantes",
                    "entidad": "Congreso de la Unión",
                    "url": f"/comisiones/{cr['slug']}",
                })
    return resultados


def total_politicos_count() -> int:
    with db_store.connect() as conn:
        return int(conn.execute("SELECT COUNT(*) FROM politicos").fetchone()[0])
