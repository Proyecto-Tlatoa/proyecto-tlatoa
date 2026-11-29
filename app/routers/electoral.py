"""Router de recepción y sanitización de actas electorales."""

import asyncio
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile

from app.core.config import settings
from app.core.security import SlidingWindowRateLimiter, sanitize_input
from app.schemas.acta import ActaRecepcionResponse
from app.services.image_service import (
    ImageTooLargeError,
    UnsupportedImageError,
    image_service,
)

router = APIRouter(tags=["Electoral"])
_upload_limiter = SlidingWindowRateLimiter(max_requests=20, window_seconds=60)
_CHUNK_SIZE = 64 * 1024


@router.post("/actas", response_model=ActaRecepcionResponse)
async def recibir_acta_casilla(
    request: Request,
    seccion: str = Form(..., description="Número de sección electoral (ej. 0450)"),
    casilla: str = Form(..., description="Tipo de casilla (B, C1, E1, etc.)"),
    foto: UploadFile = File(..., description="Fotografía de la sábana o acta de casilla"),
):
    """Recepción anónima de actas con validación de tamaño por chunks y limpieza EXIF/GPS."""
    client_ip = request.client.host if request.client else "127.0.0.1"
    if not _upload_limiter.allow(client_ip):
        raise HTTPException(
            status_code=429,
            detail="Límite temporal de envíos alcanzado. Intenta de nuevo en un minuto.",
        )

    safe_seccion = sanitize_input(seccion, max_len=32)
    safe_casilla = sanitize_input(casilla, max_len=32).upper()
    if not safe_seccion or not safe_casilla:
        raise HTTPException(status_code=422, detail="Sección y casilla son obligatorias.")

    buffer = bytearray()
    while True:
        chunk = await foto.read(_CHUNK_SIZE)
        if not chunk:
            break
        buffer.extend(chunk)
        if len(buffer) > settings.MAX_UPLOAD_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail=(
                    f"El archivo excede el tamaño máximo permitido de "
                    f"{settings.MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} MB."
                ),
            )

    try:
        metadata = await asyncio.to_thread(
            image_service.sanitizar_y_guardar_acta,
            bytes(buffer),
            safe_seccion,
            safe_casilla,
        )
    except ImageTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except UnsupportedImageError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc

    return ActaRecepcionResponse(
        status="ok",
        hash_sha256=metadata["hash_sha256"],
        seccion=metadata["seccion"],
        casilla=metadata["casilla"],
        mensaje="Acta recibida, sanitizada (sin metadatos EXIF/GPS) y asegurada con éxito.",
        timestamp=metadata["fecha_subida"],
    )
