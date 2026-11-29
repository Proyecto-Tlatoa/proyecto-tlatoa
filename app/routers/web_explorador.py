"""Router web para el Explorador de datos y el Observatorio de Estudios Académicos."""

import asyncio
from typing import Optional

from fastapi import APIRouter, Query, Request

from app.core.config import settings
from app.core.templates import templates
from app.services.data_service import data_service

router = APIRouter(tags=["Explorador y Estudios"])


@router.get("/explorador")
@router.get("/reportes")
async def explorador_view(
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
    page: int = Query(1, ge=1),
):
    estados = list(data_service.estados_catalog.values())
    resultado = await asyncio.to_thread(
        data_service.consultar_explorador,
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
        limit=50,
    )
    partidos_lista = [
        {"nombre": "Morena", "slug": "morena", "color": "#8B1C3F"},
        {"nombre": "PAN", "slug": "pan", "color": "#003893"},
        {"nombre": "PRI", "slug": "pri", "color": "#C8102E"},
        {"nombre": "PVEM", "slug": "pvem", "color": "#007A38"},
        {"nombre": "PT", "slug": "pt", "color": "#C62828"},
        {"nombre": "Movimiento Ciudadano", "slug": "movimiento-ciudadano", "color": "#FF8300"},
        {"nombre": "PRD", "slug": "prd", "color": "#FFD100"},
        {"nombre": "Independiente", "slug": "independiente", "color": "#525B66"},
    ]

    return templates.TemplateResponse(
        request=request,
        name="explorador.html",
        context={
            "seo": {
                "title": f"Explorador de Datos y Reportes Ciudadanos | {settings.APP_NAME}",
                "description": "Herramienta de auditoría ciudadana para filtrar y exportar información oficial.",
                "canonical": "/explorador",
            },
            "estados_catalog": estados,
            "partidos_catalog": partidos_lista,
            "resultado": resultado,
            "items": resultado.get("items", []),
            "kpis": resultado.get("kpis", {}),
            "total_filtrados": resultado.get("total_filtrados", 0),
            "filtros": {
                "q": q, "nivel": nivel, "cargo": cargo, "entidad": entidad,
                "partido": partido, "transicion": transicion, "principio": principio,
                "licencia": licencia, "reeleccion": reeleccion, "periodo": periodo,
                "educacion": educacion, "page": page,
            },
        },
    )


@router.get("/estudios")
@router.get("/estudios/{categoria}")
async def estudios_view(
    request: Request,
    categoria: Optional[str] = None,
    leg: Optional[int] = Query(None),
):
    cat_act = categoria if categoria in ("todos", "posgrados", "licenciatura", "media-trunca") else "todos"
    res = await asyncio.to_thread(
        data_service.get_directorio_estudios_paginado,
        categoria=cat_act,
        page=1,
        limit=32,
    )
    all_res = await asyncio.to_thread(
        data_service.get_directorio_estudios_paginado,
        categoria="todos",
        page=1,
        limit=20000,
    )
    disciplinas_cnt: dict[str, int] = {}
    for p in all_res["items"]:
        disc = (p.get("analisis_academico") or {}).get("disciplina_principal") or "General / Diversa"
        if disc not in ("Otra / General", "No especificada"):
            disciplinas_cnt[disc] = disciplinas_cnt.get(disc, 0) + 1
    disciplinas_lista = sorted(disciplinas_cnt.items(), key=lambda x: x[1], reverse=True)[:15]
    estados_lista = sorted(data_service.estados_catalog.values(), key=lambda e: e.get("nombre", ""))
    st = all_res["stats"]

    stats = {
        "total_legisladores": st["total"],
        "resumen_posgrados": {"total": st["posgrados"], "porcentaje": st["pct_posgrados"]},
        "resumen_licenciaturas": {"total": st["licenciaturas"], "porcentaje": st["pct_licenciaturas"]},
        "resumen_media_trunca": {"total": st["media_trunca"], "porcentaje": st["pct_media_trunca"]},
    }
    titulos_seo = {
        "todos": "Nivel de Estudios y Grados Académicos de la Clase Política Mexicana",
        "posgrados": "Representantes y Políticos con Posgrado (Maestría y Doctorado)",
        "licenciatura": "Representantes y Políticos con Licenciatura e Ingeniería",
        "media-trunca": "Políticos con Educación Media Superior y Carrera Trunca",
    }

    return templates.TemplateResponse(
        request=request,
        name="estudios.html",
        context={
            "seo": {
                "title": f"{titulos_seo.get(cat_act, titulos_seo['todos'])} — {settings.APP_NAME}",
                "description": f"Radiografía curricular y grados académicos de {st['total']} representantes.",
                "canonical": f"/estudios/{cat_act}",
            },
            "stats": stats,
            "categoria_activa": cat_act,
            "total_politicos": res["total_filtrados"],
            "politicos": res["items"],
            "estados_catalog": data_service.estados_catalog,
            "estados_lista": estados_lista,
            "disciplinas_lista": disciplinas_lista,
        },
    )


@router.get("/partials/estudios")
@router.get("/api/estudios")
async def api_estudios_paginados(
    q: str = Query("", description="Búsqueda libre"),
    categoria: str = Query("todos", description="Nivel académico"),
    cargos: str = Query("todos", description="Cargos separados por coma"),
    estado: str = Query("todos", description="Slug de entidad"),
    partido: str = Query("todos", description="Partido político"),
    disciplina: str = Query("todas", description="Área o disciplina"),
    institucion: str = Query("todas", description="Tipo de institución"),
    activo: Optional[str] = Query(None, description="Solo activos"),
    page: int = Query(1, ge=1),
    limit: int = Query(32, ge=1, le=100),
):
    solo_activos = activo in ("1", "true")
    res = await asyncio.to_thread(
        data_service.get_directorio_estudios_paginado,
        q=q,
        categoria=categoria,
        cargos=cargos,
        estado=estado,
        partido=partido,
        disciplina=disciplina,
        institucion=institucion,
        solo_activos=solo_activos,
        page=page,
        limit=limit,
    )
    card_tmpl = templates.env.get_template("partials/card_estudios.html")
    html_cards = "".join(card_tmpl.render({"p": p}) for p in res["items"])
    estado_info = None
    if estado != "todos":
        est_obj = data_service.estados_catalog.get(data_service.normalizar_entidad(estado))
        if est_obj:
            estado_info = {"slug": est_obj["slug"], "nombre": est_obj["nombre"]}

    return {
        "ok": True,
        "page": page,
        "limit": limit,
        "total_filtrados": res["total_filtrados"],
        "total_universo": res["total_universo"],
        "total_pages": res["total_pages"],
        "has_more": res["has_more"],
        "html": html_cards,
        "stats": res["stats"],
        "estado_info": estado_info,
    }
