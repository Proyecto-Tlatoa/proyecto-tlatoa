<div align="center">

<h1>Proyecto Tlatoa</h1>

</div>

<div align="center">

<img src="assets/banner.png" alt="Proyecto Tlatoa — Observatorio Ciudadano de Datos Abiertos" width="90%" style="border-radius: 20px; box-shadow: 0 10px 25px rgba(0,0,0,0.5);">

  <p>
    <strong>Observatorio ciudadano abierto y neutral para consultar información oficial de representantes públicos en México.</strong>
  </p>

  <p>
    <a href="https://proyecto-tlatoa.github.io/proyecto-tlatoa/">
      <img src="https://img.shields.io/badge/Sitio%20Web-GitHub%20Pages%20(PWA)-005FCC?style=for-the-badge" alt="Abrir sitio web en GitHub Pages">
    </a>
    <a href="LICENSE">
      <img src="https://img.shields.io/badge/Código-AGPL--3.0-1E293B?style=for-the-badge" alt="Licencia AGPL-3.0">
    </a>
    <a href="docs/legal/DATA_LICENSE.md">
      <img src="https://img.shields.io/badge/Datos-CC%20BY%204.0-475569?style=for-the-badge" alt="Licencia de Datos CC BY 4.0">
    </a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
    <img src="https://img.shields.io/badge/FastAPI-ASGI-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
    <img src="https://img.shields.io/badge/SQLite-FTS5-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite FTS5">
    <img src="https://img.shields.io/badge/JavaScript-PWA%20Offline-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black" alt="JavaScript">
    <img src="https://img.shields.io/badge/HTML5-Bootstrap%205-E34F26?style=for-the-badge&logo=html5&logoColor=white" alt="HTML5 y Bootstrap 5">
    <img src="https://img.shields.io/badge/Rust-Desktop%20(Alpha)-000000?style=for-the-badge&logo=rust&logoColor=white" alt="Rust Alpha">
    <img src="https://img.shields.io/badge/Kotlin-Android%20(Alpha)-7F52FF?style=for-the-badge&logo=kotlin&logoColor=white" alt="Kotlin Alpha">
    <img src="https://img.shields.io/badge/Lua-5.4%20Scrapers-2C2D72?style=for-the-badge&logo=lua&logoColor=white" alt="Lua 5.4">
  </p>

  <p>
    <a href="#qué-es-proyecto-tlatoa">Qué es</a> &middot;
    <a href="#qué-puedes-consultar">Qué puedes consultar</a> &middot;
    <a href="#cómo-usarlo">Cómo usarlo</a> &middot;
    <a href="#estado-actual-y-límites">Estado actual</a> &middot;
    <a href="#para-desarrolladores">Para desarrolladores</a> &middot;
    <a href="#documentación">Documentación</a>
  </p>
</div>

---

