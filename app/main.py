"""Punto de entrada FastAPI de Proyecto Tlatoa."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.routers import api, electoral, presidentes, web, web_explorador, web_politicos
from app.services.data_service import data_service


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await asyncio.to_thread(data_service.ensure_ready)
    yield


docs_url = "/docs" if settings.ENABLE_API_DOCS else None
openapi_url = "/openapi.json" if settings.ENABLE_API_DOCS else None

app = FastAPI(
    title=settings.APP_NAME,
    description="Observatorio cívico del Congreso Mexicano, Ejecutivos y Municipios",
    version="2.0.0",
    docs_url=docs_url,
    redoc_url=None,
    openapi_url=openapi_url,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.middleware("http")
async def security_headers_middleware(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; font-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
    )
    return response


if settings.STORAGE_RAW_PHOTOS.exists():
    app.mount("/photos", StaticFiles(directory=str(settings.STORAGE_RAW_PHOTOS)), name="photos")
    app.mount("/storage/raw/photos", StaticFiles(directory=str(settings.STORAGE_RAW_PHOTOS)), name="storage_photos")

settings.STORAGE_ELECTORAL_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/electoral/actas", StaticFiles(directory=str(settings.STORAGE_ELECTORAL_DIR)), name="actas")

if settings.ASSETS_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(settings.ASSETS_DIR)), name="assets")

app.include_router(api.router, prefix="/api")
app.include_router(electoral.router, prefix="/api/electoral")
app.include_router(presidentes.router)
app.include_router(web_politicos.router)
app.include_router(web_explorador.router)
app.include_router(web.router)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
