"""Utilidades de seguridad, sanitización y control de flujo para Proyecto Tlatoa."""

import re
import threading
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Deque, Dict, Optional

_HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_DANGEROUS_CSV_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_input(text: Optional[str], max_len: int = 500) -> str:
    """Limpia espacios, caracteres de control NUL y recorta al máximo permitido."""
    if not text:
        return ""
    cleaned = str(text).replace("\x00", "").strip()
    return cleaned[:max_len] if max_len > 0 else cleaned


def neutralize_csv_cell(value: Any) -> str:
    """Previene CSV/DDE Formula Injection neutralizando prefijos activos."""
    if value is None:
        return ""
    text = str(value).replace("\x00", "")
    stripped = text.lstrip(" ")
    if stripped and stripped[0] in _DANGEROUS_CSV_PREFIXES:
        return f"'{text}"
    if text and text[0] in _DANGEROUS_CSV_PREFIXES:
        return f"'{text}"
    return text


def is_safe_http_url(url: Optional[str]) -> bool:
    """Acepta solo rutas relativas internas (/...) o URLs http(s):// explícitas."""
    if not url:
        return False
    val = str(url).strip()
    if not val:
        return False
    if val.startswith("/") and not val.startswith("//"):
        return True
    lower = val.lower()
    return lower.startswith("https://") or lower.startswith("http://")


def is_safe_hex_color(color: Optional[str]) -> bool:
    """Valida que un color CSS sea estrictamente hexadecimal (#RGB/#RRGGBB)."""
    if not color:
        return False
    return bool(_HEX_COLOR_RE.match(str(color).strip()))


def resolve_safe_path(base_dir: Path, relative_path: Optional[str]) -> Optional[Path]:
    """Resuelve una ruta relativa garantizando que no salga de base_dir."""
    if not relative_path:
        return None
    raw = str(relative_path).replace("\\", "/").strip()
    if not raw or raw.startswith("/") or "\x00" in raw:
        return None
    parts = [p for p in raw.split("/") if p]
    if not parts or any(p in (".", "..") for p in parts):
        return None
    try:
        base_resolved = base_dir.resolve()
        candidate = (base_resolved.joinpath(*parts)).resolve()
        if candidate.is_relative_to(base_resolved):
            return candidate
    except OSError:
        return None
    return None


def detect_image_format(data: bytes) -> Optional[str]:
    """Detecta formato de imagen real por magic bytes (JPEG, PNG o WebP)."""
    if not data or len(data) < 12:
        return None
    if data[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


class SlidingWindowRateLimiter:
    """Limitador ligero en memoria por ventana deslizante sin dependencias externas."""

    def __init__(self, max_requests: int = 60, window_seconds: int = 60) -> None:
        self.max_requests = max(1, int(max_requests))
        self.window_seconds = max(1, int(window_seconds))
        self._hits: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        """Retorna True si la clave puede ejecutar una nueva petición en la ventana."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        client_key = key or "unknown"
        with self._lock:
            bucket = self._hits[client_key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                return False
            bucket.append(now)
            return True
