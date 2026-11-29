# Catálogo de Fuentes Oficiales y Estado de Cobertura

> Inventario de dependencias públicas consultadas, cobertura actual en `storage/data/json/` y limitaciones documentadas.

---

## 1. Reglas de admisión de fuentes

- Toda información incorporada debe originarse en un dominio oficial del Estado mexicano (`.gob.mx`), organismos electorales autónomos (`ine.mx`, OPLEs estatales), periódicos/gacetas oficiales (DOF, POEs) o repositorios históricos electorales académicos acreditados para series municipales pasadas.
- Ante cualquier inconsistencia entre el catálogo compilado y la publicación oficial vigente de la dependencia emisora, **prevalece la fuente oficial**.

---

## 2. Poder Legislativo Federal

| Fuente primaria | Portal | Cobertura integrada | Estado |
|---|---|---|---|
| **SIL — SEGOB** | `http://sil.gobernacion.gob.mx` | Diputados y senadores federales, legislaturas LVII a LXVI (326 JSONs / 10,983 registros) | Operativa |
| **SITL — Cámara de Diputados** | `https://sitl.diputados.gob.mx/LXVI_leg/` | Votaciones nominales y pases de lista de asistencia LXVI | Operativa |
| **Senado de la República** | `https://www.senado.gob.mx` | Integración vigente, comisiones y datos complementarios | Operativa |
| **Gaceta Parlamentaria** | `https://gaceta.diputados.gob.mx` | Iniciativas y dictámenes | **Parcial / En expansión** |
| **INE — Cómputos** | `https://www.ine.mx` | Resultados y márgenes distritales | Operativa |
| **PNT / Declaranet** | `https://www.plataformadetransparencia.org.mx` | Declaraciones patrimoniales y de intereses | **Pendiente** |

---

## 3. Poder Ejecutivo (Federal y 32 Entidades)

| Nivel / Archivo | Fuentes primarias | Cobertura registrada |
|---|---|---|
| **Presidencia de la República (`ejecutivo/presidencia_mexico.json`, `presidentes_detalle.json`)** | DOF, Archivo General / Presidencia | Titulares contemporáneos del Ejecutivo Federal (incluye periodo vigente 2024–2030) |
| **Gobernadores (32 estados, `ejecutivo/gobernadores_<estado>.json`)** | Periódicos Oficiales Estatales (POEs), IEEs/OPLEs y bandos solemnes | 32 entidades (300 registros históricos y vigentes consolidados en 34 JSONs ejecutivos) |
| **CDMX / DDF (`regentes_distrito_federal_1929_1997.json`, `jefes_gobierno_cdmx_1997_2030.json`)** | DOF (1928–1997) y Gaceta Oficial CDMX / IECM (1997–2030) | 25 regentes históricos (`es_activo = 0`) + 10 jefaturas de gobierno (`es_activo = 1` solo vigente) |

---

## 4. Congresos Locales (32 Entidades Federativas)

Se cuenta con cobertura histórica de los congresos locales de las 32 entidades federativas (`320 JSONs`, `10,728` registros históricos y vigentes consolidados, con `36` archivos marcados como vigentes en la compilación actual frente al índice histórico `storage/data/historico.json`).

| Entidades cubiertas | Portales oficiales primarios (`.gob.mx`) |
|---|---|
| **Aguascalientes, Baja California, BCS, Campeche, Coahuila, Colima, Chiapas, Chihuahua** | `congresoags.gob.mx`, `congresobc.gob.mx`, `cbcs.gob.mx`, `congresocampeche.gob.mx`, `congresocoahuila.gob.mx`, `congresocolima.gob.mx`, `congresochiapas.gob.mx`, `congresochihuahua.gob.mx` |
| **CDMX, Durango, Guanajuato, Guerrero, Hidalgo, Jalisco, Edo. de México, Michoacán** | `congresocdmx.gob.mx`, `congresodurango.gob.mx`, `congresogto.gob.mx`, `congresogro.gob.mx`, `congresohidalgo.gob.mx`, `congresojal.gob.mx`, `legislativoedomex.gob.mx`, `congresomich.gob.mx` |
| **Morelos, Nayarit, Nuevo León, Oaxaca, Puebla, Querétaro, Quintana Roo, SLP** | `congresomorelos.gob.mx`, `congresonayarit.gob.mx`, `hcnl.gob.mx`, `congresooaxaca.gob.mx`, `congresopuebla.gob.mx`, `legislaturaqueretaro.gob.mx`, `congresoqroo.gob.mx`, `congresosanluis.gob.mx` |
| **Sinaloa, Sonora, Tabasco, Tamaulipas, Tlaxcala, Veracruz, Yucatán, Zacatecas** | `congresosinaloa.gob.mx`, `congresoson.gob.mx`, `congresotabasco.gob.mx`, `congresotamaulipas.gob.mx`, `congresotlaxcala.gob.mx`, `legisver.gob.mx`, `congresoyucatan.gob.mx`, `congresozac.gob.mx` |

---

## 5. Municipios, Alcaldías y Cabildos

| Colección | Fuentes primarias | Cobertura |
|---|---|---|
| **Alcaldes vigentes** | INAFED, OPLEs estatales y constancias de mayoría | 2,474 municipios y alcaldías |
| **Historial municipal (1970–2024)** | INAFED, OPLEs, CIDAC y series electorales acreditadas | 2,474 JSONs (`35,700` mandatos históricos) |
| **Cabildos canónicos** | Acuerdos de asignación de regidurías, sindicaturas y Sistemas Normativos Indígenas (Oaxaca) | 2,476 JSONs (`8,098` registros) |

---

## 6. Riesgos y brechas reales conocidas

- **Rotación y caída de portales locales:** Varios sitios de congresos estatales y municipios presentan caídas intermitentes, certificados TLS expirados o ausencia de historiales completos al cambiar de legislatura.
- **Iniciativas y declaraciones:** El seguimiento detallado de iniciativas se encuentra en expansión y las declaraciones patrimoniales de Declaranet/PNT siguen pendientes.
- **Homónimos y relevos en curso:** Pueden existir rezagos entre la publicación oficial de una licencia/reincorporación en Gaceta y su actualización en el catálogo compilado.

---

**Documentos relacionados:** [`PRESERVACION_Y_PRINCIPIOS.md`](PRESERVACION_Y_PRINCIPIOS.md) · [`DATA_SCHEMA.md`](DATA_SCHEMA.md) · [`GUIA_DATOS_Y_OPERACION.md`](GUIA_DATOS_Y_OPERACION.md)
