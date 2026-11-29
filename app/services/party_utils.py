"""Utilidades canónicas de partidos políticos, normalización y contraste WCAG AA."""

import html
import re
import unicodedata
from datetime import date
from typing import Any, Dict, Optional

ESTADOS_RAW = (
    (1, "Aguascalientes", "aguascalientes", "AGS"),
    (2, "Baja California", "baja-california", "BC"),
    (3, "Baja California Sur", "baja-california-sur", "BCS"),
    (4, "Campeche", "campeche", "CAMP"),
    (5, "Coahuila", "coahuila", "COAH"),
    (6, "Colima", "colima", "COL"),
    (7, "Chiapas", "chiapas", "CHIS"),
    (8, "Chihuahua", "chihuahua", "CHIH"),
    (9, "Ciudad de México", "ciudad-de-mexico", "CDMX"),
    (10, "Durango", "durango", "DGO"),
    (11, "Guanajuato", "guanajuato", "GTO"),
    (12, "Guerrero", "guerrero", "GRO"),
    (13, "Hidalgo", "hidalgo", "HGO"),
    (14, "Jalisco", "jalisco", "JAL"),
    (15, "Estado de México", "estado-de-mexico", "EDOMEX"),
    (16, "Michoacán", "michoacan", "MICH"),
    (17, "Morelos", "morelos", "MOR"),
    (18, "Nayarit", "nayarit", "NAY"),
    (19, "Nuevo León", "nuevo-leon", "NL"),
    (20, "Oaxaca", "oaxaca", "OAX"),
    (21, "Puebla", "puebla", "PUE"),
    (22, "Querétaro", "queretaro", "QRO"),
    (23, "Quintana Roo", "quintana-roo", "QROO"),
    (24, "San Luis Potosí", "san-luis-potosi", "SLP"),
    (25, "Sinaloa", "sinaloa", "SIN"),
    (26, "Sonora", "sonora", "SON"),
    (27, "Tabasco", "tabasco", "TAB"),
    (28, "Tamaulipas", "tamaulipas", "TAMPS"),
    (29, "Tlaxcala", "tlaxcala", "TLAX"),
    (30, "Veracruz", "veracruz", "VER"),
    (31, "Yucatán", "yucatan", "YUC"),
    (32, "Zacatecas", "zacatecas", "ZAC"),
)

# Colores verificados para contraste >= 4.5:1 (bg + fg)
PARTY_PALETTE: Dict[str, Dict[str, str]] = {
    "Morena": {"bg": "#8B1C3F", "fg": "#FFFFFF", "tint_fg": "#8B1C3F"},
    "PAN": {"bg": "#003893", "fg": "#FFFFFF", "tint_fg": "#003893"},
    "PVEM": {"bg": "#007A38", "fg": "#FFFFFF", "tint_fg": "#006930"},
    "PRI": {"bg": "#C8102E", "fg": "#FFFFFF", "tint_fg": "#B00E28"},
    "PT": {"bg": "#C62828", "fg": "#FFFFFF", "tint_fg": "#B71C1C"},
    "Movimiento Ciudadano": {"bg": "#FF8300", "fg": "#1A1A1A", "tint_fg": "#9A4800"},
    "PES": {"bg": "#582C83", "fg": "#FFFFFF", "tint_fg": "#582C83"},
    "PRD": {"bg": "#FFD100", "fg": "#1A1A1A", "tint_fg": "#7A5B00"},
    "Nueva Alianza": {"bg": "#007B6E", "fg": "#FFFFFF", "tint_fg": "#006B60"},
    "Usos y Costumbres (SNI)": {"bg": "#475569", "fg": "#FFFFFF", "tint_fg": "#334155"},
    "Independiente": {"bg": "#525B66", "fg": "#FFFFFF", "tint_fg": "#475569"},
    "Concejo Municipal": {"bg": "#525B66", "fg": "#FFFFFF", "tint_fg": "#475569"},
    "En Litigio Electoral": {"bg": "#525B66", "fg": "#FFFFFF", "tint_fg": "#475569"},
    "Sin datos": {"bg": "#59616B", "fg": "#FFFFFF", "tint_fg": "#4B5563"},
}

