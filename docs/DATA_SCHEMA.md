# Esquema y Contratos de Datos — Proyecto Tlatoa

> Contratos estándar para archivos JSON canónicos (`storage/data/json/`) y esquema real compilado en SQLite FTS5.

---

## 1. Reglas generales para datasets JSON

Todo archivo JSON integrado bajo `storage/data/json/` debe cumplir:
- Codificación **UTF-8 sin BOM**, nombres de campo en `snake_case` y fechas ISO `YYYY-MM-DD`.
- **Metadatos obligatorios:** `fuente_url` oficial verificable y `fecha_extraccion` dentro de `metadata` (o por registro en cronologías históricas).
- **Valores faltantes:** usar `null` (nunca `"N/D"` o inventar datos). Para adscripción partidista no acreditada se normaliza a `"Sin datos"` o `"Sin Partido"`.
- **Neutralidad y entidades:** siglas oficiales (`MORENA`, `PAN`, `PRI`, `PVEM`, `PT`, `MC`, `PRD`, `Nueva Alianza` sin confundir `PANAL` con `PAN`) y entidades homologadas vía [`app/services/party_utils.py`](../app/services/party_utils.py) (ejemplo: `DF` -> `ciudad-de-mexico`).

---

## 2. Frescura, vigencia y archivos históricos

- **Vigente:** registro cuyo corte de extracción o mandato corresponde al periodo constitucional activo en la fuente oficial `.gob.mx`.
- **Histórico (`storage/data/historico.json`):** los archivos de legislaturas cerradas conservan intactos sus partidos, fechas y `fuente_url`, pero quedan listados en `storage/data/historico.json`.
- **Orden de desempate (`es_activo`):** [`app/services/catalog_local_exec.py`](../app/services/catalog_local_exec.py) indexa primero los archivos vigentes (`es_activo = 1`) y después los históricos (`es_activo = 0`) para evitar que un registro histórico reciente por número de legislatura (ej. ALDF VII) marque como activo a un exlegislador.
- **Contraste (`storage/data/contraste/`):** las actualizaciones provenientes de fuentes secundarias o desfasadas se almacenan separadas en contraste y nunca sobrescriben un archivo canónico oficial.

---

## 3. Contratos JSON por entidad

### A. Legislador federal o local

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `referencia_sil` | string | Recomendado | Identificador en la fuente oficial (SIL-SEGOB u órgano local) |
| `slug` | string | Recomendado | Identificador canónico estable (si falta, se deriva por `slugify`) |
| `nombre_completo` | string | Sí | Nombre oficial sin títulos honoríficos |
| `camara` | string | Sí | `Diputados`, `Senadores` o nombre del congreso local |
| `legislatura` | int | Sí | Número arábigo de legislatura (ej. `66` para LXVI) |
| `partido` | string | Sí | Siglas oficiales del grupo parlamentario |
| `principio_eleccion` | string | Sí | Mayoría relativa, Representación proporcional o Primera minoría |
| `entidad` | string | Sí | Entidad federativa oficial INEGI |
| `distrito` | string\|null | No | Distrito electoral o circunscripción |
| `tipo_cargo` | string | No | `Propietario` o `Suplente` |
| `suplente_nombre` | string\|null | No | Nombre del relevo legal registrado |
| `correo_institucional`, `telefono`, `ubicacion_oficina` | string\|null | No | Únicamente datos oficiales del recinto |
| `comisiones`, `trayectoria_politica`, `escolaridad_detalle`, `iniciativas` | array | No | Arreglos cronológicos o temáticos estructurados |
| `metadata` | object | Sí | `{fuente_url, fecha_extraccion, sha256_evidencia?}` |

