# Preservación de Datos y Principios de Trabajo

> Por qué es necesario respaldar la información pública oficial en México, bajo qué reglas operamos y qué medidas prácticas están activas hoy.

---

## 1. Por qué los datos públicos dejan de estar disponibles

Aunque la información sobre cargos, votaciones y trayectorias nace en portales oficiales, mantenerla accesible a lo largo del tiempo enfrenta varios problemas cotidianos:

1. **Enlaces rotos tras cambios de administración:** Al terminar una legislatura federal, un Congreso estatal o un ayuntamiento, los sitios previos suelen darse de baja, cambiar de dominio o reorganizar sus rutas sin redirecciones.
2. **Cambios institucionales y cierre de portales:** Las fusiones o reformas de dependencias provocan con frecuencia que repositorios anteriores queden fuera de línea o sin mantenimiento.
3. **Intermitencia técnica en sitios locales:** Algunos portales estatales y municipales sufren caídas prolongadas, certificados vencidos o publican actas en PDF escaneados difíciles de consultar.
4. **Actualizaciones que sobreescriben el historial:** En muchas fichas oficiales se reemplaza el dato vigente sin conservar el registro anterior (por ejemplo, cambios de grupo parlamentario o licencias).
5. **Dependencia de servidores en línea:** Si la consulta solo funciona conectado a un servidor central, cualquier falla de red impide revisar la información cuando se necesita.

Por estos motivos, **conservar copias locales organizadas antes de cada relevo institucional ayuda a evitar que registros ya publicados se vuelvan difíciles o imposibles de consultar después**.

---

## 2. Principios de trabajo

1. **Neutralidad fáctica:** La plataforma no publica opiniones, calificaciones ni adjetivos políticos. Muestra datos verificables (asistencias, comisiones, trayectoria, adscripción partidista y enlaces de origen).
2. **Fuente oficial obligatoria:** Todo dato debe incluir `fuente_url` oficial (`.gob.mx`, DOF, INE, congresos estatales o gacetas). Si un dato falta en la fuente, se registra `"Sin datos"` o `null`; nunca se supone ni se rellena.
3. **Respeto a la privacidad:** Solo se recopila información propia del cargo público (recinto, correo y conmutador institucional). No se almacenan domicilios, teléfonos particulares ni datos familiares.
4. **Reproducibilidad y acceso abierto:** Los conjuntos de datos provienen de extractores auditables en [`tools/`](../tools/) o [`scrapers/`](../scrapers/). Código bajo licencia [`AGPL-3.0`](../LICENSE) y datos bajo [`CC BY 4.0`](legal/DATA_LICENSE.md).

---

## 3. Plan práctico de preservación

Priorizamos herramientas simples y sostenibles con mantenimiento voluntario, separando lo que ya opera hoy de las mejoras pendientes y lo que queda fuera de alcance.

### A. Lo que ya funciona hoy

| Mecanismo | Para qué sirve | Cómo se comprueba |
|---|---|---|
| **Datasets JSON versionados en Git (`storage/data/json/`)** | Mantiene el historial legible en texto plano y permite revisar cada cambio | `git log` sobre archivos canónicos |
| **Base SQLite FTS5 compacta (`storage/tlatoa.db`)** | Permite buscar sin conexión en clientes locales | `python3 tools/build_mobile_db.py` |
| **PWA Estática Offline (`pages/`)** | Conserva una copia consultable en el navegador tras la primera carga | `python3 tools/build_pages_site.py` |
| **Sobreescritura con respaldo (`tools/safe_overwrite.py`)** | Evita reemplazar archivos válidos por JSON rotos, fechas viejas o listas incompletas | `python3 tools/test_safe_overwrite.py` |
| **Revisión UTF-8 (`tools/audit_encoding.py`)** | Detecta problemas de codificación antes de publicar | `python3 tools/audit_encoding.py` |

### B. Mejoras prioritarias a corto plazo

1. **Uso constante de `sha256_evidencia`:** Incluir la huella SHA-256 del documento original en cada extractor nuevo para comprobar si un archivo cambió respecto a la descarga inicial.
2. **Respaldo de URLs críticas en archivos web públicos:** Guardar enlaces clave de gacetas y perfiles en servicios como Wayback Machine antes de cambios de legislatura.
3. **Copias externas del repositorio:** Fomentar réplicas del repositorio Git y de `storage/tlatoa.db` en distintos equipos o servidores comunitarios para no depender de un solo alojamiento.

### C. Qué se evita por complejidad innecesaria

Para mantener el proyecto ligero y manejable, **no se contempla a corto plazo**:
- Anclajes en blockchain o contratos Layer-2 mientras la tarea principal siga siendo extraer y limpiar correctamente datos de portales `.gob.mx`.
- Infraestructura IPFS o redes P2P dedicadas sin equipo de soporte continuo.
- Clústeres de bases de datos pesadas (PostgreSQL/MySQL) para uso ciudadano o local.

---

## 4. Privacidad en la operación diaria

- Tanto la aplicación web ([`app/main.py`](../app/main.py)) como la PWA (`pages/`) funcionan sin rastreadores de terceros, cookies publicitarias ni proxys externos de imágenes.
- Las fotografías enviadas al módulo de revisión ciudadana (`/electoral`) se validan por firma de archivo y se limpian de metadatos EXIF/GPS antes de guardarse.

---

**Documentos relacionados:** [`README.md`](../README.md) · [`ARQUITECTURA.md`](ARQUITECTURA.md) · [`FUENTES.md`](FUENTES.md) · [`GUIA_DATOS_Y_OPERACION.md`](GUIA_DATOS_Y_OPERACION.md)
