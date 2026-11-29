package org.tlatoa.ui

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import org.tlatoa.core.AndroidTlatoaRepository

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val repository = AndroidTlatoaRepository(applicationContext)
        setContent {
            TlatoaApp(repository = repository)
        }
    }
}