### B. Mandato municipal y alcaldías (`alcaldes` / `municipios/{cvegeo}.json`)

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `cvegeo` | string | Sí | Clave INEGI única de 5 dígitos (`01001` a `32058`) |
| `entidad`, `municipio` | string | Sí | Nombres oficiales de entidad y municipio/alcaldía |
| `cve_ent`, `cve_mun` | int | Sí | Claves numéricas oficiales INEGI |
| `nombre_completo` | string | Sí | Titular de la presidencia municipal o alcaldía |
| `periodo`, `ano_inicio`, `ano_fin` | string/int | Sí | Periodo constitucional (ej. `2024-2027`) |
| `partido`, `es_vigente` | string/bool | Sí | Siglas/coalición y vigencia del mandato |
| `margen_victoria`, `segundo_lugar`, `partido_segundo_lugar` | float/string\|null | No | Datos electorales oficiales cuando existen en cómputos |
| `metadata` | object | Sí | `{fuente_url, fecha_extraccion}` |

### C. Poder ejecutivo estatal y federal (`ejecutivo/*.json`)

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `slug` | string | Sí | Identificador URL único |
| `entidad` | string | Sí | Estado representado (o `México` en ejecutivo federal) |
| `nombre_completo` | string | Sí | Nombre oficial del mandatario |
| `tipo_mandato` | string | Sí | `Constitucional`, `Sustituto`, `Interino`, `Regente` o equivalente |
| `fecha_inicio` / `periodo_inicio`, `fecha_conclusion` / `periodo_fin` | string/int | Sí | Fechas o años del mandato |
| `partido`, `es_vigente` | string/bool | Sí | Siglas partidistas y vigencia actual (`regentes_*` siempre `false`) |
| `fuente_url` / `metadata` | object/string | Sí | Enlace oficial al DOF, BOE/POE, Gaceta o cómputo electoral |

### D. Votaciones y asistencias (`asistencias_*_leg_*.json`, votaciones)

| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `id_votacion_origen` | int | Sí | Folio o identificador en el portal legislativo |
| `camara`, `legislatura`, `fecha`, `titulo` | string/int | Sí | Órgano, periodo, fecha ISO y asunto oficial |
| `totales` | object | Sí | `{favor, contra, abstencion, ausentes, total}` |
| `votos_individuales` | array | No | `[{referencia, nombre, partido, voto}]` |

---

## 4. Esquema compilado en SQLite FTS5

[`app/services/catalog_builder.py`](../app/services/catalog_builder.py) compila todos los JSON hacia `storage/cache/tlatoa_index.sqlite` y `storage/tlatoa.db` con las siguientes tablas principales:

| Tabla | Propósito | Clave / Índice clave |
|---|---|---|
| `meta` | Huella de origen y versión de esquema (`SCHEMA_VERSION`) | `key` (PK) |
| `politicos` | Padrón maestro unificado de representantes activos e históricos | `slug` (UNIQUE), índices en `entidad_slug`, `partido_slug`, `(categoria, es_activo)`, `legislatura` |
| `politicos_fts` | Tabla virtual FTS5 (`unicode61 remove_diacritics 2`) para búsqueda rápida tolerante a acentos | `slug UNINDEXED, nombre, partido, cargo, entidad` |
| `politicos_leg` | Instantánea de legisladores por número de legislatura federal (`LXVI`..`LVII`) | `(legislatura, slug, camara)` |
| `trayectorias` | Cargos múltiples por persona sin colisión entre mandatos | `UNIQUE(slug, cargo, periodo)` |
| `mapa_capas` | Agregados precalculados neutrales por entidad y capa (`diputados`, `senadores`, `gobernadores`, `alcaldes`, `congresos_locales`) | `(legislatura, capa, estado_slug)` |
| `comisiones` | Comisiones legislativas y lista de integrantes | `(legislatura, slug)` |
| `explorador_items` | Registros desnormalizados y filtros multidimensionales para `/explorador` y CSV | `id` (PK), `slug`, `nivel_tipo`, `cargo_tipo`, `entidad_slug`, `partido_slug` |

---

**Documentos relacionados:** [`ARQUITECTURA.md`](ARQUITECTURA.md) · [`FUENTES.md`](FUENTES.md) · [`GUIA_DATOS_Y_OPERACION.md`](GUIA_DATOS_Y_OPERACION.md)
