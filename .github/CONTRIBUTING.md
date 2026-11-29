# Guía de Contribución — Proyecto Tlatoa

> Agradecemos tu interés en fortalecer la transparencia pública. No es necesario saber programar para colaborar con verificación de fuentes o reporte de anomalías.

## Formas de colaborar

| Perfil | Aportación esperada |
|---|---|
| **Datos / Investigación** | Validar fichas contra portales `.gob.mx`, reportar discrepancias o identificar fuentes primarias |
| **Desarrollo (Python / JS)** | Corrección de errores en `app/`, mejoras de accesibilidad WCAG 2.1 AA, rendimiento y pruebas `unittest` |
| **Extractores (`tools/`, `scrapers/`)** | Parsers reproducibles y limpieza previa al envío hacia el repositorio base `pulso-civico` |
| **Documentación y UX** | Claridad de textos, pruebas en dispositivos móviles y reporte de problemas |

## Flujo de trabajo técnico

1. Abre o comenta un **Issue** antes de iniciar cambios mayores para evitar trabajo duplicado.
2. Trabaja sobre una rama descriptiva (`feat/...`, `fix/...`, `data/...`, `docs/...`).
3. Prepara tu entorno local:

```bash
# Linux / macOS
cp .env.example .env
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```powershell
# Windows (PowerShell)
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

4. Antes de abrir Pull Request, ejecuta las validaciones completas documentadas en [`AGENTS.md`](../AGENTS.md) (`py_compile`, `audit_encoding.py`, `unittest`, `test_safe_overwrite.py`).

## Reglas editoriales y de código

- **Trazabilidad obligatoria:** Todo dato nuevo requiere `fuente_url` oficial y `fecha_extraccion`.
- **Neutralidad estricta:** Cero adjetivos, sesgos partidistas u opiniones personales en textos o código.
- **Límite de tamaño:** Ningún `.py` o `.html` bajo `app/` debe alcanzar o superar 400 líneas.
- **Seguridad y privacidad:** Cero secretos, cero datos personales privados, cero `git add .`.
- **Licencias:** Al contribuir aceptas que el código se publique bajo [`AGPL-3.0`](../LICENSE) y los datos bajo [`CC BY 4.0`](../docs/legal/DATA_LICENSE.md).

## Reportar un dato erróneo sin programar

Usa el botón **"Reportar inconsistencia"** dentro de la aplicación web o abre un Issue indicando: persona pública, dato actual erróneo, dato correcto y enlace oficial comprobable.

---

**Documentos relacionados:** [`README.md`](../README.md) · [`AGENTS.md`](../AGENTS.md) · [`GUIA_DATOS_Y_OPERACION.md`](../docs/GUIA_DATOS_Y_OPERACION.md) · [`PRESERVACION_Y_PRINCIPIOS.md`](../docs/PRESERVACION_Y_PRINCIPIOS.md) · [`DATA_SCHEMA.md`](../docs/DATA_SCHEMA.md)
