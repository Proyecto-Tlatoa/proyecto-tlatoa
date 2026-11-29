# Guía de Datos, Extractores y Operación Segura

> Procedimiento único para reportar anomalías, desarrollar extractores y actualizar datasets sin corromper la base histórica.

---

## 1. Aportar o corregir datos sin programar

Cualquier ciudadano, investigador o periodista puede reportar discrepancias o aportar documentos oficiales verificables:

1. **Desde la web activa:** Utiliza el botón **"Reportar inconsistencia"** en la ficha del representante (`/politicos/{slug}`) o en la barra de reporte (`/api/reportar`).
2. **Desde GitHub:** Abre un Issue indicando:
   - Nombre completo del representante y cargo/entidad.
   - Dato incorrecto o faltante vs. dato acreditado.
   - Enlace directo (`fuente_url`) al portal `.gob.mx`, Gaceta o DOF.
3. **Higiene previa al adjuntar evidencias:** Si compartes capturas o documentos PDF descargados de fuentes públicas, elimina metadatos locales (ubicación GPS o usuario de equipo) antes de enviarlos; en la ruta `/electoral` el servidor realiza limpieza automática de EXIF/GPS, pero es buena práctica hacerlo desde origen.

---

## 2. Convención y desarrollo de extractores

### Política de Pull Requests
Proyecto Tlatoa es un fork independiente. Si desarrollas mejoras o nuevos extractores de aplicación general sobre los datasets base, canalízalos también hacia el repositorio upstream [`elpulsocivico/pulso-civico`](https://github.com/elpulsocivico/pulso-civico).

### Nomenclatura de archivos en `storage/data/json/`
- **Congreso Federal:** `congreso_union_leg_<numero>.json` y `legisladores_entidad_<estado>_leg_<numero>.json`
- **Congresos Locales:** `congreso_<estado_slug>_leg_<numero>.json`
- **Ejecutivo:** `ejecutivo/gobernadores_<estado_slug>.json`, `ejecutivo/presidencia_mexico.json`
- **Municipios y cabildos:** `municipios/<cvegeo>.json`, `cabildos/...`

### Opciones de extracción
1. **Scripts en Python (`tools/`):** Recomendado para parseo estructurado, PDFs y procesamiento por lotes con `urllib`/`httpx` respetando `robots.txt` y pausas de al menos 1 segundo entre peticiones.
2. **Motor sandbox Lua + Rust (`scrapers/`):** Usa APIs restringidas (`tlatoa.http_get` con timeout de 15s, `tlatoa.slugify`, `tlatoa.read_file` bajo `storage/` y `tlatoa.write_file` **restringido a `storage/staging/`**; las librerías `os`, `io`, `debug` y `package` de Lua están deshabilitadas).

```bash
# Compilar y ejecutar scraper Lua (requiere Rust y feature scraper)
cargo build --release -p tlatoa-core --features scraper
./target/release/tlatoa-cli scrape scrapers/template.lua
```

---

## 3. Protocolo obligatorio de actualización (Sobreescritura Segura)

Nunca sobrescribas a mano un dataset canónico en `storage/data/json/` ni borres `storage/tlatoa.db` antes de validar el lote nuevo. El flujo obligatorio mediante [`tools/safe_overwrite.py`](../tools/safe_overwrite.py) protege contra JSON rotos, fechas anteriores regresivas, fuga de datos personales y caídas abruptas de registros.

```bash
# 1. Validar esquema y codificación del archivo nuevo (sin escribir)
python3 tools/safe_overwrite.py validate --file /tmp/nuevo_leg66.json
python3 tools/audit_encoding.py

# 2. Simular reemplazo sobre el JSON destino (dry-run)
python3 tools/safe_overwrite.py json \
  --src /tmp/nuevo_leg66.json \
  --dest storage/data/json/congreso_union_leg_66.json \
  --dry-run

# 3. Aplicar sobreescritura atómica (crea respaldo SHA-256 en storage/data/backup/)
python3 tools/safe_overwrite.py json \
  --src /tmp/nuevo_leg66.json \
  --dest storage/data/json/congreso_union_leg_66.json

# 4. Recompilar SQLite FTS5 offline y la PWA estática (con guardas de integridad)
rm -f storage/cache/tlatoa_index.sqlite
python3 tools/build_mobile_db.py
python3 tools/build_pages_site.py
```

### Recuperación ante fallos
- **El archivo JSON quedó incorrecto tras reemplazar:** Restaura el respaldo automático en `storage/data/backup/<nombre>.<timestamp>.json` usando `safe_overwrite.py json --src <backup> --dest <destino> --force`.
- **La compilación de `tlatoa.db` abortó:** Si el total cae más del 5% (`--allow-drop-pct`) o debajo de 15,000 registros (`--min-total`), o si falla `PRAGMA integrity_check`, `build_mobile_db.py` aborta dejando intacta la base anterior.
- **El servidor web no refleja los datos:** Elimina `storage/cache/tlatoa_index.sqlite` (o reinicia FastAPI) para regenerar el índice con el nuevo fingerprint de `storage/data/json/`.

---

**Documentos relacionados:** [`DATA_SCHEMA.md`](DATA_SCHEMA.md) · [`FUENTES.md`](FUENTES.md) · [`SOLUCION_DE_PROBLEMAS.md`](SOLUCION_DE_PROBLEMAS.md)
