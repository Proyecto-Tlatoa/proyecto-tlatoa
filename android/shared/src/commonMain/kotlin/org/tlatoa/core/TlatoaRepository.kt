package org.tlatoa.core

import org.tlatoa.data.PoliticoSummary

interface TlatoaRepository {
    suspend fun initialize(): Boolean
    suspend fun search(query: String, limit: Int = 40): List<PoliticoSummary>
    suspend fun listInitial(limit: Int = 40): List<PoliticoSummary>
    suspend fun getPoliticoDetailsJson(slug: String): String
    fun totalRecords(): Int
    fun isUsingNativeRust(): Boolean
}
