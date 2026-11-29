-- ========================================================================
-- PROYECTO TLATOA — SCRAPER TEMPLATE EN LUA 5.4 (SANDBOX)
-- Solo escribe archivos preliminares en storage/staging/ para revisión.
-- ========================================================================

tlatoa.log("Iniciando scraper plantilla...")

local entidad = "Ciudad de México"
local legislatura = 66
local slug_entidad = tlatoa.slugify(entidad)

tlatoa.log("Entidad normalizada: " .. slug_entidad .. " (Legislatura " .. legislatura .. ")")

local resultado = {
    metadata = {
        entidad = entidad,
        slug = slug_entidad,
        legislatura = legislatura,
        fuente_url = "https://www.congresocdmx.gob.mx",
        generado_por = "tlatoa-core (Rust + Lua Sandbox)"
    },
    diputados = {}
}

local ejemplo_diputados = {
    { nombre = "Ejemplo Representante Uno", partido = "Sin partido", distrito = "Distrito 1" }
}

for i, dip in ipairs(ejemplo_diputados) do
    local slug = tlatoa.slugify(dip.nombre)
    tlatoa.log("Procesando [" .. i .. "]: " .. dip.nombre .. " -> " .. slug)
    table.insert(resultado.diputados, {
        nombre_completo = dip.nombre,
        slug = slug,
        partido = dip.partido,
        cargo = "Diputado(a) Local",
        entidad = entidad,
        distrito = dip.distrito,
        fuente_url = resultado.metadata.fuente_url
    })
end

local json_str = string.format([[
{
  "metadata": {
    "entidad": "%s",
    "legislatura": %d,
    "fuente_url": "%s",
    "total": %d
  },
  "diputados": [
]], resultado.metadata.entidad, resultado.metadata.legislatura, resultado.metadata.fuente_url, #resultado.diputados)

for i, d in ipairs(resultado.diputados) do
    json_str = json_str .. string.format([[
    {
      "nombre_completo": "%s",
      "slug": "%s",
      "partido": "%s",
      "cargo": "%s",
      "entidad": "%s",
      "fuente_url": "%s"
    }%s
]], d.nombre_completo, d.slug, d.partido, d.cargo, d.entidad, d.fuente_url, (i == #resultado.diputados and "" or ","))
end

json_str = json_str .. "  ]\n}"

local output_path = "storage/staging/congreso_" .. slug_entidad .. "_leg_" .. legislatura .. ".json"
local ok = tlatoa.write_file(output_path, json_str)

if ok then
    tlatoa.log("Dataset preliminar guardado en: " .. output_path)
else
    tlatoa.log("Error guardando dataset en storage/staging/.")
end
