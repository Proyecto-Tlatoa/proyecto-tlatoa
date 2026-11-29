"""Pruebas de integridad PWA (pages/), accesibilidad y regla <400 líneas en app/."""

import json
import re
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


class PagesAndQualityTest(unittest.TestCase):
    def test_app_files_strictly_under_400_lines(self):
        oversized = []
        for path in (ROOT_DIR / "app").rglob("*"):
            if path.is_file() and path.suffix in (".py", ".html"):
                line_count = len(path.read_text(encoding="utf-8").splitlines())
                if line_count >= 400:
                    oversized.append(f"{path.relative_to(ROOT_DIR)}: {line_count}")
        self.assertEqual(oversized, [], f"Archivos en app/ con >=400 líneas: {oversized}")

    def test_no_third_party_avatar_or_proxy_trackers(self):
        banned = (
            "ui-avatars.com",
            "via.placeholder.com",
            "images.weserv.nl",
            "es.wikipedia.org/api",
        )
        scan_dirs = [ROOT_DIR / "app" / "templates", ROOT_DIR / "assets" / "js", ROOT_DIR / "pages"]
        hits = []
        for sdir in scan_dirs:
            for path in sdir.rglob("*"):
                if path.is_file() and path.suffix in (".html", ".js") and "vendor" not in path.parts:
                    content = path.read_text(encoding="utf-8", errors="ignore")
                    for token in banned:
                        if token in content:
                            hits.append(f"{path.relative_to(ROOT_DIR)} contiene {token}")
        self.assertEqual(hits, [])

    def test_no_javascript_void_or_inline_onerror_in_templates_or_pages(self):
        targets = list((ROOT_DIR / "app" / "templates").rglob("*.html")) + [
            ROOT_DIR / "pages" / "index.html",
            ROOT_DIR / "pages" / "assets" / "js" / "app.js",
        ]
        bad = []
        for path in targets:
            txt = path.read_text(encoding="utf-8")
            if "javascript:void(0)" in txt:
                bad.append(f"{path.relative_to(ROOT_DIR)}: javascript:void(0)")
            if re.search(r"\bonerror\s*=", txt, re.IGNORECASE):
                bad.append(f"{path.relative_to(ROOT_DIR)}: inline onerror=")
        self.assertEqual(bad, [])

    def test_pages_build_artifacts_and_sw_cache_versioning(self):
        index_json = ROOT_DIR / "pages" / "data" / "search_index.json"
        self.assertTrue(index_json.exists(), "Falta pages/data/search_index.json")
        data = json.loads(index_json.read_text(encoding="utf-8"))
        self.assertGreater(len(data), 15000)
        sample = data[0]
        for key in ("s", "n", "p", "c", "r", "e", "k", "a"):
            self.assertIn(key, sample)

        sw_txt = (ROOT_DIR / "pages" / "sw.js").read_text(encoding="utf-8")
        self.assertRegex(sw_txt, r"const CACHE_NAME = 'tlatoa-pages-[0-9a-f]{10}';")

        for rel in (
            "pages/site.webmanifest",
            "assets/site.webmanifest",
            "pages/assets/icons/icon-192.png",
            "pages/assets/icons/icon-512.png",
            "pages/assets/icons/apple-touch-icon-180.png",
        ):
            self.assertTrue((ROOT_DIR / rel).exists(), f"Falta {rel}")

        # Validar que los manifests sean JSON válido
        json.loads((ROOT_DIR / "pages" / "site.webmanifest").read_text(encoding="utf-8"))
        root_mf = json.loads((ROOT_DIR / "assets" / "site.webmanifest").read_text(encoding="utf-8"))
        shortcut_urls = [s.get("url") for s in root_mf.get("shortcuts", [])]
        self.assertNotIn("/alcaldes", shortcut_urls)

        for cached_asset in ("./assets/js/map.js", "./assets/js/redirect404.js", "./data/mexico_paths.json"):
            self.assertIn(cached_asset, sw_txt, f"Falta {cached_asset} en pages/sw.js")

    def test_pages_mexico_paths_and_csp_accessibility(self):
        paths_json = ROOT_DIR / "pages" / "data" / "mexico_paths.json"
        self.assertTrue(paths_json.exists(), "Falta pages/data/mexico_paths.json")
        paths_data = json.loads(paths_json.read_text(encoding="utf-8"))
        self.assertEqual(len(paths_data), 32)
        for item in paths_data:
            for key in ("slug", "name", "d"):
                self.assertIn(key, item)
                self.assertTrue(item[key])

        html_targets = [ROOT_DIR / "pages" / "index.html", ROOT_DIR / "pages" / "404.html"]
        for html_path in html_targets:
            html_txt = html_path.read_text(encoding="utf-8")
            # Prohibido <script> sin atributo src (CSP script-src 'self')
            inline_scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", html_txt, re.IGNORECASE)
            self.assertEqual(inline_scripts, [], f"{html_path.name} contiene <script> inline")
            inline_handlers = re.findall(r"\bon(?:click|error|load|change|submit)\s*=", html_txt, re.IGNORECASE)
            self.assertEqual(inline_handlers, [], f"{html_path.name} contiene manejadores inline")

        for js_path in (ROOT_DIR / "pages" / "assets" / "js").glob("*.js"):
            js_txt = js_path.read_text(encoding="utf-8")
            js_handlers = re.findall(r"\bon(?:click|error|load|change|submit)\s*=", js_txt, re.IGNORECASE)
            self.assertEqual(js_handlers, [], f"{js_path.name} contiene manejadores inline")

        index_txt = (ROOT_DIR / "pages" / "index.html").read_text(encoding="utf-8")
        for required_token in (
            "skip-link",
            'aria-live="polite"',
            'aria-pressed=',
            'role="contentinfo"',
            "viewport-fit=cover",
            'id="methodologyModal"',
            'id="mexicoSvgMap"',
            'id="btnViewCards"',
            'id="btnViewList"',
        ):
            self.assertIn(required_token, index_txt, f"Falta {required_token} en pages/index.html")

        # Verificar que todos los recursos locales referenciados en index.html y 404.html existan
        for html_path in html_targets:
            html_txt = html_path.read_text(encoding="utf-8")
            refs = re.findall(r'(?:src|href)="(\./(?:assets|data)/[^"]+)"', html_txt)
            for ref in refs:
                target_file = (ROOT_DIR / "pages" / ref.lstrip("./")).resolve()
                self.assertTrue(target_file.exists(), f"Recurso faltante {ref} en {html_path.name}")

    def test_cross_environment_design_parity(self):
        root_css = (ROOT_DIR / "assets" / "css" / "tlatoa.css").read_text(encoding="utf-8")
        pages_css = (ROOT_DIR / "pages" / "assets" / "css" / "tlatoa.css").read_text(encoding="utf-8")
        self.assertEqual(root_css, pages_css, "pages/assets/css/tlatoa.css debe coincidir con assets/css/tlatoa.css")

        for token in (
            "aspect-ratio: 2400 / 1235",
            "object-fit: contain",
            ".tl-grid-full",
            ".btn-outline-dark",
            ".hero-observatory",
            ".kpi-tile",
            ".tl-footer",
        ):
            self.assertIn(token, root_css, f"Falta {token} en assets/css/tlatoa.css")

        for js_rel in (
            "assets/js/theme.js",
            "pages/assets/js/app.js",
            "pages/assets/js/redirect404.js",
        ):
            js_txt = (ROOT_DIR / js_rel).read_text(encoding="utf-8")
            self.assertIn("tlatoa-theme", js_txt, f"Falta clave unificada tlatoa-theme en {js_rel}")

        pages_index = (ROOT_DIR / "pages" / "index.html").read_text(encoding="utf-8")
        nav_container_match = re.search(r'<nav[^>]*class="[^"]*tl-navbar[^"]*"[^>]*>\s*<div class="([^"]+)"', pages_index)
        self.assertIsNotNone(nav_container_match)
        self.assertNotIn("flex-nowrap", nav_container_match.group(1), "El contenedor del navbar no debe usar flex-nowrap")


if __name__ == "__main__":
    unittest.main()
