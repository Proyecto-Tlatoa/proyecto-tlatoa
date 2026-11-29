"""Servicio SQL indexado para el Explorador ciudadano y exportación CSV."""

import json
from typing import Any, Dict, List

from app.services.db_store import db_store
from app.services.party_utils import normalizar_entidad, normalize_text, slugify


def _build_where(
    q: str = "",
    nivel: str = "todos",
    cargo: str = "todos",
    entidad: str = "todos",
    partido: str = "todos",
    transicion: str = "todos",
    principio: str = "todos",
    licencia: str = "todos",
    reeleccion: str = "todos",
    periodo: str = "todos",
    educacion: str = "todos",
) -> tuple[str, List[Any]]:
    clauses: List[str] = ["1=1"]
    params: List[Any] = []

    if q and q.strip():
        clauses.append("search_norm LIKE ?")
        params.append(f"%{normalize_text(q)}%")
    if nivel != "todos":
        clauses.append("nivel_tipo = ?")
        params.append(nivel.lower())
    if cargo != "todos":
        clauses.append("cargo_tipo = ?")
        params.append(cargo.lower())
    if entidad != "todos":
        clauses.append("entidad_slug = ?")
        params.append(normalizar_entidad(entidad))
    if partido != "todos":
        clauses.append("partido_slug LIKE ?")
        params.append(f"%{slugify(partido)}%")
    if transicion == "con_cambio":
        clauses.append("tiene_transicion = 1")
    elif transicion == "sin_cambio":
        clauses.append("tiene_transicion = 0")
    if principio != "todos":
        clauses.append("principio_tipo = ?")
        params.append(principio.lower())
    if licencia == "en_funciones":
        clauses.append("licencia_tipo = 'en_funciones'")
    elif licencia == "con_licencia":
        clauses.append("licencia_tipo = 'con_licencia'")
    elif licencia == "suplentes":
        clauses.append("licencia_tipo = 'suplente'")
    elif licencia == "historico":
        clauses.append("licencia_tipo = 'historico'")
    if reeleccion == "reelecto":
        clauses.append("es_reelecto = 1")
    elif reeleccion == "primer_periodo":
        clauses.append("es_reelecto = 0")

    if periodo == "actuales":
        clauses.append("es_actual = 1")
    elif periodo == "lxvi":
        clauses.append("legislatura = 66")
    elif periodo == "2024_2027":
        clauses.append("(periodo LIKE '%2024–2027%' OR periodo LIKE '%2024-2027%')")
    elif periodo == "2024_2030":
        clauses.append("(periodo LIKE '%2024–2030%' OR periodo LIKE '%2024-2030%')")
    elif periodo == "historico":
        clauses.append("es_actual = 0")

    if educacion != "todos":
        ed = educacion.lower()
        if ed == "pasante_trunca":
            clauses.append("grado_codigo = 'trunca'")
        elif ed == "especialidad":
            clauses.append("grado_codigo = 'maestria'")
        elif ed in ("tecnico", "preparatoria", "secundaria"):
            clauses.append("grado_codigo IN ('preparatoria', 'basica', 'continua')")
        else:
            clauses.append("grado_codigo = ?")
            params.append(ed)

    return " AND ".join(clauses), params


def consultar_explorador(
    q: str = "",
    nivel: str = "todos",
    cargo: str = "todos",
    entidad: str = "todos",
    partido: str = "todos",
    transicion: str = "todos",
    principio: str = "todos",
    licencia: str = "todos",
    reeleccion: str = "todos",
    periodo: str = "todos",
    educacion: str = "todos",
    page: int = 1,
    limit: int = 50,
) -> Dict[str, Any]:
    """Ejecuta consulta multivariable SQL (<50 ms) con KPIs y paginación."""
    where_sql, params = _build_where(
        q, nivel, cargo, entidad, partido, transicion, principio, licencia, reeleccion, periodo, educacion
    )
    offset = max(0, (page - 1) * limit)

    with db_store.connect() as conn:
        total_catalogo = conn.execute("SELECT COUNT(*) FROM explorador_items").fetchone()[0]
        kpi_row = conn.execute(
            f"""
            SELECT
                COUNT(*) AS total,
                COALESCE(SUM(tiene_transicion), 0) AS con_transicion,
                COALESCE(SUM(CASE WHEN licencia_tipo = 'con_licencia' THEN 1 ELSE 0 END), 0) AS con_licencia,
                COALESCE(SUM(CASE WHEN principio_tipo = 'plurinominal' THEN 1 ELSE 0 END), 0) AS plurinominales,
                COALESCE(SUM(CASE WHEN principio_tipo = 'mayoria' THEN 1 ELSE 0 END), 0) AS mayoria,
                COALESCE(SUM(es_reelecto), 0) AS reelectos
            FROM explorador_items
            WHERE {where_sql}
            """,
            params,
        ).fetchone()
        rows = conn.execute(
            f"""
            SELECT datos_json FROM explorador_items
            WHERE {where_sql}
            ORDER BY es_actual DESC, nombre_completo ASC
            LIMIT ? OFFSET ?
            """,
            [*params, limit, offset],
        ).fetchall()

    total_filtrados = int(kpi_row["total"] or 0)
    total_paginas = (total_filtrados + limit - 1) // limit if limit > 0 else 1
    return {
        "ok": True,
        "page": page,
        "limit": limit,
        "total_catalogo": int(total_catalogo),
        "total_filtrados": total_filtrados,
        "total_paginas": total_paginas,
        "has_more": page < total_paginas,
        "kpis": {
            "total": total_filtrados,
            "con_transicion": int(kpi_row["con_transicion"] or 0),
            "con_licencia": int(kpi_row["con_licencia"] or 0),
            "plurinominales": int(kpi_row["plurinominales"] or 0),
            "mayoria": int(kpi_row["mayoria"] or 0),
            "reelectos": int(kpi_row["reelectos"] or 0),
        },
        "items": [json.loads(r["datos_json"]) for r in rows],
    }
