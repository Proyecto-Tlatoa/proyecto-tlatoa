package org.tlatoa.core

import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.os.Build
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import org.tlatoa.data.PoliticoSummary
import org.tlatoa.data.parseSummaryListJson
import java.io.File
import java.io.FileOutputStream

object TlatoaEngine {
    private var nativeLoaded = false
    @Volatile
    private var jniInitialized = false
    @Volatile
    private var fallbackDb: SQLiteDatabase? = null
    @Volatile
    private var dbFilePath: String = ""
    private val initMutex = Mutex()

    init {
        try {
            System.loadLibrary("tlatoa_core")
            nativeLoaded = true
        } catch (_: UnsatisfiedLinkError) {
            nativeLoaded = false
        } catch (_: Throwable) {
            nativeLoaded = false
        }
    }

    private external fun nativeInit(dbPath: String): Boolean
    private external fun nativeSearch(query: String, limit: Int): String
    private external fun nativeListInitial(limit: Int): String
    private external fun nativeGetPolitico(slug: String): String
    private external fun nativeTotalRecords(): Int

    private fun getAppVersionStamp(context: Context): String {
        return try {
            val pkg = context.packageManager.getPackageInfo(context.packageName, 0)
            val code = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                pkg.longVersionCode
            } else {
                @Suppress("DEPRECATION")
                pkg.versionCode.toLong()
            }
            "${pkg.versionName ?: "alpha"}-$code"
        } catch (_: Exception) {
            "alpha-1"
        }
    }

    suspend fun initAsync(context: Context): Boolean = withContext(Dispatchers.IO) {
        initMutex.withLock {
            if (jniInitialized || fallbackDb != null) return@withLock true

            val dbFile = File(context.filesDir, "tlatoa.db")
            val metaFile = File(context.filesDir, "tlatoa_db.meta")
            val expectedMeta = getAppVersionStamp(context)
            val currentMeta = if (metaFile.exists()) metaFile.readText().trim() else ""
            val needsCopy = !dbFile.exists() || dbFile.length() < 1024L || currentMeta != expectedMeta

            if (needsCopy) {
                val tmpFile = File(context.filesDir, "tlatoa.db.tmp")
                try {
                    context.assets.open("tlatoa.db").use { input ->
                        FileOutputStream(tmpFile).use { output ->
                            input.copyTo(output)
                            output.flush()
                        }
                    }
                    if (dbFile.exists()) dbFile.delete()
                    if (!tmpFile.renameTo(dbFile)) {
                        tmpFile.copyTo(dbFile, overwrite = true)
                        tmpFile.delete()
                    }
                    metaFile.writeText(expectedMeta)
                } catch (_: Exception) {
                    tmpFile.delete()
                    return@withLock false
                }
            }

            dbFilePath = dbFile.absolutePath

            if (nativeLoaded) {
                try {
                    jniInitialized = nativeInit(dbFilePath)
                    if (jniInitialized) return@withLock true
                } catch (_: Throwable) {
                    jniInitialized = false
                }
            }

            return@withLock getOrOpenFallbackDb() != null
        }
    }

    @Synchronized
    private fun getOrOpenFallbackDb(): SQLiteDatabase? {
        fallbackDb?.let { if (it.isOpen) return it }
        if (dbFilePath.isEmpty()) return null
        return try {
            val db = SQLiteDatabase.openDatabase(
                dbFilePath,
                null,
                SQLiteDatabase.OPEN_READONLY
            )
            fallbackDb = db
            db
        } catch (_: Exception) {
            null
        }
    }

    fun isUsingNativeRust(): Boolean = jniInitialized

    fun totalRecords(): Int {
        if (jniInitialized) {
            try {
                return nativeTotalRecords()
            } catch (_: Throwable) {
            }
        }
        val db = getOrOpenFallbackDb() ?: return 0
        return try {
            db.rawQuery("SELECT count(*) FROM politicos", null).use { c ->
                if (c.moveToFirst()) c.getInt(0) else 0
            }
        } catch (_: Exception) {
            0
        }
    }

    fun listInitial(limit: Int = 40): List<PoliticoSummary> {
        val safeLimit = limit.coerceIn(1, 200)
        if (jniInitialized) {
            try {
                val jsonStr = nativeListInitial(safeLimit)
                return parseSummaryListJson(jsonStr)
            } catch (_: Throwable) {
            }
        }
        val db = getOrOpenFallbackDb() ?: return emptyList()
        val list = mutableListOf<PoliticoSummary>()
        try {
            db.rawQuery(
                """SELECT slug, nombre_completo, partido, partido_color, cargo, camara, entidad, foto_url
                   FROM politicos
                   ORDER BY es_activo DESC, nombre_completo ASC
                   LIMIT ?""",
                arrayOf(safeLimit.toString())
            ).use { c ->
                while (c.moveToNext()) {
                    list.add(
                        PoliticoSummary(
                            slug = c.getString(0) ?: "",
                            nombreCompleto = c.getString(1) ?: "",
                            partido = c.getString(2) ?: "",
                            partidoColor = c.getString(3) ?: "#59616B",
                            cargo = c.getString(4) ?: "",
                            camara = c.getString(5) ?: "",
                            entidad = c.getString(6) ?: "",
                            fotoUrl = c.getString(7) ?: ""
                        )
                    )
                }
            }
        } catch (_: Exception) {
        }
        return list
    }

    fun search(query: String, limit: Int = 40): List<PoliticoSummary> {
        val cleanQuery = query.trim()
        if (cleanQuery.isEmpty()) return emptyList()

        if (jniInitialized) {
            try {
                val jsonStr = nativeSearch(cleanQuery, limit)
                return parseSummaryListJson(jsonStr)
            } catch (_: Throwable) {
            }
        }

        return searchFallbackSqlite(cleanQuery, limit)
    }

    fun getPoliticoDetails(slug: String): String {
        val cleanSlug = slug.trim()
        if (cleanSlug.isEmpty()) return ""

        if (jniInitialized) {
            try {
                val res = nativeGetPolitico(cleanSlug)
                if (res.isNotEmpty() && res != "null") return res
            } catch (_: Throwable) {
            }
        }

        val db = getOrOpenFallbackDb() ?: return ""
        return try {
            db.rawQuery(
                "SELECT datos_json FROM politicos WHERE slug = ? LIMIT 1",
                arrayOf(cleanSlug)
            ).use { cursor ->
                if (cursor.moveToFirst()) cursor.getString(0) ?: "" else ""
            }
        } catch (_: Exception) {
            ""
        }
    }

    private fun searchFallbackSqlite(query: String, limit: Int): List<PoliticoSummary> {
        val db = getOrOpenFallbackDb() ?: return emptyList()
        val list = mutableListOf<PoliticoSummary>()
        val safeLimit = limit.coerceIn(1, 200).toString()

        val tokens = query.split(Regex("\\s+"))
            .map { it.replace(Regex("[^\\p{L}\\p{N}]"), "") }
            .filter { it.length >= 2 && it.uppercase() !in setOf("AND", "OR", "NOT", "NEAR") }
            .map { "\"$it\"*" }

        if (tokens.isNotEmpty()) {
            val ftsQuery = tokens.joinToString(" ")
            try {
                db.rawQuery(
                    """SELECT p.slug, p.nombre_completo, p.partido, p.partido_color, p.cargo, p.camara, p.entidad, p.foto_url
                       FROM politicos_fts f
                       JOIN politicos p ON f.slug = p.slug
                       WHERE politicos_fts MATCH ?
                       ORDER BY f.rank, p.es_activo DESC
                       LIMIT ?""",
                    arrayOf(ftsQuery, safeLimit)
                ).use { c ->
                    while (c.moveToNext()) {
                        list.add(
                            PoliticoSummary(
                                slug = c.getString(0) ?: "",
                                nombreCompleto = c.getString(1) ?: "",
                                partido = c.getString(2) ?: "",
                                partidoColor = c.getString(3) ?: "#59616B",
                                cargo = c.getString(4) ?: "",
                                camara = c.getString(5) ?: "",
                                entidad = c.getString(6) ?: "",
                                fotoUrl = c.getString(7) ?: ""
                            )
                        )
                    }
                }
                if (list.isNotEmpty()) return list
            } catch (_: Exception) {
            }
        }

        val cleanedLike = query.replace("%", "").replace("_", "").trim()
        if (cleanedLike.length < 2) return emptyList()
        val pattern = "%$cleanedLike%"
        try {
            db.rawQuery(
                """SELECT slug, nombre_completo, partido, partido_color, cargo, camara, entidad, foto_url
                   FROM politicos
                   WHERE nombre_completo LIKE ? OR partido LIKE ? OR entidad LIKE ? OR cargo LIKE ?
                   ORDER BY es_activo DESC, nombre_completo ASC
                   LIMIT ?""",
                arrayOf(pattern, pattern, pattern, pattern, safeLimit)
            ).use { c ->
                while (c.moveToNext()) {
                    list.add(
                        PoliticoSummary(
                            slug = c.getString(0) ?: "",
                            nombreCompleto = c.getString(1) ?: "",
                            partido = c.getString(2) ?: "",
                            partidoColor = c.getString(3) ?: "#59616B",
                            cargo = c.getString(4) ?: "",
                            camara = c.getString(5) ?: "",
                            entidad = c.getString(6) ?: "",
                            fotoUrl = c.getString(7) ?: ""
                        )
                    )
                }
            }
        } catch (_: Exception) {
        }
        return list
    }
}

class AndroidTlatoaRepository(private val context: Context) : TlatoaRepository {
    override suspend fun initialize(): Boolean = TlatoaEngine.initAsync(context)

    override suspend fun search(query: String, limit: Int): List<PoliticoSummary> =
        withContext(Dispatchers.IO) { TlatoaEngine.search(query, limit) }

    override suspend fun listInitial(limit: Int): List<PoliticoSummary> =
        withContext(Dispatchers.IO) { TlatoaEngine.listInitial(limit) }

    override suspend fun getPoliticoDetailsJson(slug: String): String =
        withContext(Dispatchers.IO) { TlatoaEngine.getPoliticoDetails(slug) }

    override fun totalRecords(): Int = TlatoaEngine.totalRecords()

    override fun isUsingNativeRust(): Boolean = TlatoaEngine.isUsingNativeRust()
}
