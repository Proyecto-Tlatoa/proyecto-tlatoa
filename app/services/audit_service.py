"""Servicio de auditoría ciudadana y envío seguro de reportes."""

import html
import json
import logging
import os
import secrets
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from app.core.config import settings
from app.core.security import is_safe_http_url, sanitize_input

try:
    import fcntl
    HAS_FCNTL = True
except ImportError:
    fcntl = None  # type: ignore[assignment]
    HAS_FCNTL = False

try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    httpx = None  # type: ignore[assignment]
    HAS_HTTPX = False

logger = logging.getLogger(__name__)
_WRITE_LOCK = threading.Lock()


class AuditService:
    """Gestiona reportes ciudadanos en storage/data/auditoria/reportes.json."""

    def __init__(self, storage_dir: Path | None = None) -> None:
        self.storage_dir = storage_dir or (settings.BASE_DIR / "storage" / "data" / "auditoria")
        self.reports_file = self.storage_dir / "reportes.json"

    def _ensure_storage(self) -> None:
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        if not self.reports_file.exists():
            self._atomic_write_json(self.reports_file, [])

    def _read_reports(self) -> List[Dict[str, Any]]:
        if not self.reports_file.exists():
            return []
        try:
            data = json.loads(self.reports_file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception as exc:
            logger.warning("Error leyendo %s: %s", self.reports_file, exc)
            return []

    def _atomic_write_json(self, file_path: Path, data: Any) -> None:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(data, ensure_ascii=False, indent=2)
        fd, tmp_name = tempfile.mkstemp(
            prefix=".tmp_reportes_",
            suffix=".json",
            dir=str(file_path.parent),
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp_file:
                tmp_file.write(payload)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
            os.replace(tmp_name, file_path)
        except Exception:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    def _append_report(self, record: Dict[str, Any]) -> None:
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        lock_path = self.storage_dir / ".reportes.lock"
        with _WRITE_LOCK:
            with open(lock_path, "a+", encoding="utf-8") as lock_fh:
                if HAS_FCNTL and fcntl is not None:
                    fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX)
                try:
                    reports = self._read_reports()
                    reports.append(record)
                    self._atomic_write_json(self.reports_file, reports)
                finally:
                    if HAS_FCNTL and fcntl is not None:
                        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)

    def submit_report(self, payload: Dict[str, Any], ip: str, user_agent: str) -> Dict[str, Any]:
        """Valida y persiste un reporte ciudadano de anomalía sin bloquear Telegram."""
        if not isinstance(payload, dict):
            return {
                "ok": False,
                "error": "Formato de reporte inválido.",
            }

        categoria = sanitize_input(payload.get("categoria", ""), max_len=80)
        detalle = sanitize_input(payload.get("detalle", ""), max_len=2000)
        if not categoria or len(detalle) < 5:
            return {
                "ok": False,
                "error": "Por favor selecciona la categoría de la anomalía y describe brevemente el hallazgo.",
            }

        raw_checks = payload.get("checkmarks", [])
        if not isinstance(raw_checks, list):
            raw_checks = [str(raw_checks)]
        clean_checks = [
            sanitize_input(c, max_len=120)
            for c in raw_checks[:20]
            if sanitize_input(c, max_len=120)
        ]

        fuente_url = sanitize_input(payload.get("fuente_url", ""), max_len=500)
        if fuente_url and not is_safe_http_url(fuente_url):
            fuente_url = ""
        email = sanitize_input(payload.get("contacto_email", ""), max_len=160)

        filtros_raw = payload.get("filtros_activos") or payload.get("contexto_tecnico")
        filtros_activos: Any = None
        if filtros_raw:
            if isinstance(filtros_raw, str):
                trimmed = filtros_raw[:4000]
                try:
                    filtros_activos = json.loads(trimmed)
                except Exception:
                    filtros_activos = trimmed
            elif isinstance(filtros_raw, (dict, list)):
                filtros_activos = filtros_raw

        suffix = secrets.token_hex(4).upper()
        now_utc = datetime.now(timezone.utc)
        ticket_id = f"REP-{now_utc.strftime('%Y%m%d')}-{suffix}"

        origen_url = sanitize_input(payload.get("origen_url", ""), max_len=500)
        if origen_url and not is_safe_http_url(origen_url):
            origen_url = ""

        record = {
            "ticket_id": ticket_id,
            "fecha_iso": now_utc.isoformat(),
            "fecha_humana": now_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "ip": sanitize_input(ip, max_len=64),
            "user_agent": sanitize_input(user_agent, max_len=255),
            "origen": {
                "tipo": sanitize_input(payload.get("origen_tipo", "politico"), max_len=40) or "politico",
                "id": sanitize_input(payload.get("origen_id", ""), max_len=120),
                "nombre": sanitize_input(payload.get("origen_nombre", ""), max_len=200),
                "url": origen_url,
            },
            "categoria": categoria,
            "checkmarks": clean_checks,
            "detalle": detalle,
            "filtros_activos": filtros_activos,
            "fuente_url": fuente_url,
            "contacto_email": email,
            "estado": "pendiente",
            "notas_auditoria": [],
        }

        self._append_report(record)

        return {
            "ok": True,
            "ticket_id": ticket_id,
            "record": record,
            "mensaje": f"Reporte recibido exitosamente. Folio asignado: {ticket_id}",
        }

    def format_telegram_message(self, report: Dict[str, Any]) -> Dict[str, Any]:
        """Construye payload seguro para Telegram con HTML completamente escapado."""
        ticket_id = html.escape(str(report.get("ticket_id", "REP-0000")), quote=True)
        origen = report.get("origen") or {}
        nombre = html.escape(str(origen.get("nombre") or "Expediente General"), quote=True)
        origen_url = str(origen.get("url") or "")
        categoria = html.escape(
            str(report.get("categoria", "anomalia")).replace("_", " ").title(),
            quote=True,
        )
        detalle = html.escape(str(report.get("detalle", "")), quote=True)
        fuente_url = str(report.get("fuente_url") or "")
        fecha = html.escape(str(report.get("fecha_humana", "")), quote=True)
        ip = html.escape(str(report.get("ip", "0.0.0.0")), quote=True)

        text = (
            f"🚩 <b>NUEVO REPORTE DE ANOMALÍA</b>\n"
            f"<b>Folio:</b> <code>{ticket_id}</code>\n\n"
            f"👤 <b>Expediente:</b> {nombre}\n"
            f"🏷️ <b>Categoría:</b> {categoria}\n"
        )

        checks = report.get("checkmarks") or []
        if checks:
            safe_checks = ", ".join(html.escape(str(c), quote=True) for c in checks)
            text += f"📋 <b>Detalles:</b> <i>{safe_checks}</i>\n"

        text += f"\n💬 <b>Descripción del ciudadano:</b>\n<i>\"{detalle}\"</i>\n"

        if is_safe_http_url(fuente_url) and fuente_url.startswith("http"):
            safe_href = html.escape(fuente_url, quote=True)
            text += f'\n🔗 <b>Fuente aportada:</b> <a href="{safe_href}">Enlace Oficial de Respaldo</a>\n'

        text += f"\n🕒 <b>Fecha:</b> {fecha}\n🌐 <b>IP / Auditoría:</b> <code>{ip}</code>"

        buttons = []
        if origen_url.startswith("http") and "localhost" not in origen_url and "127.0.0.1" not in origen_url:
            buttons.append({"text": "🔍 Ver Ficha en Web", "url": origen_url})
        if fuente_url.startswith("http") and "localhost" not in fuente_url and "127.0.0.1" not in fuente_url:
            buttons.append({"text": "🔗 Fuente Oficial", "url": fuente_url})

        return {"text": text, "buttons": buttons}

    async def dispatch_telegram_async(self, report: Dict[str, Any]) -> bool:
        """Envía la alerta a Telegram sin bloquear el event loop."""
        enabled = os.getenv("TELEGRAM_NOTIFICATIONS_ENABLED", "false").lower() in ("true", "1", "yes")
        if not enabled:
            return False

        token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        topic_id = os.getenv("TELEGRAM_TOPIC_ID", "").strip()
        if not token or not chat_id or not HAS_HTTPX or httpx is None:
            return False

        formatted = self.format_telegram_message(report)
        payload: Dict[str, Any] = {
            "chat_id": chat_id,
            "text": formatted["text"],
            "parse_mode": "HTML",
        }
        if formatted["buttons"]:
            payload["reply_markup"] = json.dumps({"inline_keyboard": [formatted["buttons"]]})
        if topic_id:
            try:
                payload["message_thread_id"] = int(topic_id)
            except ValueError:
                pass

        try:
            url = f"https://api.telegram.org/bot{token}/sendMessage"
            async with httpx.AsyncClient(timeout=6.0) as client:
                resp = await client.post(url, data=payload)
                if resp.status_code == 200:
                    return bool(resp.json().get("ok"))
        except Exception as exc:
            logger.warning("Telegram dispatch error: %s", exc)
        return False


audit_service = AuditService()
