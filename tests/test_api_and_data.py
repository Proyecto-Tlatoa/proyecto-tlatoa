"""Pruebas de normalización de partidos/estudios, índice SQLite FTS5 y servicios de datos."""

import json
import sqlite3
import unittest

from app.core.config import settings
from app.services.catalog_builder import ensure_index
from app.services.education_service import EducationService
from app.services.explorador_service import consultar_explorador
from app.services.party_utils import (
    get_canonical_party_name,
    normalizar_entidad,
    render_party_badge,
)
from app.services.politicos_service import (
    buscar_rapido,
    get_politico_by_slug,
    total_politicos_count,
)
from app.services.presidentes_service import get_presidentes_list


class DataAndCatalogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db_path = ensure_index(settings.INDEX_DB_PATH)

    def test_party_normalization_and_neutrality(self):
        self.assertNotEqual(get_canonical_party_name("PANAL"), "PAN")
        self.assertEqual(get_canonical_party_name("Nueva Alianza"), "Nueva Alianza")
        self.assertEqual(get_canonical_party_name("PANAL"), "Nueva Alianza")
        self.assertEqual(get_canonical_party_name(""), "Sin datos")
        self.assertEqual(normalizar_entidad("DF"), "ciudad-de-mexico")
        self.assertEqual(normalizar_entidad("Edo. Méx."), "estado-de-mexico")
        badge = render_party_badge("PANAL")
        self.assertIn("aria-hidden=\"true\"", badge)
        self.assertNotIn("PAN<", badge)

    def test_education_word_boundaries(self):
        svc = EducationService()
        res_uaa = svc.analizar_texto_estudio("Licenciatura en Derecho en la UAA")
        self.assertEqual(res_uaa["institucion_nombre"], "UAA")
        self.assertNotEqual(res_uaa["institucion_nombre"], "UAS")
        res_ug = svc.analizar_texto_estudio("Maestría en Administración Pública en la UGTO")
        self.assertEqual(res_ug["institucion_nombre"], "Universidad de Guanajuato")
        self.assertNotEqual(res_ug["institucion_nombre"], "UAT")
        res_dip = svc.analizar_texto_estudio("Diplomado en Finanzas Públicas")
        self.assertEqual(res_dip["nivel"], svc.NIVEL_CONTINUA)

    def test_sqlite_index_populated_and_neutral(self):
        total = total_politicos_count()
        self.assertGreater(total, 15000)

        conn = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
        try:
            pres_cnt = conn.execute(
                "SELECT COUNT(*) FROM politicos WHERE categoria = 'presidente'"
            ).fetchone()[0]
            self.assertEqual(pres_cnt, len(get_presidentes_list()))

            # Verificar que no haya trayectorias duplicadas por (slug, cargo, periodo)
            dup_cnt = conn.execute(
                """
                SELECT COUNT(*) FROM (
                    SELECT slug, cargo, periodo, COUNT(*) AS c
                    FROM trayectorias
                    GROUP BY slug, cargo, periodo
                    HAVING c > 1
                )
                """
            ).fetchone()[0]
            self.assertEqual(dup_cnt, 0)
        finally:
            conn.close()

    def test_politico_detail_is_json_serializable_no_circular_refs(self):
        hits = buscar_rapido("garcia", limite=5)
        self.assertTrue(len(hits) > 0)
        for item in hits:
            detail = get_politico_by_slug(item["slug"])
            self.assertIsNotNone(detail)
            # Debe serializar sin ValueError por referencia circular
            dumped = json.dumps(detail, ensure_ascii=False)
            self.assertIn(item["slug"], dumped)

    def test_explorador_service_returns_consistent_shape(self):
        res = consultar_explorador(cargo="gobernador", limit=10)
        self.assertIn("items", res)
        self.assertIn("kpis", res)
        self.assertGreater(res["total_filtrados"], 0)
        self.assertLessEqual(len(res["items"]), 10)


if __name__ == "__main__":
    unittest.main()
