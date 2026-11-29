"""Router de API pública JSON y exportación CSV de Proyecto Tlatoa."""

import csv
import io
import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field

from app.core.config import settings
from app.core.security import SlidingWindowRateLimiter, neutralize_csv_cell
from app.services.audit_service import audit_service
from app.services.data_service import data_service

router = APIRouter(tags=["API Pública"])
_report_limiter = SlidingWindowRateLimiter(
    max_requests=min(15, settings.API_RATE_LIMIT_PER_MINUTE),
    window_seconds=60,
)
_export_limiter = SlidingWindowRateLimiter(
    max_requests=min(30, settings.API_RATE_LIMIT_PER_MINUTE),
    window_seconds=60,
)


class ReporteAnomaliaPayload(BaseModel):
    categoria: str = Field(..., min_length=1, max_length=80)
    detalle: str = Field(..., min_length=5, max_length=2000)
    checkmarks: List[str] = Field(default_factory=list, max_length=20)
    fuente_url: str = Field("", max_length=500)
    contacto_email: str = Field("", max_length=160)
    origen_tipo: str = Field("politico", max_length=40)
    origen_id: str = Field("", max_length=120)
    origen_nombre: str = Field("", max_length=200)
    origen_url: str = Field("", max_length=500)
    filtros_activos: Optional[Any] = None
    contexto_tecnico: Optional[Any] = None


@router.get("/politicos", response_model=List[Dict[str, Any]])
async def listar_politicos(
    camara: Optional[str] = Query(None, description="Filtrar por cámara: Diputados o Senadores"),
    estado: Optional[str] = Query(None, description="Slug o nombre del estado"),
    leg: int = Query(66, description="Legislatura"),
    limite: int = Query(50, ge=1, le=500),
):
    todos = data_service.get_politicos(leg)
    if camara:
        cam_low = camara.strip().lower()
        todos = [p for p in todos if p.get("camara", "").lower() == cam_low]
    if estado:
        estado_slug = data_service.normalizar_entidad(estado)
        todos = [p for p in todos if p.get("entidad_slug") == estado_slug]
    return todos[:limite]


@router.get("/politicos/{slug}")
async def detalle_politico(slug: str, leg: Optional[int] = Query(None)):
    p = data_service.get_politico_by_slug(slug, legislatura=leg)
    if not p:
        raise HTTPException(status_code=404, detail="Legislador o actor no encontrado")
    return p


@router.get("/buscar")
async def buscar_politicos(q: str = Query(..., min_length=2), leg: int = Query(66)):
    resultados = data_service.buscar(q, legislatura=leg)
    return {
        "query": q,
        "legislatura": leg,
        "total": len(resultados),
        "resultados": resultados,
    }


@router.get("/estados")
async def listar_estados(leg: int = Query(66)):
    return list(data_service.get_estados_data(leg).values())


@router.get("/estados/{slug}")
async def legisladores_por_estado(slug: str, leg: int = Query(66)):
    norm_slug = data_service.normalizar_entidad(slug)
    estados = data_service.get_estados_data(leg)
    estado = estados.get(norm_slug)
    if not estado:
        raise HTTPException(status_code=404, detail="Estado no encontrado")
    legisladores = data_service.get_by_estado(norm_slug, legislatura=leg)
    return {
        "estado": estado,
        "legislatura": leg,
        "total": len(legisladores),
        "legisladores": legisladores,
    }


@router.get("/comisiones")
async def listar_comisiones(leg: int = Query(66)):
    coms = data_service.get_comisiones(leg)
    return {
        "legislatura": leg,
        "total": len(coms),
        "comisiones": [
            {
                "nombre": c.get("nombre", ""),
                "slug": c.get("slug", ""),
                "total_integrantes": len(c.get("integrantes", [])),
            }
            for c in coms.values()
        ],
    }


@router.post("/reportar-anomalia")
async def reportar_anomalia(
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
):
    client_ip = request.client.host if request.client else "127.0.0.1"
    if not _report_limiter.allow(client_ip):
        raise HTTPException(
            status_code=429,
            detail="Límite temporal de reportes alcanzado. Intenta de nuevo en un minuto.",
        )

    user_agent = request.headers.get("user-agent", "Unknown")
    content_type = request.headers.get("content-type", "")

    if "application/json" in content_type:
        try:
            raw_body = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=422, detail="JSON inválido.") from exc
        if not isinstance(raw_body, dict):
            raise HTTPException(status_code=422, detail="Se esperaba un objeto JSON.")
        raw_payload = raw_body
    else:
        form = await request.form()
        raw_payload = dict(form)
        if "checkmarks[]" in form:
            raw_payload["checkmarks"] = form.getlist("checkmarks[]")

    try:
        validated = ReporteAnomaliaPayload.model_validate(raw_payload)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Datos de reporte inválidos: {exc}") from exc

    result = audit_service.submit_report(validated.model_dump(), client_ip, user_agent)
    if not result.get("ok"):
        response.status_code = 400
        return result

    record = result.pop("record", None)
    if record:
        background_tasks.add_task(audit_service.dispatch_telegram_async, record)
    return result


