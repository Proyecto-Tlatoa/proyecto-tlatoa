"""Catálogos precompilados con límites de palabra (\b) para educación y disciplinas."""

import re
from typing import List, Tuple

# Cada regla: (pattern_regex, tipo_institucion, nombre_institucion, es_extranjera)
# IMPORTANTE: nombres completos estatales ANTES que siglas cortas para evitar falsos positivos.
INSTITUTION_RULES: List[Tuple[re.Pattern[str], str, str, bool]] = [
    # --- Privadas ---
    (re.compile(r"\b(itesm|tec de monterrey|tecnologico de monterrey|estudios superiores de monterrey)\b"), "privada", "Tec de Monterrey (ITESM)", False),
    (re.compile(r"\b(universidad iberoamericana|iberoamericana|ibero|uia)\b"), "privada", "Universidad Iberoamericana", False),
    (re.compile(r"\b(itam|instituto tecnologico autonoma?o de mexico|instituto tecnologico autonomo de mexico)\b"), "privada", "ITAM", False),
    (re.compile(r"\banahuac\b"), "privada", "Universidad Anáhuac", False),
    (re.compile(r"\b(universidad panamericana|ipade)\b"), "privada", "Universidad Panamericana / IPADE", False),
    (re.compile(r"\b(la salle|lasalle|ulsa)\b"), "privada", "Universidad La Salle", False),
    (re.compile(r"\b(valle de mexico|uvm)\b"), "privada", "Universidad del Valle de México (UVM)", False),
    (re.compile(r"\b(unitec|universidad tecnologica de mexico)\b"), "privada", "UNITEC", False),
    (re.compile(r"\biteso\b"), "privada", "ITESO", False),
    (re.compile(r"\b(udem|universidad de monterrey)\b"), "privada", "Universidad de Monterrey (UDEM)", False),
    (re.compile(r"\bescuela libre de derecho\b"), "privada", "Escuela Libre de Derecho", False),
    (re.compile(r"\b(ebc|escuela bancaria y comercial)\b"), "privada", "Escuela Bancaria y Comercial (EBC)", False),
    (re.compile(r"\b(tecmilenio|tec milenio)\b"), "privada", "Universidad Tecmilenio", False),
    (re.compile(r"\b(de las americas|udlap|udla)\b"), "privada", "UDLAP / UDLA", False),
    (re.compile(r"\b(valle de atemajac|univa)\b"), "privada", "UNIVA (Valle de Atemajac)", False),
    (re.compile(r"\b(autonoma de guadalajara|uag)\b"), "privada", "Universidad Autónoma de Guadalajara (UAG)", False),
    (re.compile(r"\b(universidad de tijuana|xochicalco|unifront|universidad kino|vasco de quiroga|universidad univer|valle del grijalva|universidad montrer|universidad ceuno|universidad cnci|universidad de santander|leonardo de vinci|instituto de ciencias juridicas)\b"), "privada", "Universidad Privada Estatal / Regional", False),
    (re.compile(r"\b(belgrano|harvard|columbia|georgetown|stanford|george washington|nebrija|pacific western|oberta de catalunya|san pablo ceu)\b"), "privada", "Universidad Privada Extranjera", True),

    # --- Públicas (nombres completos primero, luego siglas con \b) ---
    (re.compile(r"\b(unam|nacional autonoma de mexico)\b"), "publica", "UNAM", False),
    (re.compile(r"\b(ipn|politecnico nacional)\b"), "publica", "IPN", False),
    (re.compile(r"\b(uam|autonoma metropolitana)\b"), "publica", "UAM", False),
    (re.compile(r"\b(universidad de guadalajara|udeg|cucea|cucsh|cucs)\b"), "publica", "Universidad de Guadalajara (UdeG)", False),
    (re.compile(r"\b(uanl|autonoma de nuevo leon)\b"), "publica", "UANL", False),
    (re.compile(r"\b(buap|benemerita universidad autonoma de puebla|autonoma de puebla)\b"), "publica", "BUAP", False),
    (re.compile(r"\b(uabcs|autonoma de baja california sur)\b"), "publica", "UABCS", False),
    (re.compile(r"\b(uabc|autonoma de baja california)\b"), "publica", "UABC", False),
    (re.compile(r"\b(autonoma de aguascalientes|de aguascalientes|uaa)\b"), "publica", "UAA", False),
    (re.compile(r"\b(de guanajuato|ugto)\b"), "publica", "Universidad de Guanajuato", False),
    (re.compile(r"\b(autonoma de sinaloa|uas)\b"), "publica", "UAS", False),
    (re.compile(r"\b(michoacana|san nicolas de hidalgo|umsnh)\b"), "publica", "UMSNH", False),
    (re.compile(r"\b(universidad veracruzana|normal veracruzana)\b"), "publica", "Universidad Veracruzana", False),
    (re.compile(r"\b(de sonora|unison)\b"), "publica", "Universidad de Sonora (UNISON)", False),
    (re.compile(r"\b(autonoma del estado de mexico|del estado de mexico|uaemex)\b"), "publica", "UAEMéx", False),
    (re.compile(r"\b(autonoma de coahuila|de coahuila|uadec)\b"), "publica", "Universidad Autónoma de Coahuila", False),
    (re.compile(r"\b(autonoma de chihuahua|de chihuahua|uach)\b"), "publica", "UACH", False),
    (re.compile(r"\b(autonoma de yucatan|de yucatan|uady)\b"), "publica", "UADY", False),
    (re.compile(r"\b(autonoma de tamaulipas|de tamaulipas|uat)\b"), "publica", "UAT", False),
    (re.compile(r"\b(autonoma de san luis potosi|de san luis potosi|uaslp)\b"), "publica", "UASLP", False),
    (re.compile(r"\b(autonoma de queretaro|de queretaro|uaq)\b"), "publica", "UAQ", False),
    (re.compile(r"\b(autonoma de zacatecas|de zacatecas|uaz)\b"), "publica", "UAZ", False),
    (re.compile(r"\b(autonoma de chiapas|de chiapas|unach)\b"), "publica", "UNACH", False),
    (re.compile(r"\b(autonoma de guerrero|de guerrero|uagro)\b"), "publica", "UAGro", False),
    (re.compile(r"\b(benito juarez de oaxaca|uabjo)\b"), "publica", "UABJO", False),
    (re.compile(r"\b(autonoma del estado de hidalgo|del estado de hidalgo|uaeh)\b"), "publica", "UAEH", False),
    (re.compile(r"\b(autonoma del estado de morelos|del estado de morelos|uaem)\b"), "publica", "UAEM (Morelos)", False),
    (re.compile(r"\b(autonoma de nayarit|de nayarit|uan)\b"), "publica", "UAN", False),
    (re.compile(r"\b(autonoma de campeche|de campeche|uacam)\b"), "publica", "UACAM", False),
    (re.compile(r"\b(autonoma de tlaxcala|de tlaxcala|uatx)\b"), "publica", "UATx", False),
    (re.compile(r"\b(juarez del estado de durango|ujed)\b"), "publica", "UJED", False),
    (re.compile(r"\b(juarez autonoma de tabasco|ujat)\b"), "publica", "UJAT", False),
    (re.compile(r"\b(de colima|ucol)\b"), "publica", "Universidad de Colima", False),
    (re.compile(r"\b(de quintana roo|uqroo)\b"), "publica", "Universidad de Quintana Roo", False),
    (re.compile(r"\b(cide|colegio de mexico|colmex|cinvestav|ciesas|colef)\b"), "publica", "Centro Público de Investigación (CONAHCYT / Colmex / CIDE)", False),
    (re.compile(r"\b(instituto tecnologico|tecnologico regional|tecnm)\b"), "publica", "Tecnológico Nacional de México (Público)", False),
    (re.compile(r"\b(normal superior|escuela normal|normalista)\b"), "publica", "Escuela Normal Pública", False),
    (re.compile(r"\b(colegio militar|escuela militar|medico militar)\b"), "publica", "Colegio / Escuela Militar", False),
    (re.compile(r"\b(pedagogica nacional|upn)\b"), "publica", "Universidad Pedagógica Nacional (UPN)", False),
    (re.compile(r"\b(unadm|abierta y a distancia)\b"), "publica", "Universidad Abierta y a Distancia de México (UnADM)", False),
    (re.compile(r"\bautonoma\b"), "publica", "Universidad Pública Estatal Autónoma", False),
    (re.compile(r"\b(complutense|salamanca|buenos aires|barcelona|alcala|university of texas)\b"), "publica", "Universidad Pública Extranjera", True),
]

