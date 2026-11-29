#!/usr/bin/env python3
"""
Compilador del sitio estático PWA para GitHub Pages (Proyecto Tlatoa).
Usa el índice unificado de app.services.catalog_builder para exportar search_index.json,
sincronizar assets/fotos sin huérfanos, generar iconos PNG PWA y versionar pages/sw.js.
"""

import hashlib
import json
import re
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.core.config import settings  # noqa: E402
from app.services.catalog_builder import ensure_index  # noqa: E402
from app.services.catalog_sources import categorize_cargo  # noqa: E402

PAGES_DIR = ROOT_DIR / "pages"
DATA_DIR = PAGES_DIR / "data"
ASSETS_DIR = PAGES_DIR / "assets"
ICONS_DIR = ASSETS_DIR / "icons"


def _sync_pwa_icons(src_assets: Path) -> None:
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    tecolote_png = src_assets / "tecolote.png"
    if not tecolote_png.exists():
        return
    try:
        from PIL import Image
        with Image.open(tecolote_png) as img:
            base = img.convert("RGBA")
            for size, name in ((180, "apple-touch-icon-180.png"), (192, "icon-192.png"), (512, "icon-512.png")):
                resized = base.resize((size, size))
                resized.save(ICONS_DIR / name, "PNG")
                if size in (192, 512):
                    resized.save(src_assets / f"icon-{size}.png", "PNG")
            resized_180 = base.resize((180, 180))
            resized_180.save(src_assets / "apple-touch-icon-180.png", "PNG")
    except Exception:
        for name in ("apple-touch-icon-180.png", "icon-192.png", "icon-512.png"):
            shutil.copy2(tecolote_png, ICONS_DIR / name)
        shutil.copy2(tecolote_png, src_assets / "icon-192.png")
        shutil.copy2(tecolote_png, src_assets / "icon-512.png")
        shutil.copy2(tecolote_png, src_assets / "apple-touch-icon-180.png")