> [!TIP]
> **Úsalo ahora sin instalar nada:** Entra directo a la versión web oficial en [**https://proyecto-tlatoa.github.io/proyecto-tlatoa/**](https://proyecto-tlatoa.github.io/proyecto-tlatoa/). Funciona en celular y computadora, no tiene rastreadores ni publicidad, y una vez abierta sigue funcionando incluso sin conexión a internet (PWA).

---

## Qué es Proyecto Tlatoa

En náhuatl, *Tlatoa* significa **"el que habla"** o **"hacer escuchar la voz"**.

**Proyecto Tlatoa** reúne en un solo lugar información que ya es pública en México —pero que normalmente está repartida en decenas de portales difíciles de buscar o que dejan de estar disponibles cuando cambia una legislatura o un gobierno.

### Nuestras tres reglas básicas

1. **Solo hechos con fuente oficial:** Cada ficha conserva el enlace directo al portal de origen (`.gob.mx`, Diario Oficial de la Federación, INE o congresos locales). Si un dato no aparece en la fuente oficial, se muestra `"Sin datos"`; nunca se inventa ni se deduce.
2. **Neutralidad estricta:** La plataforma no emite opiniones, calificaciones ni adjetivos sobre personas o partidos políticos.
3. **Privacidad y cero rastreo:** Solo se registra información pública propia del cargo (oficina institucional, conmutador o correo oficial). No se recopilan datos personales privados ni se usan cookies comerciales o analítica de terceros.

---

## Qué puedes consultar

| Módulo | Qué te permite revisar hoy | Disponible en |
|---|---|---|
| **Buscador nacional** | Más de **16,600 registros** vigentes e históricos de Presidencia, gubernaturas, Senado, Diputados Federales, congresos locales y presidencias municipales | Web Pages + Local |
| **Trayectoria y cambios de partido** | Línea de tiempo de cargos anteriores y partidos por los que ha pasado cada figura pública | Web Local (`app/`) |
| **Comisiones, asistencias y suplencias** | Enlaces entre titulares con licencia y suplentes, integración de comisiones e indicadores registrados en pleno | Web Local (`app/`) |
| **Preparación académica** | Nivel máximo de estudios, carrera e institución reportada en fichas curriculares | Web Local (`app/`) |
| **Constructor de reportes y exportación** | Filtros combinados por entidad, cargo, partido o periodo con descarga directa en **CSV** (Excel) y **JSON** | Web Pages (CSV/JSON) + Local |
| **Verificación de actas (`/electoral`)** | Carga ciudadana de actas con limpieza automática de metadatos privados (EXIF/GPS) | Web Local (`app/`) |

---

## Cómo usarlo

Elige la opción que mejor se adapte a lo que necesitas:

| Opción | Ideal para | Qué necesitas | Estado |
|---|---|---|---|
| **[Web en GitHub Pages](https://proyecto-tlatoa.github.io/proyecto-tlatoa/)** | Ciudadanos, periodistas e investigadores que quieren buscar y exportar rápido | Solo tu navegador (celular o PC); funciona offline tras la primera visita | **Estable** |
| **Web completa en tu equipo (`app/`)** | Consultas avanzadas: mapa nacional, perfil académico detallado, comisiones y `/electoral` | Python 3 en Linux, Windows o macOS | **Estable** |
| **App de Escritorio (`crates/tlatoa-desktop`)** | Pruebas locales desconectadas usando el índice compilado `storage/tlatoa.db` | Binario Rust + `tlatoa.db` | **Alpha** |
| **App Android (`android/`)** | Pruebas en teléfono sin internet sobre la base SQLite FTS5 | APK compilado | **Alpha** |

> [!NOTE]
> Los clientes nativos de **Escritorio** y **Android** están marcados como **Alpha** (etapa de pruebas). Para consulta diaria confiable, utiliza [**la web en GitHub Pages**](https://proyecto-tlatoa.github.io/proyecto-tlatoa/) o el servidor local `app/`.

---

## Estado actual y límites

Queremos ser transparentes sobre lo que sí cubre el proyecto hoy y lo que aún falta mejorar:

- **Base histórica y vigente:** El catálogo web compila **16,661 registros** unificados provenientes de archivos JSON auditables en [`storage/data/json/`](storage/data/json/).
- **Brechas conocidas:** El seguimiento de iniciativas parlamentarias es todavía parcial, las declaraciones patrimoniales (PNT/Declaranet) están pendientes, y varios portales locales `.gob.mx` sufren caídas frecuentes que retrasan actualizaciones. Ante cualquier diferencia, siempre prevalece la fuente oficial vigente.
- **Origen y contribuciones:** Proyecto Tlatoa es una bifurcación independiente (*Hard Fork*) de [Pulso Cívico](https://github.com/elpulsocivico/pulso-civico) bajo licencia [`AGPL-3.0`](LICENSE). Si mejoras extractores de datos generales, te invitamos a compartirlos también en el repositorio base upstream.

---

## Para desarrolladores

El núcleo activo corre sobre **Python 3 + FastAPI + Jinja2** con un compilador único hacia **SQLite FTS5** ([`app/services/catalog_builder.py`](app/services/catalog_builder.py)) que alimenta tanto al servidor web (`storage/cache/tlatoa_index.sqlite`) como a la PWA de `pages/` (`pages/data/search_index.json`) y a los clientes `Alpha` (`storage/tlatoa.db`).

<details>
<summary><strong>Cómo ejecutar el servidor web completo en local (Bash, Zsh, Fish, Csh, PowerShell, CMD y Nushell)</strong></summary>

#### Bash / Zsh (Linux / macOS / Git Bash)
```bash
cp .env.example .env
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

#### Fish (Linux / macOS)
```fish
cp .env.example .env
python3 -m venv .venv; and source .venv/bin/activate.fish
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

#### Csh / Tcsh (Linux / BSD)
```csh
cp .env.example .env
python3 -m venv .venv && source .venv/bin/activate.csh
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

#### PowerShell (Windows)
```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

#### CMD / Símbolo del sistema (Windows)
```bat
copy .env.example .env
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

#### Nushell (Linux / macOS / Windows)
```nu
cp .env.example .env
python3 -m venv .venv
# En Windows sustituye ".venv/bin/..." por ".venv\Scripts\..." y usa "python"
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Abre `http://127.0.0.1:8000` en tu navegador. En el primer arranque se construirá automáticamente `storage/cache/tlatoa_index.sqlite`.

</details>

<details>
<summary><strong>Cómo recompilar la PWA de GitHub Pages y ejecutar pruebas</strong></summary>

```bash
# Recompilar índice móvil/offline y sitio estático en pages/
python3 tools/build_mobile_db.py
python3 tools/build_pages_site.py

# Validaciones del proyecto
python3 tools/audit_encoding.py
python3 -m unittest discover -s tests -v
python3 tools/test_safe_overwrite.py
```

</details>

---

## Documentación

Toda la documentación del repositorio está organizada en seis guías claras:

| Documento | Contenido |
|---|---|
| [**Preservación de Datos y Principios**](docs/PRESERVACION_Y_PRINCIPIOS.md) | Por qué se pierden datos públicos en México, reglas de neutralidad y plan realista por etapas |
| [**Arquitectura del Sistema**](docs/ARQUITECTURA.md) | Flujo único SQLite FTS5, módulos activos, controles de seguridad y clientes Alpha |
| [**Esquema y Contratos de Datos**](docs/DATA_SCHEMA.md) | Campos estándar de los JSON canónicos y estructura de tablas SQLite |
| [**Catálogo de Fuentes y Cobertura**](docs/FUENTES.md) | Dependencias oficiales consultadas (federal, 32 estados y municipios) y brechas reales |
| [**Guía de Datos, Extractores y Operación**](docs/GUIA_DATOS_Y_OPERACION.md) | Cómo reportar datos sin programar, crear extractores y usar sobreescritura segura |
| [**Solución de Problemas**](docs/SOLUCION_DE_PROBLEMAS.md) | Respuestas rápidas a fallas en la web, caché PWA, índice SQLite y clientes Alpha |

### Gobernanza y documentos legales

- **Asistentes de IA y reglas técnicas:** [`AGENTS.md`](AGENTS.md)
- **Colaboración:** [Guía de Contribución](.github/CONTRIBUTING.md) &middot; [Código de Conducta](.github/CODE_OF_CONDUCT.md) &middot; [Política de Seguridad](.github/SECURITY.md)
- **Licencias:** [Código (`GNU AGPL-3.0`)](LICENSE) &middot; [Datos (`CC BY 4.0`)](docs/legal/DATA_LICENSE.md) &middot; [Aviso Legal](docs/legal/NOTICE.md)
