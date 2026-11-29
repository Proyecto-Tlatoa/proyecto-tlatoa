"""Router de Presidentes de México (Ejecutivo Federal 1988–2030)."""

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse

from app.core.config import settings
from app.core.templates import templates
from app.services.presidentes_service import (
    get_presidente_by_slug,
    get_presidentes_list,
    get_semaforo_definiciones,
)

router = APIRouter(tags=["Presidentes de México"])


@router.get("/presidentes", response_class=HTMLResponse)
async def presidentes_index(request: Request):
    """Listado cronológico de Presidentes de México (1988–2030)."""
    presidentes = get_presidentes_list()
    semaforo = get_semaforo_definiciones()
    return templates.TemplateResponse(
        request=request,
        name="presidentes.html",
        context={
            "presidentes": presidentes,
            "semaforo": semaforo,
            "seo": {
                "title": f"Presidentes de México (1988–2030) — {settings.APP_NAME}",
                "description": "Dossier histórico y verificable de Presidentes de México (1988–2030).",
                "canonical": "/presidentes",
            },
        },
    )


@router.get("/presidentes/{slug}", response_class=HTMLResponse)
async def presidente_detalle_view(request: Request, slug: str):
    """Perfil detallado y semáforo de verificación documental de un presidente."""
    presidente = get_presidente_by_slug(slug)
    if not presidente:
        raise HTTPException(status_code=404, detail="Presidente no encontrado")
    semaforo = get_semaforo_definiciones()
    return templates.TemplateResponse(
        request=request,
        name="presidente_detalle.html",
        context={
            "pres": presidente,
            "semaforo": semaforo,
            "seo": {
                "title": f"{presidente['nombre_completo']} ({presidente['periodo']}) — {settings.APP_NAME}",
                "description": f"Dossier de {presidente['nombre_completo']}: trayectoria y fuentes oficiales.",
                "canonical": f"/presidentes/{presidente['slug']}",
            },
        },
    )


@router.get("/api/presidentes", response_class=JSONResponse)
async def api_presidentes_list():
    """API JSON: Lista de presidentes con métricas y enlaces."""
    items = get_presidentes_list()
    return {"ok": True, "total": len(items), "presidentes": items}


@router.get("/api/presidentes/{slug}", response_class=JSONResponse)
async def api_presidente_detalle(slug: str):
    """API JSON: Ficha técnica completa de un presidente específico."""
    presidente = get_presidente_by_slug(slug)
    if not presidente:
        raise HTTPException(status_code=404, detail="Presidente no encontrado")
    return {"ok": True, "presidente": presidente}
