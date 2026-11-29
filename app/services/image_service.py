"""Servicio seguro para sanitización EXIF/GPS y almacenamiento de actas electorales."""

import hashlib
import io
import re
from datetime import datetime, timezone
from typing import Any, Dict

from app.core.config import settings
from app.core.security import detect_image_format

try:
    from PIL import Image, ImageOps
    Image.MAX_IMAGE_PIXELS = 25_000_000
    HAS_PIL = True
except ImportError:
    Image = None  # type: ignore[assignment]
    ImageOps = None  # type: ignore[assignment]
    HAS_PIL = False

MAX_IMAGE_DIMENSION = 8000


class UnsupportedImageError(ValueError):
    """El archivo no es una imagen válida o no puede limpiarse de forma segura."""


class ImageTooLargeError(ValueError):
    """La imagen excede los límites seguros de tamaño o resolución."""


def _sanitize_token(value: str, default: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "", (value or "").strip())
    return cleaned[:32] if cleaned else default


class ImageService:
    """Procesa y limpia actas garantizando cero metadatos EXIF/GPS y cero archivos .bin."""

    @staticmethod
    def sanitizar_y_guardar_acta(
        contenido_bytes: bytes,
        seccion: str,
        casilla: str,
    ) -> Dict[str, Any]:
        """Valida magic bytes, elimina metadatos EXIF y guarda como WebP o JPEG limpio."""
        if not contenido_bytes:
            raise UnsupportedImageError("El archivo enviado está vacío.")
        if len(contenido_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
            raise ImageTooLargeError("El archivo excede el tamaño máximo permitido.")

        fmt = detect_image_format(contenido_bytes)
        if fmt is None:
            raise UnsupportedImageError(
                "Formato no soportado para limpieza segura de metadatos. "
                "Convierte la fotografía a JPG, PNG o WebP."
            )

        if not HAS_PIL or Image is None:
            raise UnsupportedImageError(
                "El motor de sanitización de imágenes (Pillow) no está disponible."
            )

        sha256_hash = hashlib.sha256(contenido_bytes).hexdigest()
        safe_sec = _sanitize_token(seccion, "0000")
        safe_cas = _sanitize_token(casilla, "B")

        try:
            with Image.open(io.BytesIO(contenido_bytes)) as img:
                img.verify()
            with Image.open(io.BytesIO(contenido_bytes)) as img:
                width, height = img.size
                if width <= 0 or height <= 0 or width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
                    raise ImageTooLargeError("La resolución de la imagen excede el límite seguro (8000x8000).")
                if ImageOps is not None:
                    img = ImageOps.exif_transpose(img)
                rgb_img = img.convert("RGB")
                clean_img = Image.new("RGB", rgb_img.size)
                clean_img.paste(rgb_img)
        except ImageTooLargeError:
            raise
        except Exception as exc:
            raise UnsupportedImageError(
                "No fue posible decodificar la imagen de forma segura; archivo rechazado."
            ) from exc

        settings.STORAGE_ELECTORAL_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"{safe_sec}_{safe_cas}_{sha256_hash[:12]}.webp"
        target_path = settings.STORAGE_ELECTORAL_DIR / filename

        try:
            clean_img.save(target_path, "WEBP", quality=85, method=6)
        except Exception:
            try:
                filename = f"{safe_sec}_{safe_cas}_{sha256_hash[:12]}.jpg"
                target_path = settings.STORAGE_ELECTORAL_DIR / filename
                clean_img.save(target_path, "JPEG", quality=88)
            except Exception as exc:
                raise UnsupportedImageError(
                    "No fue posible guardar la imagen sanitizada."
                ) from exc

        file_size = target_path.stat().st_size
        ahora = datetime.now(timezone.utc).isoformat()

        return {
            "hash_sha256": sha256_hash,
            "filename": filename,
            "seccion": safe_sec,
            "casilla": safe_cas,
            "tamano_bytes": file_size,
            "fecha_subida": ahora,
            "archivo_relativo": f"/electoral/actas/{filename}",
        }


image_service = ImageService()
