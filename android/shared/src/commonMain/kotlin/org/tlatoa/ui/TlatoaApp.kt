package org.tlatoa.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalUriHandler
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextDecoration
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import org.tlatoa.core.TlatoaRepository
import org.tlatoa.data.PoliticoSummary
import org.tlatoa.data.parseDetailJson
import org.tlatoa.ui.theme.TlatoaTheme
import org.tlatoa.ui.theme.parseHexColor

@Composable
fun TlatoaApp(repository: TlatoaRepository) {
    val systemDark = isSystemInDarkTheme()
    var darkMode by remember { mutableStateOf(systemDark) }

    TlatoaTheme(darkTheme = darkMode) {
        Surface(
            modifier = Modifier.fillMaxSize(),
            color = MaterialTheme.colorScheme.background
        ) {
            TlatoaSearchScreen(
                repository = repository,
                darkMode = darkMode,
                onToggleDarkMode = { darkMode = !darkMode }
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun TlatoaSearchScreen(
    repository: TlatoaRepository,
    darkMode: Boolean,
    onToggleDarkMode: () -> Unit
) {
    var dbReady by remember { mutableStateOf(false) }
    var dbError by remember { mutableStateOf(false) }
    var totalCount by remember { mutableStateOf(0) }
    var searchQuery by remember { mutableStateOf("") }
    var results by remember { mutableStateOf<List<PoliticoSummary>>(emptyList()) }
    var isSearching by remember { mutableStateOf(false) }
    var selectedPolitico by remember { mutableStateOf<PoliticoSummary?>(null) }
    var selectedJson by remember { mutableStateOf("") }

    LaunchedEffect(Unit) {
        val ok = repository.initialize()
        dbReady = ok
        dbError = !ok
        if (ok) {
            totalCount = repository.totalRecords()
        }
    }

    LaunchedEffect(searchQuery, dbReady) {
        if (!dbReady) return@LaunchedEffect
        val trimmed = searchQuery.trim()
        if (trimmed.isEmpty()) {
            isSearching = true
            results = repository.listInitial(limit = 40)
            isSearching = false
        } else if (trimmed.length >= 2) {
            delay(180)
            isSearching = true
            results = repository.search(trimmed, limit = 40)
            isSearching = false
        } else {
            results = emptyList()
            isSearching = false
        }
    }

    LaunchedEffect(selectedPolitico, dbReady) {
        val current = selectedPolitico
        selectedJson = if (current != null && dbReady) {
            repository.getPoliticoDetailsJson(current.slug)
        } else {
            ""
        }
    }

    if (selectedPolitico != null) {
        PoliticoDetailDialog(
            summary = selectedPolitico!!,
            rawJson = selectedJson,
            onDismiss = { selectedPolitico = null }
        )
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = {
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        Box(
                            modifier = Modifier
                                .size(28.dp)
                                .clip(CircleShape)
                                .background(MaterialTheme.colorScheme.primary),
                            contentAlignment = Alignment.Center
                        ) {
                            Text(
                                text = "T",
                                color = MaterialTheme.colorScheme.onPrimary,
                                fontWeight = FontWeight.Bold,
                                fontSize = 15.sp
                            )
                        }
                        Column {
                            Text(
                                text = "Proyecto Tlatoa",
                                fontWeight = FontWeight.Bold,
                                fontSize = 17.sp
                            )
                            if (dbReady) {
                                Text(
                                    text = "$totalCount registros · Offline FTS5",
                                    fontSize = 11.sp,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                        }
                    }
                },
                actions = {
                    TextButton(
                        onClick = onToggleDarkMode,
                        modifier = Modifier.semantics {
                            contentDescription = if (darkMode) "Cambiar a modo claro" else "Cambiar a modo oscuro"
                        }
                    ) {
                        Text(
                            text = if (darkMode) "Claro" else "Oscuro",
                            fontSize = 12.sp,
                            fontWeight = FontWeight.SemiBold
                        )
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.surface
                )
            )
        }
    ) { padding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(horizontal = 16.dp)
        ) {
            Spacer(modifier = Modifier.height(8.dp))

            OutlinedTextField(
                value = searchQuery,
                onValueChange = { searchQuery = it },
                enabled = dbReady,
                modifier = Modifier
                    .fillMaxWidth()
                    .semantics {
                        contentDescription = "Buscar por nombre, estado, cargo o partido"
                    },
                placeholder = { Text("Buscar por nombre, estado o partido...") },
                trailingIcon = {
                    if (searchQuery.isNotEmpty()) {
                        TextButton(onClick = { searchQuery = "" }) {
                            Text("Limpiar", fontSize = 12.sp)
                        }
                    }
                },
                singleLine = true,
                shape = RoundedCornerShape(16.dp)
            )

            Spacer(modifier = Modifier.height(12.dp))

            when {
                dbError -> {
                    Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        Text(
                            text = "No fue posible inicializar la base de datos local (tlatoa.db).",
                            color = MaterialTheme.colorScheme.error,
                            fontSize = 14.sp
                        )
                    }
                }
                !dbReady -> {
                    Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        Column(horizontalAlignment = Alignment.CenterHorizontally) {
                            CircularProgressIndicator()
                            Spacer(modifier = Modifier.height(12.dp))
                            Text(
                                text = "Preparando catálogo offline...",
                                fontSize = 14.sp,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }
                }
                results.isEmpty() && searchQuery.trim().length == 1 -> {
                    Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        Text(
                            text = "Teclea al menos 2 letras para buscar sin internet.",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            fontSize = 14.sp
                        )
                    }
                }
                results.isEmpty() && !isSearching -> {
                    Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                        Text(
                            text = "Sin resultados para \"$searchQuery\".",
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            fontSize = 14.sp
                        )
                    }
                }
                else -> {
                    LazyColumn(
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                        contentPadding = PaddingValues(bottom = 24.dp)
                    ) {
                        items(results, key = { it.slug }) { politico ->
                            PoliticoCard(
                                politico = politico,
                                onClick = { selectedPolitico = politico }
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun PoliticoCard(politico: PoliticoSummary, onClick: () -> Unit) {
    val nombre = politico.nombreCompleto.ifBlank { "Sin datos" }
    val partido = politico.partido.ifBlank { "Sin datos" }
    val cargo = politico.cargo.ifBlank { "Sin datos" }
    val entidad = politico.entidad.ifBlank { "Sin datos" }

    Card(
        modifier = Modifier
            .fillMaxWidth()
            .semantics(mergeDescendants = true) {
                contentDescription = "$nombre, $partido, $cargo, $entidad"
            }
            .clickable(role = Role.Button, onClick = onClick),
        shape = RoundedCornerShape(14.dp),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.surface
        ),
        elevation = CardDefaults.cardElevation(defaultElevation = 1.dp)
    ) {
        Column(
            modifier = Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                val parsedColor = parseHexColor(politico.partidoColor)
                Surface(
                    color = parsedColor,
                    shape = RoundedCornerShape(6.dp)
                ) {
                    Text(
                        text = partido,
                        color = Color.White,
                        fontWeight = FontWeight.Bold,
                        fontSize = 11.sp,
                        modifier = Modifier.padding(horizontal = 8.dp, vertical = 3.dp)
                    )
                }

                Text(
                    text = entidad,
                    fontSize = 12.sp,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    fontWeight = FontWeight.Medium
                )
            }

            Text(
                text = nombre,
                fontWeight = FontWeight.Bold,
                fontSize = 16.sp,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )

            Text(
                text = cargo,
                fontSize = 13.sp,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis
            )
        }
    }
}

@Composable
fun PoliticoDetailDialog(
    summary: PoliticoSummary,
    rawJson: String,
    onDismiss: () -> Unit
) {
    val uriHandler = LocalUriHandler.current
    val detail = remember(rawJson) { parseDetailJson(rawJson) }

    AlertDialog(
        onDismissRequest = onDismiss,
        confirmButton = {
            TextButton(onClick = onDismiss) {
                Text("Cerrar")
            }
        },
        title = {
            Text(
                text = summary.nombreCompleto.ifBlank { "Sin datos" },
                fontWeight = FontWeight.Bold,
                fontSize = 18.sp
            )
        },
        text = {
            Column(
                modifier = Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                Text("Partido: ${summary.partido.ifBlank { "Sin datos" }}", fontWeight = FontWeight.SemiBold)
                Text("Cargo: ${summary.cargo.ifBlank { "Sin datos" }}")
                Text("Cámara / Institución: ${summary.camara.ifBlank { "Sin datos" }}")
                Text("Entidad: ${summary.entidad.ifBlank { "Sin datos" }}")

                if (detail != null) {
                    Text("Principio de elección: ${detail.principio}")
                    Text("Periodo / Inicio: ${detail.periodo}")
                    Text("Suplente: ${detail.suplente}")
                    Text("Escolaridad: ${detail.escolaridad}")

                    Spacer(modifier = Modifier.height(4.dp))
                    val fuente = detail.fuenteUrl
                    if (fuente.startsWith("https://") || fuente.startsWith("http://")) {
                        Text(
                            text = "Abrir fuente oficial: $fuente",
                            fontSize = 12.sp,
                            color = MaterialTheme.colorScheme.primary,
                            textDecoration = TextDecoration.Underline,
                            modifier = Modifier.clickable(role = Role.Button) {
                                try {
                                    uriHandler.openUri(fuente)
                                } catch (_: Exception) {
                                }
                            }
                        )
                    } else {
                        Text(
                            text = "Fuente oficial: Sin datos",
                            fontSize = 12.sp,
                            color = MaterialTheme.colorScheme.onSurfaceVariant
                        )
                    }
                }
            }
        }
    )
}
