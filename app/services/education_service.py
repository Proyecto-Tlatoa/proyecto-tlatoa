"""Servicio de clasificación académica de figuras públicas (sin falsos positivos)."""

import unicodedata
from typing import Any, Dict, List

from app.services.education_catalog import (
    DISCIPLINE_RULES,
    INSTITUTION_HINT_RE,
    INSTITUTION_RULES,
)


class EducationService:
    NIVEL_DOCTORADO = "doctorado"
    NIVEL_MAESTRIA = "maestria"
    NIVEL_LICENCIATURA = "licenciatura"
    NIVEL_TRUNCA = "trunca"
    NIVEL_PREPARATORIA = "preparatoria"
    NIVEL_BASICA = "basica"
    NIVEL_CONTINUA = "continua"
    NIVEL_SIN_REGISTRO = "sin_registro"

    NIVELES_CONFIG: Dict[str, Dict[str, Any]] = {
        NIVEL_DOCTORADO: {
            "codigo": NIVEL_DOCTORADO,
            "label": "Doctorado",
            "icono": "mortarboard-fill",
            "badge_class": "bg-purple-subtle text-purple border-purple-subtle",
            "color": "#6f42c1",
            "peso": 6,
        },
        NIVEL_MAESTRIA: {
            "codigo": NIVEL_MAESTRIA,
            "label": "Maestría / Especialidad",
            "icono": "award-fill",
            "badge_class": "bg-primary-subtle text-primary border-primary-subtle",
            "color": "#0d6efd",
            "peso": 5,
        },
        NIVEL_LICENCIATURA: {
            "codigo": NIVEL_LICENCIATURA,
            "label": "Licenciatura / Ingeniería",
            "icono": "book-half",
            "badge_class": "bg-success-subtle text-success border-success-subtle",
            "color": "#198754",
            "peso": 4,
        },
        NIVEL_TRUNCA: {
            "codigo": NIVEL_TRUNCA,
            "label": "Carrera Trunca / Pasante",
            "icono": "exclamation-triangle-fill",
            "badge_class": "bg-warning-subtle text-dark border-warning-subtle",
            "color": "#9A6700",
            "peso": 3,
        },
        NIVEL_PREPARATORIA: {
            "codigo": NIVEL_PREPARATORIA,
            "label": "Bachillerato / Preparatoria",
            "icono": "building",
            "badge_class": "bg-info-subtle text-info-emphasis border-info-subtle",
            "color": "#0B6E82",
            "peso": 2,
        },
        NIVEL_CONTINUA: {
            "codigo": NIVEL_CONTINUA,
            "label": "Diplomado / Educación Continua",
            "icono": "patch-check",
            "badge_class": "bg-secondary-subtle text-secondary border-secondary-subtle",
            "color": "#475569",
            "peso": 2,
        },
        NIVEL_BASICA: {
            "codigo": NIVEL_BASICA,
            "label": "Educación Básica",
            "icono": "journal-bookmark",
            "badge_class": "bg-secondary-subtle text-secondary border-secondary-subtle",
            "color": "#6c757d",
            "peso": 1,
        },
        NIVEL_SIN_REGISTRO: {
            "codigo": NIVEL_SIN_REGISTRO,
            "label": "No reportado / Sin registro",
            "icono": "question-circle",
            "badge_class": "bg-light text-muted border",
            "color": "#6B7280",
            "peso": 0,
        },
    }

    TIPO_INSTITUCION_PUBLICA = "publica"
    TIPO_INSTITUCION_PRIVADA = "privada"
    TIPO_INSTITUCION_MIXTA = "mixta"
    TIPO_INSTITUCION_NO_DETERMINADA = "no_determinada"

    INSTITUCIONES_CONFIG: Dict[str, Dict[str, Any]] = {
        TIPO_INSTITUCION_PUBLICA: {
            "codigo": TIPO_INSTITUCION_PUBLICA,
            "label": "Universidad Pública",
            "icono": "bank",
            "badge_class": "bg-primary-subtle text-primary border-primary-subtle",
            "color": "#0d6efd",
        },
        TIPO_INSTITUCION_PRIVADA: {
            "codigo": TIPO_INSTITUCION_PRIVADA,
            "label": "Universidad Privada",
            "icono": "mortarboard",
            "badge_class": "bg-info-subtle text-info-emphasis border-info-subtle",
            "color": "#0B6E82",
        },
        TIPO_INSTITUCION_MIXTA: {
            "codigo": TIPO_INSTITUCION_MIXTA,
            "label": "Formación Mixta (Pública y Privada)",
            "icono": "shuffle",
            "badge_class": "bg-purple-subtle text-purple border-purple-subtle",
            "color": "#6f42c1",
        },
        TIPO_INSTITUCION_NO_DETERMINADA: {
            "codigo": TIPO_INSTITUCION_NO_DETERMINADA,
            "label": "No Especificada en Ficha",
            "icono": "question-circle",
            "badge_class": "bg-light text-muted border",
            "color": "#6B7280",
        },
    }

    @staticmethod
    def _normalizar(texto: str) -> str:
        if not texto:
            return ""
        norm = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("utf-8")
        return " ".join(norm.lower().split())

    def _collect_items(self, politico: Dict[str, Any]) -> List[str]:
        items: List[str] = []
        invalid = {"no disponible", "sin registro", "n/a", "ninguno", "no reportado", "sin datos"}

        def add_if_valid(txt: Any) -> None:
            if not isinstance(txt, str):
                return
            clean = txt.strip()
            if clean and clean.lower() not in invalid:
                items.append(clean)

        for key in ("escolaridad_items", "escolaridad_detalle", "escolaridad", "grado_academico", "trayectoria_academica"):
            val = politico.get(key)
            if isinstance(val, str):
                add_if_valid(val)
            elif isinstance(val, list):
                for entry in val:
                    if isinstance(entry, dict):
                        add_if_valid(entry.get("experiencia") or entry.get("estudio") or entry.get("grado") or "")
                    elif isinstance(entry, str):
                        add_if_valid(entry)

        add_if_valid(politico.get("ultimo_grado_estudios"))
        add_if_valid(politico.get("preparacion_academica"))
        return list(dict.fromkeys(items))

    def clasificar_politico(self, politico: Dict[str, Any]) -> Dict[str, Any]:
        """Clasifica el historial educativo de un actor y retorna grado máximo y detalle."""
        items_dedup = self._collect_items(politico)
        if not items_dedup:
            sin_reg_info = self.NIVELES_CONFIG[self.NIVEL_SIN_REGISTRO]
            return {
                "grado_maximo": self.NIVEL_SIN_REGISTRO,
                "grado_maximo_label": "Sin Registro",
                "nivel_codigo": self.NIVEL_SIN_REGISTRO,
                "grado_info": sin_reg_info,
                "titulo_destacado": "Sin registro académico reportado",
                "disciplina_principal": "No especificada",
                "tiene_trunca": False,
                "total_estudios": 0,
                "estudios_clasificados": [],
                "institucion_resumen": {
                    "tipo_predominante": self.TIPO_INSTITUCION_NO_DETERMINADA,
                    "info": self.INSTITUCIONES_CONFIG[self.TIPO_INSTITUCION_NO_DETERMINADA],
                    "tiene_publica": False,
                    "tiene_privada": False,
                    "instituciones": [],
                    "alma_mater_destacada": "No especificada en ficha",
                },
            }

        estudios_clasificados = []
        grado_maximo_key = self.NIVEL_SIN_REGISTRO
        max_peso = -1
        titulo_destacado = items_dedup[0]
        tiene_trunca = False
        disciplinas: List[str] = []
        tiene_pub = False
        tiene_priv = False
        nombres_instituciones: List[str] = []

        for estudio_str in items_dedup:
            clasificacion = self.analizar_texto_estudio(estudio_str)
            estudios_clasificados.append(clasificacion)
            if clasificacion["es_trunca"]:
                tiene_trunca = True
            if clasificacion["disciplina"] != "Otra / General":
                disciplinas.append(clasificacion["disciplina"])
            tipo_inst = clasificacion.get("institucion_tipo", self.TIPO_INSTITUCION_NO_DETERMINADA)
            if tipo_inst == self.TIPO_INSTITUCION_PUBLICA:
                tiene_pub = True
            elif tipo_inst == self.TIPO_INSTITUCION_PRIVADA:
                tiene_priv = True
            inst_nom = clasificacion.get("institucion_nombre", "")
            if inst_nom and inst_nom != "No especificada en ficha":
                nombres_instituciones.append(inst_nom)

            peso = self.NIVELES_CONFIG.get(clasificacion["nivel"], {}).get("peso", 0)
            if peso > max_peso:
                max_peso = peso
                grado_maximo_key = clasificacion["nivel"]
                titulo_destacado = estudio_str

        nombres_inst_dedup = list(dict.fromkeys(nombres_instituciones))
        if tiene_pub and tiene_priv:
            tipo_pred = self.TIPO_INSTITUCION_MIXTA
        elif tiene_pub:
            tipo_pred = self.TIPO_INSTITUCION_PUBLICA
        elif tiene_priv:
            tipo_pred = self.TIPO_INSTITUCION_PRIVADA
        else:
            tipo_pred = self.TIPO_INSTITUCION_NO_DETERMINADA

        grado_info = self.NIVELES_CONFIG.get(grado_maximo_key, self.NIVELES_CONFIG[self.NIVEL_SIN_REGISTRO])
        return {
            "grado_maximo": grado_maximo_key,
            "grado_maximo_label": grado_info["label"],
            "nivel_codigo": grado_maximo_key,
            "grado_info": grado_info,
            "titulo_destacado": titulo_destacado,
            "disciplina_principal": disciplinas[0] if disciplinas else "General / Diversa",
            "tiene_trunca": tiene_trunca,
            "total_estudios": len(items_dedup),
            "estudios_clasificados": estudios_clasificados,
            "institucion_resumen": {
                "tipo_predominante": tipo_pred,
                "info": self.INSTITUCIONES_CONFIG[tipo_pred],
                "tiene_publica": tiene_pub,
                "tiene_privada": tiene_priv,
                "instituciones": nombres_inst_dedup,
                "alma_mater_destacada": nombres_inst_dedup[0] if nombres_inst_dedup else "No especificada en ficha",
            },
        }

    def determinar_categoria_agrupada(self, grado_maximo: str) -> str:
        if grado_maximo in (self.NIVEL_DOCTORADO, self.NIVEL_MAESTRIA):
            return "posgrados"
        if grado_maximo == self.NIVEL_LICENCIATURA:
            return "licenciatura"
        return "media-trunca"

    def analizar_texto_estudio(self, texto: str) -> Dict[str, Any]:
        norm = self._normalizar(texto)
        es_trunca = any(w in norm for w in (
            "trunca", "trunco", "pasante", "inconcluso", "creditos concluidos", "estudios no concluidos",
        ))

        if any(w in norm for w in ("doctorado", "phd", "posdoctorado")):
            nivel = self.NIVEL_TRUNCA if es_trunca else self.NIVEL_DOCTORADO
        elif any(w in norm for w in ("maestria", "master", "especialidad", "posgrado")):
            nivel = self.NIVEL_TRUNCA if es_trunca else self.NIVEL_MAESTRIA
        elif any(w in norm for w in (
            "licenciatura", "ingenieria", "medico cirujano", "abogado", "abogada",
            "contador", "arquitecto", "profesor", "carrera tecnica superior",
        )):
            nivel = self.NIVEL_TRUNCA if es_trunca else self.NIVEL_LICENCIATURA
        elif es_trunca:
            nivel = self.NIVEL_TRUNCA
        elif "diplomado" in norm or "seminario" in norm or "certificacion" in norm:
            nivel = self.NIVEL_CONTINUA
        elif any(w in norm for w in ("bachillerato", "preparatoria", "vocacional", "medio superior", "tecnico")):
            nivel = self.NIVEL_PREPARATORIA
        elif any(w in norm for w in ("secundaria", "primaria", "basica")):
            nivel = self.NIVEL_BASICA
        elif any(w in norm for w in ("universidad", "facultad", "instituto tecnologico")):
            nivel = self.NIVEL_TRUNCA if es_trunca else self.NIVEL_LICENCIATURA
        else:
            nivel = self.NIVEL_SIN_REGISTRO

        disciplina = self.detectar_disciplina(norm)
        institucion = self.clasificar_institucion(texto)
        return {
            "texto_original": texto,
            "nivel": nivel,
            "nivel_info": self.NIVELES_CONFIG.get(nivel, self.NIVELES_CONFIG[self.NIVEL_SIN_REGISTRO]),
            "es_trunca": es_trunca,
            "disciplina": disciplina,
            "institucion_tipo": institucion["tipo"],
            "institucion_nombre": institucion["nombre"],
            "institucion_extranjera": institucion["es_extranjera"],
            "institucion_info": self.INSTITUCIONES_CONFIG.get(
                institucion["tipo"], self.INSTITUCIONES_CONFIG[self.TIPO_INSTITUCION_NO_DETERMINADA]
            ),
        }

    def clasificar_institucion(self, texto: str) -> Dict[str, Any]:
        norm = self._normalizar(texto).replace("universdiad", "universidad")
        if not INSTITUTION_HINT_RE.search(norm):
            return {"tipo": self.TIPO_INSTITUCION_NO_DETERMINADA, "nombre": "No especificada en ficha", "es_extranjera": False}
        for regex, tipo, nombre, extranjera in INSTITUTION_RULES:
            if regex.search(norm):
                return {"tipo": tipo, "nombre": nombre, "es_extranjera": extranjera}
        return {"tipo": self.TIPO_INSTITUCION_NO_DETERMINADA, "nombre": "No especificada en ficha", "es_extranjera": False}

    def detectar_disciplina(self, norm: str) -> str:
        for regex, label in DISCIPLINE_RULES:
            if regex.search(norm):
                return label
        return "Otra / General"

    def generar_metricas(self, politicos: List[Dict[str, Any]]) -> Dict[str, Any]:
        total = len(politicos)
        conteos = {
            k: {
                "codigo": k, "label": c["label"], "icono": c["icono"],
                "badge_class": c["badge_class"], "color": c["color"],
                "cantidad": 0, "porcentaje": 0.0,
            }
            for k, c in self.NIVELES_CONFIG.items()
        }
        if total == 0:
            return {
                "total_legisladores": 0, "niveles": conteos,
                "resumen_posgrados": {"total": 0, "porcentaje": 0.0},
                "resumen_licenciaturas": {"total": 0, "porcentaje": 0.0},
                "resumen_media_trunca": {"total": 0, "porcentaje": 0.0, "truncas": 0, "preparatoria": 0, "basica": 0, "sin_registro": 0},
                "resumen_truncas": {"total": 0, "porcentaje": 0.0, "total_con_mencion_trunca": 0},
                "resumen_media_basica": {"total": 0, "porcentaje": 0.0},
                "por_camara": {}, "por_partido": {}, "top_disciplinas": {}, "top_instituciones": {},
            }

        por_camara: Dict[str, Dict[str, int]] = {}
        por_partido: Dict[str, Dict[str, int]] = {}
        disc_cnt: Dict[str, int] = {}
        inst_cnt: Dict[str, int] = {}
        con_trunca_flag = 0

        for pol in politicos:
            analisis = pol.get("perfil_academico")
            if not analisis or "grado_maximo" not in analisis:
                analisis = self.clasificar_politico(pol)
            nivel = analisis.get("grado_maximo", self.NIVEL_SIN_REGISTRO)
            if nivel not in conteos:
                nivel = self.NIVEL_SIN_REGISTRO
            conteos[nivel]["cantidad"] += 1
            if analisis.get("tiene_trunca"):
                con_trunca_flag += 1
            cam = pol.get("camara", "Diputados")
            part = pol.get("partido", "Sin Partido")
            por_camara.setdefault(cam, {k: 0 for k in self.NIVELES_CONFIG})[nivel] += 1
            por_partido.setdefault(part, {k: 0 for k in self.NIVELES_CONFIG})[nivel] += 1
            disc = analisis.get("disciplina_principal")
            if disc and disc not in ("Otra / General", "No especificada"):
                disc_cnt[disc] = disc_cnt.get(disc, 0) + 1
            for ec in analisis.get("estudios_clasificados", []):
                n_inst = ec.get("institucion_nombre")
                if n_inst and n_inst != "No especificada en ficha":
                    inst_cnt[n_inst] = inst_cnt.get(n_inst, 0) + 1

        for v in conteos.values():
            v["porcentaje"] = round((v["cantidad"] / total) * 100, 1)

        pos_tot = conteos[self.NIVEL_DOCTORADO]["cantidad"] + conteos[self.NIVEL_MAESTRIA]["cantidad"]
        lic_tot = conteos[self.NIVEL_LICENCIATURA]["cantidad"]
        tr_tot = conteos[self.NIVEL_TRUNCA]["cantidad"]
        bas_tot = conteos[self.NIVEL_PREPARATORIA]["cantidad"] + conteos[self.NIVEL_BASICA]["cantidad"] + conteos[self.NIVEL_CONTINUA]["cantidad"]
        sin_tot = conteos[self.NIVEL_SIN_REGISTRO]["cantidad"]
        med_tot = tr_tot + bas_tot + sin_tot

        return {
            "total_legisladores": total,
            "niveles": conteos,
            "resumen_posgrados": {"total": pos_tot, "porcentaje": round(pos_tot / total * 100, 1)},
            "resumen_licenciaturas": {"total": lic_tot, "porcentaje": round(lic_tot / total * 100, 1)},
            "resumen_media_trunca": {
                "total": med_tot, "porcentaje": round(med_tot / total * 100, 1),
                "truncas": tr_tot, "preparatoria": conteos[self.NIVEL_PREPARATORIA]["cantidad"],
                "basica": conteos[self.NIVEL_BASICA]["cantidad"], "sin_registro": sin_tot,
            },
            "resumen_truncas": {"total": tr_tot, "porcentaje": round(tr_tot / total * 100, 1), "total_con_mencion_trunca": con_trunca_flag},
            "resumen_media_basica": {"total": bas_tot, "porcentaje": round(bas_tot / total * 100, 1)},
            "por_camara": por_camara,
            "por_partido": por_partido,
            "top_disciplinas": dict(sorted(disc_cnt.items(), key=lambda x: x[1], reverse=True)[:5]),
            "top_instituciones": dict(sorted(inst_cnt.items(), key=lambda x: x[1], reverse=True)[:10]),
        }


education_service = EducationService()
