package org.tlatoa.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive

private val tlatoaJson = Json {
    ignoreUnknownKeys = true
    isLenient = true
    coerceInputValues = true
}

@Serializable
data class PoliticoSummary(
    val slug: String = "",
    @SerialName("nombre_completo")
    val nombreCompleto: String = "",
    val partido: String = "",
    @SerialName("partido_color")
    val partidoColor: String = "#59616B",
    val cargo: String = "",
    val camara: String = "",
    val entidad: String = "",
    @SerialName("foto_url")
    val fotoUrl: String = ""
)

data class PoliticoDetail(
    val principio: String = "Sin datos",
    val periodo: String = "Sin datos",
    val suplente: String = "Sin datos",
    val escolaridad: String = "Sin datos",
    val fuenteUrl: String = ""
)

fun parseSummaryListJson(raw: String): List<PoliticoSummary> {
    if (raw.isBlank()) return emptyList()
    return try {
        tlatoaJson.decodeFromString<List<PoliticoSummary>>(raw)
    } catch (_: Exception) {
        emptyList()
    }
}

private fun JsonObject.cleanStr(key: String): String {
    val el = this[key] ?: return ""
    val raw = try {
        el.jsonPrimitive.contentOrNull?.trim() ?: ""
    } catch (_: Exception) {
        ""
    }
    return if (raw.equals("null", ignoreCase = true)) "" else raw
}

fun parseDetailJson(raw: String): PoliticoDetail? {
    if (raw.isBlank() || raw == "null") return null
    return try {
        val obj = tlatoaJson.parseToJsonElement(raw).jsonObject
        val principio = obj.cleanStr("principio_eleccion").ifEmpty { "Sin datos" }
        val periodo = obj.cleanStr("periodo")
            .ifEmpty { obj.cleanStr("fecha_toma_protesta") }
            .ifEmpty { obj.cleanStr("fecha_inicio") }
            .ifEmpty { "Sin datos" }
        val suplente = obj.cleanStr("suplente_nombre").ifEmpty { "Sin datos" }
        val escolaridad = obj.cleanStr("ultimo_grado_estudios")
            .ifEmpty { obj.cleanStr("preparacion_academica") }
            .ifEmpty { "Sin datos" }

        val metaObj = try {
            obj["metadata"]?.jsonObject
        } catch (_: Exception) {
            null
        }
        val fuente = (metaObj?.cleanStr("fuente_url") ?: "")
            .ifEmpty { obj.cleanStr("fuente_url") }

        PoliticoDetail(
            principio = principio,
            periodo = periodo,
            suplente = suplente,
            escolaridad = escolaridad,
            fuenteUrl = fuente
        )
    } catch (_: Exception) {
        null
    }
}
