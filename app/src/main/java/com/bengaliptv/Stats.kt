package com.bengaliptv

import android.content.Context
import android.os.Bundle
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalContext
import com.google.firebase.analytics.FirebaseAnalytics

/**
 * Anonymous usage statistics (Firebase Analytics) - only AFTER the user taps "Allow".
 * Works only when app/google-services.json exists; without it every call is silently ignored.
 */
object Stats {
    @Volatile private var analytics: FirebaseAnalytics? = null
    @Volatile private var allowed = false
    @Volatile var available = false  // true only when app/google-services.json was added

    fun init(context: Context) {
        val app = context.applicationContext
        allowed = app.getSharedPreferences("satv_prefs", Context.MODE_PRIVATE).getBoolean("stats_ok", false)
        available = runCatching { com.google.firebase.FirebaseApp.getApps(app).isNotEmpty() }.getOrDefault(false)
        analytics = if (available) runCatching { FirebaseAnalytics.getInstance(app) }.getOrNull() else null
        runCatching { analytics?.setAnalyticsCollectionEnabled(allowed) }
    }

    fun setAllowed(context: Context, value: Boolean) {
        allowed = value
        context.applicationContext.getSharedPreferences("satv_prefs", Context.MODE_PRIVATE)
            .edit().putBoolean("stats_ok", value).putBoolean("stats_asked", true).apply()
        runCatching { analytics?.setAnalyticsCollectionEnabled(value) }
    }

    fun event(name: String, vararg params: Pair<String, String>) {
        if (!allowed) return
        runCatching {
            analytics?.logEvent(name, Bundle().apply { params.forEach { (k, v) -> putString(k, v.take(100)) } })
        }
    }
}

/** Asked ONCE (first start). The user can say no and the app works the same. */
@Composable
fun StatsConsentDialog(onDone: () -> Unit) {
    val context = LocalContext.current
    AlertDialog(
        onDismissRequest = { Stats.setAllowed(context, false); onDone() },
        title = { Text("Help improve SA-TV?") },
        text = {
            Text(
                "Allow anonymous usage statistics: approximate location (country/city, from your internet connection), " +
                    "app version, device model and which channels are watched. No name, phone number or contacts are collected."
            )
        },
        confirmButton = { TextButton(onClick = { Stats.setAllowed(context, true); onDone() }) { Text("Allow") } },
        dismissButton = { TextButton(onClick = { Stats.setAllowed(context, false); onDone() }) { Text("No thanks") } }
    )
}