DISCIPLINE_RULES: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(derecho|leyes|juridic\w*|penal|abogad[oa])\b"), "Derecho y Ciencias Jurídicas"),
    (re.compile(r"\b(ciencia politica|politica|administracion publica|gobierno|politicas publicas|relaciones internacionales)\b"), "Ciencia Política y Gobierno"),
    (re.compile(r"\b(economia|contadur\w*|finanz\w*|administracion de empresas|comercio|negocios|mercadotecnia)\b"), "Economía, Finanzas y Negocios"),
    (re.compile(r"\b(medic\w*|salud|enfermer\w*|psicolog\w*|odontolog\w*)\b"), "Salud y Medicina"),
    (re.compile(r"\b(educacion|pedagog\w*|normal\w*|docencia|ensenanza)\b"), "Educación y Pedagogía"),
    (re.compile(r"\b(ingenier\w*|sistemas|computac\w*|tecnolog\w*|arquitect\w*|agronom\w*|civil|quimic\w*|fisic\w*)\b"), "Ingeniería, Tecnología y Arquitectura"),
    (re.compile(r"\b(comunicacion|periodis\w*|letras|sociolog\w*|filosof\w*|historia|artes?|bellas artes)\b"), "Ciencias Sociales y Comunicación"),
]

INSTITUTION_HINT_RE = re.compile(
    r"\b(por|en|unam|ipn|itam|itesm|ibero|anahuac|universidad|instituto|facultad|escuela|colegio|centro de estudios|centro universitario)\b"
)
