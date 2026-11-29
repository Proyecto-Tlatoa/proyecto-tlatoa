"""Configuración centralizada de Jinja2Templates con SandboxedEnvironment."""

import jinja2
from fastapi.templating import Jinja2Templates
from jinja2 import select_autoescape
from jinja2.sandbox import SandboxedEnvironment

from app.core.config import settings
from app.services.party_utils import (
    get_canonical_party_name,
    get_party_color,
    get_party_meta,
    get_party_micro_icon,
    render_party_badge,
    render_party_timeline_badge,
)

templates = Jinja2Templates(directory=str(settings.TEMPLATES_DIR))
templates.env = SandboxedEnvironment(
    loader=jinja2.FileSystemLoader(str(settings.TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "xml", "htm"]),
)
templates.env.globals["app_name"] = settings.APP_NAME
templates.env.globals["app_short_name"] = settings.APP_SHORT_NAME
templates.env.globals["app_tagline"] = settings.APP_TAGLINE
templates.env.globals["party_badge_func"] = render_party_badge
templates.env.globals["party_timeline_badge_func"] = render_party_timeline_badge
templates.env.globals["party_color_func"] = get_party_color
templates.env.globals["party_meta_func"] = get_party_meta
templates.env.globals["party_micro_icon_func"] = get_party_micro_icon
templates.env.globals["canonical_party_name_func"] = get_canonical_party_name
