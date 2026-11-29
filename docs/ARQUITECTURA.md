# Arquitectura del Sistema — Proyecto Tlatoa

> Visión técnica real del repositorio: pipeline unificado SQLite FTS5, servidor web principal, PWA estática y clientes experimentales.

---

## 1. Principios de diseño

1. **Fuente única de verdad en JSON:** Todos los registros históricos y vigentes viven en archivos estructurados bajo `storage/data/json/`, versionados en Git sin requerir MySQL ni PostgreSQL.
2. **Compilador único SQLite FTS5:** [`app/services/catalog_builder.py`](../app/services/catalog_builder.py) normaliza e indexa todos los JSON en un solo esquema SQLite FTS5 usado por FastAPI (`storage/cache/tlatoa_index.sqlite`), los clientes offline (`storage/tlatoa.db`) y la PWA (`pages/data/search_index.json`).
3. **Experiencia universal sin rastreadores:** El servidor FastAPI (`app/`) y la PWA estática (`pages/`) operan sin CDNs de terceros, sin Proxys externos de imágenes y con soporte de Modo Oscuro y accesibilidad WCAG 2.1 AA.
4. **Modularidad estricta:** Cada módulo Python y plantilla HTML en `app/` se mantiene debajo de 400 líneas.

---

## 2. Flujo de datos entre componentes

```mermaid
flowchart TD
    JSON["storage/data/json/\n(Datasets canónicos UTF-8)"] --> CB["app/services/catalog_builder.py\n(Normalización + FTS5 + Capas de mapa)"]
    CB --> CACHE["storage/cache/tlatoa_index.sqlite"]
    CB -->|"tools/build_mobile_db.py"| DB["storage/tlatoa.db"]
    CB -->|"tools/build_pages_site.py"| PJSON["pages/data/search_index.json"]

    CACHE --> WEB["app/main.py\n(FastAPI + Jinja2 :8000)"]
    PJSON --> PWA["pages/\n(PWA Offline + Service Worker)"]
    DB --> DESK["crates/tlatoa-desktop\n(Cliente Rust + Slint)"]
    DB --> ANDR["android/ + iosApp/\n(Kotlin Compose Multiplatform + JNI/C-ABI)"]
```

*Nota histórica:* El antiguo prototipo en PHP y MySQL fue retirado tras concluir la migración al stack Python + SQLite FTS5.

---

## 3. Estructura del repositorio

| Directorio | Rol real | Estado |
|---|---|---|
| `app/core/` | Configuración (`config.py`), plantillas (`templates.py`) y primitivas de seguridad (`security.py`) | Activo |
| `app/routers/` | Rutas web (`web.py`, `web_politicos.py`, `web_explorador.py`, `presidentes.py`), API REST (`api.py`) y auditoría electoral (`electoral.py`) | Activo |
| `app/services/` | Compilador SQLite (`catalog_builder.py`, `catalog_sources.py`, `catalog_federal.py`, `catalog_local_exec.py`, `db_store.py`) y servicios de dominio | Activo |
| `app/templates/` | Vistas Jinja2 modulares y parciales accesibles (`< 400` líneas cada archivo) | Activo |
| `assets/` | CSS (`tlatoa.css`, `mapa.css`, `explorador.css`, `politico.css`), JS sin código inline y vendor Bootstrap local | Activo |
| `pages/` | PWA estática offline-first (`index.html`, `sw.js`, `site.webmanifest`, `data/search_index.json`) | Activo |
| `crates/` | Workspace Rust (`tlatoa-core` con exports JNI + C-ABI `XCFramework`, y `tlatoa-desktop` nativo con **Slint** + `renderer-software` + AccessKit) | **Alpha** |
| `android/` e `iosApp/` | App móvil compartida en **Kotlin + Compose Multiplatform** (`:shared` desde Android 5.0 `minSdk 21` + `:app` Android + shell SwiftUI `iosApp/`) enlazada a `tlatoa-core` | **Alpha** |
| `tools/` | Utilidades CLI (`build_mobile_db.py`, `build_pages_site.py`, `safe_overwrite.py`, `audit_encoding.py`, `run.ps1`) | Activo |
| `tests/` | Pruebas unitarias automatizadas (`unittest`) sobre seguridad, datos, compilación y accesibilidad | Activo |
| `storage/` | `data/json/` (datasets), `raw/` (fotos), `cache/` (índice runtime), `auditoria/` y `tlatoa.db` | Datos |

---

## 4. Controles de seguridad y calidad activos

- **Cabeceras HTTP y CSP (`app/main.py`):** Política `Content-Security-Policy` restrictiva (`script-src 'self'`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` y `Referrer-Policy`.
- **Auditoría electoral (`/electoral`):** Lectura por bloques de 64 KB con límite `413 Payload Too Large`, validación de firma binaria (`415 Unsupported Media Type` sin respaldo `.bin`), límite `Image.MAX_IMAGE_PIXELS = 25_000_000`, limpieza de metadatos EXIF/GPS y ejecución fuera del event loop (`asyncio.to_thread`).
- **API y exportación (`/api/`):** Límite de tasa con `SlidingWindowRateLimiter`, validación Pydantic en reportes (`ReporteAnomaliaPayload`), concurrencia en disco con `fcntl.flock` + `os.replace`, y neutralización de inyección de fórmulas CSV (`neutralize_csv_cell`).
- **Prevención XSS en cliente:** Escape estricto en JS (`TlatoaUI.escapeHtml` / `TlatoaPagesUtils.escapeHtml`), validación de URLs (`http/https`) y colores hexadecimales, y manejo delegado de eventos sin `onclick=` ni `onerror=` inline.

---

**Documentos relacionados:** [`DATA_SCHEMA.md`](DATA_SCHEMA.md) · [`PRESERVACION_Y_PRINCIPIOS.md`](PRESERVACION_Y_PRINCIPIOS.md) · [`GUIA_DATOS_Y_OPERACION.md`](GUIA_DATOS_Y_OPERACION.md)
