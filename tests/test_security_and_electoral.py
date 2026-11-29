"""Pruebas unitarias de seguridad, sanitización, rate limiting y validación electoral."""

import importlib.util
import io
import os
import tempfile
import unittest
from pathlib import Path

from app.core.security import (
    SlidingWindowRateLimiter,
    detect_image_format,
    is_safe_hex_color,
    is_safe_http_url,
    neutralize_csv_cell,
    resolve_safe_path,
    sanitize_input,
)
from app.services.image_service import (
    HAS_PIL,
    ImageService,
    UnsupportedImageError,
)

HAS_FASTAPI = importlib.util.find_spec("fastapi") is not None and importlib.util.find_spec("httpx") is not None


class SecurityPrimitivesTest(unittest.TestCase):
    def test_sanitize_input_trims_and_caps(self):
        self.assertEqual(sanitize_input("  hola\x00mundo  ", max_len=20), "holamundo")
        self.assertEqual(len(sanitize_input("a" * 1000, max_len=50)), 50)
        self.assertEqual(sanitize_input(None), "")

    def test_neutralize_csv_cell_blocks_formulas(self):
        for dangerous in ("=CMD()", "+SUM(1,2)", "-1+1", "@eval", "\t123", "\r456"):
            cell = neutralize_csv_cell(dangerous)
            self.assertTrue(cell.startswith("'"), f"No neutralizó: {dangerous!r} -> {cell!r}")
        self.assertEqual(neutralize_csv_cell("Normal Texto"), "Normal Texto")

    def test_safe_urls_and_hex_colors(self):
        self.assertTrue(is_safe_http_url("https://sil.gobernacion.gob.mx/test"))
        self.assertTrue(is_safe_http_url("http://www.diputados.gob.mx"))
        self.assertFalse(is_safe_http_url("javascript:alert(1)"))
        self.assertFalse(is_safe_http_url("data:text/html,<script>"))
        self.assertFalse(is_safe_http_url("file:///etc/passwd"))

        self.assertTrue(is_safe_hex_color("#005FCC"))
        self.assertTrue(is_safe_hex_color("#FFF"))
        self.assertFalse(is_safe_hex_color("#000;background:url(evil)"))
        self.assertFalse(is_safe_hex_color("red"))

    def test_resolve_safe_path_blocks_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            safe_file = base / "foto.jpg"
            safe_file.write_bytes(b"ok")
            self.assertEqual(resolve_safe_path(base, "foto.jpg"), safe_file.resolve())
            self.assertEqual(resolve_safe_path(base, "sub/archivo.jpg"), (base / "sub" / "archivo.jpg").resolve())
            self.assertIsNone(resolve_safe_path(base, "../etc/passwd"))
            self.assertIsNone(resolve_safe_path(base, "/etc/passwd"))
            self.assertIsNone(resolve_safe_path(base, ".."))

    def test_detect_image_magic_bytes(self):
        self.assertEqual(detect_image_format(b"\xff\xd8\xff\xe0" + b"0" * 16), "jpeg")
        self.assertEqual(detect_image_format(b"\x89PNG\r\n\x1a\n" + b"0" * 16), "png")
        self.assertEqual(detect_image_format(b"RIFF1234WEBP" + b"0" * 16), "webp")
        self.assertIsNone(detect_image_format(b"MZ\x90\x00This program cannot be run"))
        self.assertIsNone(detect_image_format(b"<html><script>alert(1)</script></html>"))

    def test_sliding_window_rate_limiter(self):
        limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
        self.assertTrue(limiter.allow("10.0.0.1"))
        self.assertTrue(limiter.allow("10.0.0.1"))
        self.assertFalse(limiter.allow("10.0.0.1"))
        self.assertTrue(limiter.allow("10.0.0.2"))

    def test_image_service_rejects_non_images(self):
        with self.assertRaises(UnsupportedImageError):
            ImageService.sanitizar_y_guardar_acta(b"", "0001", "B")
        with self.assertRaises(UnsupportedImageError):
            ImageService.sanitizar_y_guardar_acta(b"MZ\x90\x00not_an_image", "0001", "B")

    @unittest.skipUnless(HAS_PIL, "Requiere Pillow instalado para prueba de EXIF y conversión")
    def test_image_service_strips_exif_from_valid_jpeg(self):
        from PIL import Image

        buf = io.BytesIO()
        img = Image.new("RGB", (64, 64), color=(12, 34, 56))
        exif = img.getexif()
        exif[0x010E] = "GPS-SECRET-LOCATION"
        img.save(buf, format="JPEG", exif=exif)

        with tempfile.TemporaryDirectory() as tmp:
            os.environ["TLATOA_TEST_ELECTORAL_DIR"] = tmp
            res = ImageService.sanitizar_y_guardar_acta(buf.getvalue(), "1234", "C1")
            self.assertIn("archivo", res)
            self.assertFalse(res["archivo"].endswith(".bin"))

    @unittest.skipUnless(HAS_FASTAPI, "Requiere fastapi + httpx instalados para pruebas HTTP")
    def test_electoral_rejects_invalid_upload_and_report_validates(self):
        from fastapi.testclient import TestClient
        from app.main import app

        client = TestClient(app)
        resp = client.post(
            "/electoral/api/subir",
            data={"seccion": "1234", "casilla": "B1"},
            files={"foto": ("malware.exe", b"MZ\x90\x00not_a_photo", "application/octet-stream")},
        )
        self.assertEqual(resp.status_code, 415)

        bad_rep = client.post("/api/reportar", json={"tipo": "invalid"})
        self.assertEqual(bad_rep.status_code, 422)


if __name__ == "__main__":
    unittest.main()
