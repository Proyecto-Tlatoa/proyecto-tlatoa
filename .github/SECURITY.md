# Política de Seguridad

## Reportar una vulnerabilidad

**No abras un Issue público para fallas de seguridad.** Utiliza reportes privados mediante **GitHub Security Advisories** en el repositorio oficial (`Security -> Advisories -> Report a vulnerability`).

Incluye descripción, pasos reproducibles, ruta afectada e impacto estimado.

## Alcance prioritario
- Exposición de archivos internos (`storage/`, `.env`, respaldos o registros).
- Inyecciones XSS, CSV Formula Injection o Path Traversal.
- Evasión de validación de archivos en `/electoral` o alteración de integridad en datasets publicados.

## Reglas para colaboradores
- Nunca subas archivos `.env`, credenciales, cookies ni claves de firmado Android.
- Si expusiste una credencial por accidente, avisa de inmediato para rotarla y depurar el historial.

---

**Documentos relacionados:** [`README.md`](../README.md) · [`AGENTS.md`](../AGENTS.md) · [`CONTRIBUTING.md`](CONTRIBUTING.md)
