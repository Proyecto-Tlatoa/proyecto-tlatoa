# Guía de Solución de Problemas — Proyecto Tlatoa

> Diagnóstico rápido para fallas frecuentes en el servidor web FastAPI, la PWA estática y los clientes Alpha.

---

## 1. Servidor Web Principal (Python / FastAPI)

### Error `ModuleNotFoundError` (`orjson`, `pydantic_settings`, `PIL`, `fastapi`)
- Para ejecutar el servidor web completo instala las dependencias en un entorno virtual:
  ```bash
  python3 -m venv .venv && source .venv/bin/activate
  pip install -r requirements.txt
  ```
- Si solo ejecutas los scripts CLI de compilación o pruebas base con la librería estándar de Python 3:
  - [`app/core/config.py`](../app/core/config.py) cuenta con respaldo para cargar `.env` sin `pydantic_settings`.
  - [`app/services/catalog_sources.py`](../app/services/catalog_sources.py) cambia automáticamente a `json` estándar cuando no existe `orjson`.
  - En `/electoral`, si `Pillow` no está instalado, las cargas se rechazan de forma segura con HTTP `415` hasta contar con `Pillow` activo (nunca se almacenan archivos crudos `.bin`).

### Cambié un archivo en `storage/data/json/` y no aparece en pantalla
- **Causa:** El runtime usa un índice SQLite compilado en `storage/cache/tlatoa_index.sqlite` basado en la huella (`fingerprint`) de los archivos JSON.
- **Solución:** Elimina el caché y reinicia el servidor:
  ```bash
  rm -f storage/cache/tlatoa_index.sqlite
  uvicorn app.main:app --host 127.0.0.1 --port 8000
  ```

### Directorios faltantes en `storage/`
Si clonaste el repositorio limpio en un entorno restringido, asegúrate de crear los directorios de trabajo locales:
```bash
mkdir -p storage/logs storage/data/json storage/raw/photos storage/staging storage/cache storage/auditoria storage/electoral
```

---

## 2. PWA Estática Offline (`pages/`)

### La página muestra datos viejos tras una actualización
- **Causa:** El navegador conserva en caché el catálogo anterior vía Service Worker (`pages/sw.js`).
- **Solución:** Recarga forzando limpieza de caché (`Ctrl+Shift+R`), o verifica que recompilaste con [`tools/build_pages_site.py`](../tools/build_pages_site.py) (que genera un hash único en `CACHE_NAME` y copia CSS/imágenes).

### Abrí `pages/index.html` directamente como archivo local (`file://`) y no carga resultados
- **Causa:** Por seguridad CORS del navegador, `fetch('./data/search_index.json')` no está permitido bajo protocolo `file://`.
- **Solución:** Sírvelo con un servidor HTTP local simple:
  ```bash
  python3 -m http.server 8080 --directory pages
  ```

---

## 3. Clientes Nativos (`Alpha`): Escritorio Rust y Android

> Ambos clientes se encuentran en etapa **Alpha** para pruebas locales desconectadas. Para uso estable en producción o consulta diaria se recomienda la PWA (`pages/`) o el servidor FastAPI (`app/`).

### Desktop (`crates/tlatoa-desktop`): inicia en "Modo Diagnóstico (Muestra)"
- **Causa:** El ejecutable no encontró `storage/tlatoa.db` junto al binario ni en los directorios esperados.
- **Solución:** Compila la base de datos e indícala por parámetro:
  ```bash
  python3 tools/build_mobile_db.py
  ./tlatoa-desktop --db storage/tlatoa.db
  ```

### Desktop (`crates/tlatoa-desktop`): en Linux/macOS aparece "Permiso denegado"
```bash
chmod +x tlatoa-desktop
./tlatoa-desktop
```

### Android (`android/`): advertencia de "fuente desconocida" o firma en pruebas
- Las compilaciones descargadas fuera de tienda muestran avisos estándar de Android / Play Protect.
- Las compilaciones `release` en CI solo firman con certificados cuando existen las variables `TLATOA_KEYSTORE_PATH`, `TLATOA_KEYSTORE_PASS`, `TLATOA_KEY_ALIAS` y `TLATOA_KEY_PASS`; sin ellas se genera un APK `debug` de prueba.
- Si agregaste datos nuevos, vuelve a ejecutar `python3 tools/build_mobile_db.py` y copia `storage/tlatoa.db` a `android/app/src/main/assets/tlatoa.db` antes de compilar.

---

**Documentos relacionados:** [`README.md`](../README.md) · [`ARQUITECTURA.md`](ARQUITECTURA.md) · [`GUIA_DATOS_Y_OPERACION.md`](GUIA_DATOS_Y_OPERACION.md)