@router.get("/explorador")
async def api_consultar_explorador(
    q: str = Query("", description="Búsqueda libre"),
    nivel: str = Query("todos", description="Nivel: todos, federal, estatal, municipal"),
    cargo: str = Query("todos", description="Cargo: todos, senador, diputado_federal, alcalde, etc."),
    entidad: str = Query("todos", description="Slug entidad"),
    partido: str = Query("todos", description="Partido o coalición"),
    transicion: str = Query("todos", description="Transición partidista: todos, con_cambio, sin_cambio"),
    principio: str = Query("todos", description="Principio: todos, mayoria, plurinominal, primera_minoria"),
    licencia: str = Query("todos", description="Licencia: todos, con_licencia, en_funciones, suplentes"),
    reeleccion: str = Query("todos", description="Reelección: todos, reelecto, primer_periodo"),
    periodo: str = Query("todos", description="Periodo o vigencia: todos, actuales, lxvi, 2024_2027, 2024_2030, historico"),
    educacion: str = Query("todos", description="Grado académico"),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=500),
):
    return data_service.consultar_explorador(
        q=q,
        nivel=nivel,
        cargo=cargo,
        entidad=entidad,
        partido=partido,
        transicion=transicion,
        principio=principio,
        licencia=licencia,
        reeleccion=reeleccion,
        periodo=periodo,
        educacion=educacion,
        page=page,
        limit=limit,
    )


@router.get("/explorador/exportar.csv")
async def api_exportar_explorador_csv(
    request: Request,
    q: str = Query(""),
    nivel: str = Query("todos"),
    cargo: str = Query("todos"),
    entidad: str = Query("todos"),
    partido: str = Query("todos"),
    transicion: str = Query("todos"),
    principio: str = Query("todos"),
    licencia: str = Query("todos"),
    reeleccion: str = Query("todos"),
    periodo: str = Query("todos"),
    educacion: str = Query("todos"),
    columnas: str = Query("nombre,cargo,nivel,entidad,partido,transicion,principio,licencia,asistencia,iniciativas"),
):
    client_ip = request.client.host if request.client else "127.0.0.1"
    if not _export_limiter.allow(client_ip):
        raise HTTPException(status_code=429, detail="Demasiadas exportaciones recientes.")

    res = data_service.consultar_explorador(
        q=q,
        nivel=nivel,
        cargo=cargo,
        entidad=entidad,
        partido=partido,
        transicion=transicion,
        principio=principio,
        licencia=licencia,
        reeleccion=reeleccion,
        periodo=periodo,
        educacion=educacion,
        page=1,
        limit=5000,
    )
    items = res.get("items", [])
    cols = [c.strip() for c in columnas.split(",") if c.strip()]

    col_map = {
        "nombre": ("Político / Funcionario", lambda x: x.get("nombre", "")),
        "nivel": ("Nivel de Gobierno", lambda x: x.get("nivel", "")),
        "cargo": ("Cargo Oficial", lambda x: x.get("cargo", "")),
        "entidad": ("Entidad Federativa", lambda x: x.get("entidad", "")),
        "municipio": ("Municipio / Distrito", lambda x: x.get("municipio", "")),
        "partido": ("Partido Actual", lambda x: x.get("partido_actual", "")),
        "transicion": ("Transición Partidista", lambda x: x.get("transicion_texto", "")),
        "principio": ("Principio de Elección", lambda x: x.get("principio_eleccion", "")),
        "licencia": ("Estatus de Licencia", lambda x: x.get("estatus_licencia", "")),
        "suplente": ("Suplente en Funciones", lambda x: x.get("suplente_nombre") or ""),
        "reeleccion": ("Reelección", lambda x: x.get("reeleccion_texto", "")),
        "asistencia": (
            "% Asistencia",
            lambda x: f"{x['asistencia_pct']}%" if x.get("asistencia_pct") is not None else "",
        ),
        "iniciativas": ("Total Iniciativas", lambda x: x.get("iniciativas_total", 0)),
        "estudios": (
            "Grado Académico",
            lambda x: f"{x.get('grado_academico', '')} - {x.get('disciplina', '')}",
        ),
        "comisiones": ("Presidencias de Comisión", lambda x: x.get("presidencias_str", "")),
        "periodo": ("Periodo Constitucional", lambda x: x.get("periodo", "")),
        "fuente": ("Fuente Oficial", lambda x: x.get("fuente_url", "")),
    }

    active_cols = [c for c in cols if c in col_map]
    if not active_cols:
        active_cols = [
            "nombre", "cargo", "nivel", "entidad", "partido",
            "transicion", "principio", "licencia", "asistencia", "iniciativas",
        ]

    output = io.StringIO()
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow([col_map[c][0] for c in active_cols])

    for it in items:
        row = [neutralize_csv_cell(col_map[c][1](it)) for c in active_cols]
        writer.writerow(row)

    output.seek(0)
    return Response(
        content=output.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="proyecto_tlatoa_reporte.csv"'},
    )