def _write_pages_manifest() -> None:
    manifest = {
        "name": "Proyecto Tlatoa — Observatorio Cívico",
        "short_name": "Tlatoa",
        "description": "Buscador ciudadano offline-first de representantes públicos en México con fuentes oficiales.",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "background_color": "#F2F2F7",
        "theme_color": "#005FCC",
        "lang": "es",
        "dir": "ltr",
        "icons": [
            {"src": "./assets/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
            {"src": "./assets/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
        ],
    }
    (PAGES_DIR / "site.webmanifest").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _update_sw_version(build_hash: str) -> None:
    sw_path = PAGES_DIR / "sw.js"
    if not sw_path.exists():
        return
    txt = sw_path.read_text(encoding="utf-8")
    updated = re.sub(
        r"const CACHE_NAME = ['\"][^'\"]+['\"];",
        f"const CACHE_NAME = 'tlatoa-pages-{build_hash}';",
        txt,
        count=1,
    )
    sw_path.write_text(updated, encoding="utf-8")


def build() -> None:
    print("🚀 Compilando sitio estático PWA para GitHub Pages...")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (PAGES_DIR / ".nojekyll").touch()

    src_assets = ROOT_DIR / "assets"
    for filename in ("banner.png", "tecolote.png", "favicon.svg", "favicon.ico"):
        src_file = src_assets / filename
        if src_file.exists():
            shutil.copy2(src_file, ASSETS_DIR / filename)

    _sync_pwa_icons(src_assets)
    _write_pages_manifest()

    for subdir in ("vendor", "css", "img"):
        src_sub = src_assets / subdir
        dest_sub = ASSETS_DIR / subdir
        if src_sub.exists():
            if subdir != "css" and dest_sub.exists():
                shutil.rmtree(dest_sub)
            shutil.copytree(src_sub, dest_sub, dirs_exist_ok=True)

    # Sincronizar fotos limpiando huérfanos anteriores
    dest_photos = ASSETS_DIR / "photos"
    if dest_photos.exists():
        shutil.rmtree(dest_photos)
    dest_photos.mkdir(parents=True, exist_ok=True)

    local_photo_files = set()
    for src_dir in (ROOT_DIR / "storage" / "raw" / "photos", src_assets / "img" / "presidentes"):
        if not src_dir.exists():
            continue
        for ext in ("*.jpg", "*.png", "*.webp"):
            for p_file in src_dir.glob(ext):
                shutil.copy2(p_file, dest_photos / p_file.name)
                local_photo_files.add(p_file.name)

    db_path = ensure_index(settings.INDEX_DB_PATH)
    output_path = DATA_DIR / "search_index.json"

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    rows = conn.execute(
        """
        SELECT slug, nombre_completo, partido, partido_color, cargo, categoria,
               camara, entidad, es_activo, foto_url, fuente_url, datos_json
        FROM politicos
        ORDER BY es_activo DESC, nombre_completo ASC
        """
    ).fetchall()
    conn.close()

    items = []
    for slug, nombre, partido, color, cargo, categoria, camara, entidad, es_activo, foto, fuente, dj_str in rows:
        dj = json.loads(dj_str) if dj_str else {}
        ref_sil = str(dj.get("referencia_sil") or "")
        final_foto = ""
        slug_base = slug.replace("-mexico", "")

        if foto and Path(foto).name in local_photo_files:
            final_foto = f"./assets/photos/{Path(foto).name}"
        elif f"{slug}.jpg" in local_photo_files:
            final_foto = f"./assets/photos/{slug}.jpg"
        elif f"{slug_base}.jpg" in local_photo_files:
            final_foto = f"./assets/photos/{slug_base}.jpg"
        elif ref_sil and f"{ref_sil}.jpg" in local_photo_files:
            final_foto = f"./assets/photos/{ref_sil}.jpg"
        elif foto and foto.startswith("https://"):
            final_foto = foto

        cat_final = categoria or categorize_cargo(cargo, camara)
        items.append({
            "s": slug,
            "n": nombre,
            "p": partido or "Sin datos",
            "c": color or "#59616B",
            "r": cargo or "Servidor Público",
            "e": entidad or "México",
            "k": cat_final,
            "a": int(es_activo or 0),
            "f": final_foto,
            "u": fuente or "",
        })

    serialized = json.dumps(items, ensure_ascii=False, separators=(",", ":"))
    output_path.write_text(serialized, encoding="utf-8")
    build_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:10]
    _update_sw_version(build_hash)
    create_404()

    size_mb = output_path.stat().st_size / (1024 * 1024)
    print(f"✅ Catálogo Pages compilado: {len(items):,} registros ({size_mb:.2f} MB) | SW hash: {build_hash}")


def create_404() -> None:
    p404 = PAGES_DIR / "404.html"
    content = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Página no encontrada — Proyecto Tlatoa</title>
    <link rel="icon" type="image/svg+xml" href="./assets/favicon.svg">
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #F4F5F8;
            color: #1A1A1E;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            margin: 0;
            text-align: center;
            padding: 20px;
        }
        .box {
            background: #FFFFFF;
            padding: 40px 32px;
            border-radius: 16px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.06);
            max-width: 440px;
        }
        .btn {
            display: inline-block;
            margin-top: 20px;
            padding: 12px 24px;
            background: #005FCC;
            color: #FFF;
            text-decoration: none;
            border-radius: 8px;
            font-weight: 600;
        }
    </style>
</head>
<body>
    <main class="box">
        <div style="font-size:3.5rem;margin-bottom:8px;" aria-hidden="true">🦉</div>
        <h1 style="margin:0 0 8px;font-size:1.5rem;">Página no encontrada</h1>
        <p style="color:#4B5563;font-size:0.95rem;margin:0 0 16px;">
            La ruta solicitada no existe o fue movida.
        </p>
        <a id="btnHome" href="./" class="btn">Volver al Observatorio</a>
    </main>
    <script>
        (function () {
            var segs = window.location.pathname.split('/').filter(Boolean);
            var last = segs.length ? segs[segs.length - 1] : '';
            var base = window.location.pathname.indexOf('/proyecto-tlatoa/') !== -1 ? '/proyecto-tlatoa/' : '/';
            var btn = document.getElementById('btnHome');
            if (btn) btn.href = base;
            if (last && last !== '404' && last !== '404.html') {
                window.location.replace(base + '#q=' + encodeURIComponent(last));
            }
        })();
    </script>
</body>
</html>
"""
    p404.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    build()