_PARTY_TEXT_RULES = (
    ("Morena", re.compile(r"\b(MORENA|Movimiento\s+de\s+Regeneraci[oó]n\s+Nacional|Regeneraci[oó]n\s+Nacional)\b", re.I)),
    ("Nueva Alianza", re.compile(r"\b(Nueva\s+Alianza|P\.?A\.?N\.?A\.?L\.?)\b", re.I)),
    ("PRI", re.compile(r"\b(P\.?R\.?I\.?|Partido\s+Revolucionario\s+Institucional|Revolucionario\s+Institucional)\b", re.I)),
    ("PAN", re.compile(r"\b(Partido\s+Acci[oó]n\s+Nacional|Acci[oó]n\s+Nacional|P\.?A\.?N\.?)\b", re.I)),
    ("PRD", re.compile(r"\b(P\.?R\.?D\.?|Partido\s+de\s+la\s+Revoluci[oó]n\s+Democr[aá]tica)\b", re.I)),
    ("PVEM", re.compile(r"\b(P\.?V\.?E\.?M\.?|Partido\s+Verde\s+Ecologista|Partido\s+Verde|Verde\s+Ecologista)\b", re.I)),
    ("PT", re.compile(r"\b(Partido\s+del\s+Trabajo|P\.?T\.?)\b", re.I)),
    ("Movimiento Ciudadano", re.compile(r"\b(Movimiento\s+Ciudadano|Partido\s+Convergencia|Convergencia\s+por\s+la\s+Democracia|M\.?C\.?)\b", re.I)),
    ("PES", re.compile(r"\b(P\.?E\.?S\.?|Partido\s+Encuentro\s+Social|Partido\s+Encuentro\s+Solidario)\b", re.I)),
    ("Independiente", re.compile(r"\b(Candidatura\s+Independiente|Candidato\s+Independiente|Sin\s+Partido)\b", re.I)),
)


def normalize_text(text: str) -> str:
    """Normaliza texto a minúsculas ASCII sin diacríticos para búsquedas."""
    if not text:
        return ""
    norm = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("utf-8")
    return " ".join(norm.lower().split())


def slugify(text: str) -> str:
    """Genera slug URL seguro sin acentos."""
    if not text:
        return ""
    norm = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode("utf-8")
    cleaned = re.sub(r"[^\w\s-]", "", norm.lower()).strip()
    return re.sub(r"[-\s]+", "-", cleaned)


def normalizar_entidad(entidad: str) -> str:
    """Resuelve variantes oficiales e históricas de las 32 entidades federativas."""
    if not entidad:
        return ""
    norm = slugify(entidad)
    if "coahuila" in norm:
        return "coahuila"
    if "michoacan" in norm:
        return "michoacan"
    if "veracruz" in norm:
        return "veracruz"
    if "nuevo-leon" in norm or "nuevoleon" in norm:
        return "nuevo-leon"
    if "san-luis" in norm:
        return "san-luis-potosi"
    if "quintana" in norm or "qroo" in norm:
        return "quintana-roo"
    if "baja-california-sur" in norm or norm in ("bcs", "baja-sur"):
        return "baja-california-sur"
    if "baja-california" in norm or norm in ("bc", "baja"):
        return "baja-california"
    if norm in ("distrito-federal", "df", "cdmx", "ciudad-de-mexico"):
        return "ciudad-de-mexico"
    if norm in ("mexico", "edomex", "edo-mex", "estado-de-mexico") or ("mexico" in norm and "ciudad" not in norm):
        return "estado-de-mexico"
    return norm


def get_canonical_party_name(partido: str) -> str:
    """Mapea siglas y variantes partidistas a su nombre canónico."""
    p = (partido or "").strip()
    upper = p.upper()
    if not upper or upper in ("SIN DATOS", "NO REPORTADO"):
        return "Sin datos"
    if upper in ("SIN PARTIDO", "INDEPENDIENTE", "INDEP", "INDEP1", "CANDIDATO INDEPENDIENTE"):
        return "Independiente"
    if "UYC" in upper or "USOS Y COSTUMBRES" in upper or "NORMAS INDIGENAS" in upper or "NORMATIVOS" in upper:
        return "Usos y Costumbres (SNI)"
    if "CONCEJO MUNICIPAL" in upper:
        return "Concejo Municipal"
    if "LITIGIO" in upper:
        return "En Litigio Electoral"
    if "MORENA" in upper:
        return "Morena"
    if "PANAL" in upper or "NUEVA ALIANZA" in upper:
        return "Nueva Alianza"
    if "PAN" in upper:
        return "PAN"
    if "VERDE" in upper or "PVEM" in upper:
        return "PVEM"
    if "PRI" in upper:
        return "PRI"
    if "PT" in upper or "TRABAJO" in upper:
        return "PT"
    if "MC" in upper or "CIUDADANO" in upper or "CONVERGENCIA" in upper:
        return "Movimiento Ciudadano"
    if "PES" in upper:
        return "PES"
    if "PRD" in upper:
        return "PRD"
    return p


def get_party_meta(partido: str) -> Dict[str, str]:
    """Retorna nombre canónico, color de fondo y color de texto WCAG AA."""
    canonical = get_canonical_party_name(partido)
    palette = PARTY_PALETTE.get(canonical, PARTY_PALETTE["Sin datos"])
    return {
        "nombre": canonical,
        "bg": palette["bg"],
        "fg": palette["fg"],
        "tint_fg": palette["tint_fg"],
    }


def get_party_color(partido: str) -> str:
    """Retorna el color hexadecimal de fondo del partido."""
    return get_party_meta(partido)["bg"]


