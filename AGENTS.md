# AGENTS.md — Directivas para Asistentes de IA y Desarrolladores

> Reglas operativas vigentes de **Proyecto Tlatoa**. Toda intervención debe ceñirse a la arquitectura real del repositorio.

## 1. Stack Activo y Alcance Real
- **Web principal:** Python 3 + FastAPI ([`app/main.py`](app/main.py)) + Jinja2 ([`app/templates/`](app/templates/)) sobre puerto `8000`.
- **Índice unificado:** SQLite FTS5 compilado desde JSON por [`app/services/catalog_builder.py`](app/services/catalog_builder.py) hacia `storage/cache/tlatoa_index.sqlite` (runtime web) y `storage/tlatoa.db` (clientes offline).
- **PWA estática offline:** Generada en `pages/` mediante [`tools/build_pages_site.py`](tools/build_pages_site.py).
- **Clientes nativos (`Alpha`):** Binario de escritorio en Rust (`crates/tlatoa-desktop`) y app Android (`android/`), actualmente experimentales y dependientes de `storage/tlatoa.db`.

## 2. Mapa de Carpetas (Permisos de Edición)
| Ruta | Contenido | Política |
|---|---|---|
| `app/` (`core/`, `routers/`, `services/`, `schemas/`, `templates/`) | Backend FastAPI y vistas HTML | Zona principal de desarrollo |
| `assets/` (`css/`, `js/`, `img/`) | Recursos estáticos web compartidos | Editar al cambiar estilos o scripts |
| `pages/` | PWA estática (`index.html`, `sw.js`, JS/CSS) | Editar UI estática; compilar índice con `tools/` |
| `tools/` y `tests/` | Compiladores CLI, auditoría y pruebas `unittest` | Agregar validaciones y pruebas aquí |
| `crates/` y `android/` | Clientes nativos `Alpha` (Rust y Kotlin) | Parches de seguridad y mantenimiento acotado |
| `storage/data/json/` | Datasets canónicos versionados | Solo mediante [`tools/safe_overwrite.py`](tools/safe_overwrite.py); nunca a mano |
| `storage/raw/` | Fotografías y descargas crudas | Solo lectura |

## 3. Neutralidad, Trazabilidad y Privacidad
1. **Neutralidad fáctica estricta:** Cero adjetivos, opiniones editoriales o descalificaciones hacia actores o partidos políticos. Si un dato falta, usar `"Sin datos"` o `null`; nunca inferir afiliaciones partidistas.
2. **Fuente oficial verificable:** Todo dato público debe incluir `fuente_url` oficial (`.gob.mx`, DOF, INE, Gacetas o Congresos). Prohibido inventar cifras o fechas.
3. **Privacidad de datos:** Registrar únicamente información inherente al cargo público (recinto, correo o conmutador institucional). Prohibido almacenar domicilios, teléfonos particulares o datos familiares.

## 4. Reglas Técnicas Obligatorias
1. **Límite de tamaño:** Todo archivo `.py` o `.html` bajo `app/` debe mantenerse estrictamente **por debajo de 400 líneas**. Modularizar en servicios, routers o parciales antes de excederlo.
2. **Cero dependencias nuevas:** No añadir paquetes en `requirements.txt` ni dependencias externas en navegador sin aprobación explícita.
3. **Cero rastreadores o proxies externos:** Prohibido invocar `ui-avatars.com`, `via.placeholder.com`, `images.weserv.nl` o APIs de terceros en plantillas o scripts cliente.
4. **Cumplimiento CSP (`script-src 'self'`):** No usar `<script>` con código inline, `javascript:void(0)`, ni manejadores inline (`onclick=`, `onerror=`). Todo JS va en `assets/js/` o `pages/assets/js/`.
5. **Seguridad y secretos:** Cero credenciales en código (usar `.env` con base en `.env.example`). URLs siempre portables (sin rutas locales ni dominios hardcodeados).
6. **Lectura acotada:** Leer rangos específicos (`StartLine` / `EndLine`) en lugar de volcar archivos completos sin necesidad.
7. **Control de versiones:** Usar commits convencionales (`feat:`, `fix:`, `data:`, `docs:`, `refactor:`, `chore:`). **Nunca ejecutar `git add .`**; preparar archivos individualmente.

## 5. Validación en Lote
Ejecutar al finalizar cada bloque de cambios:

```bash
# Linux / macOS
python3 -m py_compile app/main.py app/core/*.py app/routers/*.py app/services/*.py app/schemas/*.py tools/*.py
python3 tools/audit_encoding.py
python3 -m unittest discover -s tests -v
python3 tools/test_safe_overwrite.py
git status --short
```

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy Bypass -File .\tools\run.ps1 health
powershell -ExecutionPolicy Bypass -File .\tools\run.ps1 git:status
```

## 6. Documentación de Referencia
- Preservación de datos y principios: [`docs/PRESERVACION_Y_PRINCIPIOS.md`](docs/PRESERVACION_Y_PRINCIPIOS.md)
- Arquitectura técnica: [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md)
- Contratos y esquema JSON/SQLite: [`docs/DATA_SCHEMA.md`](docs/DATA_SCHEMA.md)
- Fuentes oficiales y brechas de cobertura: [`docs/FUENTES.md`](docs/FUENTES.md)
- Operación, extractores y sobreescritura segura: [`docs/GUIA_DATOS_Y_OPERACION.md`](docs/GUIA_DATOS_Y_OPERACION.md)
- Solución de problemas: [`docs/SOLUCION_DE_PROBLEMAS.md`](docs/SOLUCION_DE_PROBLEMAS.md)
