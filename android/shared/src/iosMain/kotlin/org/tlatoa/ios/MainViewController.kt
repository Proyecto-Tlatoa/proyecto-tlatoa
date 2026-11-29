package org.tlatoa.ios

import androidx.compose.ui.window.ComposeUIViewController
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.tlatoa.core.TlatoaRepository
import org.tlatoa.data.PoliticoSummary
import org.tlatoa.data.parseSummaryListJson
import org.tlatoa.ui.TlatoaApp
import platform.UIKit.UIViewController

interface IosNativeBridge {
    fun initialize(): Boolean
    fun searchJson(query: String, limit: Int): String
    fun listInitialJson(limit: Int): String
    fun getPoliticoJson(slug: String): String
    fun totalRecords(): Int
    fun isNativeReady(): Boolean
}

class IosTlatoaRepository(
    private val bridge: IosNativeBridge
) : TlatoaRepository {
    override suspend fun initialize(): Boolean = withContext(Dispatchers.Default) {
        bridge.initialize()
    }

    override suspend fun search(query: String, limit: Int): List<PoliticoSummary> =
        withContext(Dispatchers.Default) {
            parseSummaryListJson(bridge.searchJson(query, limit))
        }

    override suspend fun listInitial(limit: Int): List<PoliticoSummary> =
        withContext(Dispatchers.Default) {
            parseSummaryListJson(bridge.listInitialJson(limit))
        }

    override suspend fun getPoliticoDetailsJson(slug: String): String =
        withContext(Dispatchers.Default) {
            bridge.getPoliticoJson(slug)
        }

    override fun totalRecords(): Int = bridge.totalRecords()

    override fun isUsingNativeRust(): Boolean = bridge.isNativeReady()
}

fun MainViewController(bridge: IosNativeBridge): UIViewController = ComposeUIViewController {
    TlatoaApp(repository = IosTlatoaRepository(bridge))
}