def get_party_micro_icon(partido: str) -> str:
    """Genera el micro-escudo SVG con aria-hidden='true' para evitar lectura doble."""
    meta = get_party_meta(partido)
    canonical = meta["nombre"]
    bg = meta["bg"]
    fg = meta["fg"]
    short_map = {
        "Morena": "morena",
        "PAN": "PAN",
        "PRI": "PRI",
        "PRD": "PRD",
        "PVEM": "PVEM",
        "PT": "PT",
        "Movimiento Ciudadano": "MC",
        "PES": "PES",
        "Nueva Alianza": "NA",
    }
    short = short_map.get(canonical, "")
    if not short:
        return (
            f'<svg class="party-icon" aria-hidden="true" focusable="false" viewBox="0 0 20 20" width="14" height="14" fill="none">'
            f'<rect width="20" height="20" rx="3" fill="{bg}"/>'
            f'<circle cx="10" cy="8" r="3" fill="{fg}"/>'
            f'<path d="M5 17 C5 14 7.5 12.5 10 12.5 C12.5 12.5 15 14 15 17 Z" fill="{fg}"/></svg>'
        )
    width = "24" if canonical == "Morena" else "16"
    vb = "0 0 30 20" if canonical == "Morena" else "0 0 20 20"
    cx = "15" if canonical == "Morena" else "10"
    return (
        f'<svg class="party-icon" aria-hidden="true" focusable="false" viewBox="{vb}" width="{width}" height="14" fill="none">'
        f'<rect width="{"30" if canonical == "Morena" else "20"}" height="20" rx="3" fill="{bg}"/>'
        f'<text x="{cx}" y="13.5" fill="{fg}" font-size="6.2" font-weight="800" font-family="system-ui, sans-serif" text-anchor="middle">{short}</text></svg>'
    )


def detect_party_from_text(text: str) -> Optional[str]:
    """Detecta un partido mexicano dentro de un texto libre usando regex precompiladas."""
    t = (text or "").strip()
    if not t:
        return None
    for party_name, regex in _PARTY_TEXT_RULES:
        if regex.search(t):
            return party_name
    return None


def render_party_badge(partido: str) -> str:
    """Renderiza badge accesible de partido con contraste AA y SVG decorativo."""
    meta = get_party_meta(partido)
    safe_label = html.escape(meta["nombre"], quote=True)
    icon = get_party_micro_icon(meta["nombre"])
    return (
        f'<span class="party-badge" title="{safe_label}" '
        f'data-party-color="{meta["bg"]}" data-party-fg="{meta["fg"]}">'
        f'{icon}<span>{safe_label}</span></span>'
    )


def render_party_timeline_badge(partido: str, es_actual: bool = False) -> str:
    """Renderiza badge de línea de tiempo con contraste >= 4.5:1 en claro y oscuro."""
    meta = get_party_meta(partido)
    safe_canonical = html.escape(meta["nombre"], quote=True)
    icon = get_party_micro_icon(meta["nombre"])
    tag_actual = ' <span class="badge bg-success text-white ms-1">Actual</span>' if es_actual else ""
    return (
        f'<span class="party-timeline-badge d-inline-flex align-items-center gap-1 py-0 px-2 rounded-pill border" '
        f'style="border-color: {meta["bg"]}55 !important; color: {meta["tint_fg"]};" '
        f'title="Filiación política en este periodo: {safe_canonical}">'
        f'{icon}<span>{safe_canonical}</span>{tag_actual}</span>'
    )


def formatear_nombre_natural(nombre_raw: str) -> str:
    """Convierte 'ApellidoPaterno ApellidoMaterno Nombre(s)' a orden natural."""
    if not nombre_raw:
        return ""
    texto = " ".join(nombre_raw.strip().split())
    tokens = texto.split(" ")
    if len(tokens) <= 2:
        return texto
    particulas = {"de", "del", "de la", "de los", "de las", "san", "santa"}
    palabras = []
    i = 0
    while i < len(tokens):
        if i + 2 < len(tokens) and f"{tokens[i]} {tokens[i + 1]}".lower() in particulas:
            palabras.append(f"{tokens[i]} {tokens[i + 1]} {tokens[i + 2]}")
            i += 3
        elif i + 1 < len(tokens) and tokens[i].lower() in particulas:
            palabras.append(f"{tokens[i]} {tokens[i + 1]}")
            i += 2
        else:
            palabras.append(tokens[i])
            i += 1
    if len(palabras) == 3:
        return f"{palabras[2]} {palabras[0]} {palabras[1]}"
    if len(palabras) >= 4:
        return f"{' '.join(palabras[2:])} {palabras[0]} {palabras[1]}"
    return texto


def calcular_edad(fecha_nac: Optional[str]) -> Optional[int]:
    """Calcula la edad actual desde dd/mm/yyyy o yyyy-mm-dd."""
    if not fecha_nac:
        return None
    try:
        s = str(fecha_nac).strip()
        if "/" in s:
            d, m, y = [int(p) for p in s.split("/")[:3]]
        elif "-" in s:
            y, m, d = [int(p) for p in s.split("-")[:3]]
        else:
            return None
        born = date(y, m, d)
        today = date.today()
        return today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    except Exception:
        return None
