package com.bengaliptv

import android.app.UiModeManager
import android.content.Context
import android.content.res.Configuration
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalContext
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.util.UUID
import java.util.concurrent.TimeUnit

/**
 * Anonymous usage statistics for YOUR OWN free Cloudflare dashboard (cloudflare/worker.js).
 * Only after the user taps "Allow", and only when playlist/config.json has "statsUrl".
 * Sent: a random install id, app version, phone/tv. Cloudflare adds country/city; no IP address is stored.
 */
object Stats {
    @Volatile var foreground = false
    private var baseUrl = ""
    var available by mutableStateOf(false)  // config.json has a statsUrl
    var allowed by mutableStateOf(false)    // the user tapped Allow
    val ready: Boolean get() = available && allowed

    private val client = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.SECONDS)
        .build()

    private fun prefs(context: Context) = context.applicationContext.getSharedPreferences("satv_prefs", Context.MODE_PRIVATE)

    fun init(context: Context) {
        allowed = prefs(context).getBoolean("stats_ok", false)
    }

    fun configure(url: String) {
        val u = url.trim().trimEnd('/')
        baseUrl = if (u.startsWith("https://")) u else ""
        available = baseUrl.isNotEmpty()
    }

    fun setAllowed(context: Context, value: Boolean) {
        allowed = value
        prefs(context).edit().putBoolean("stats_ok", value).putBoolean("stats_asked", true).apply()
    }

    /** kept so older callers still compile; per-channel events are not collected */
    @Suppress("UNUSED_PARAMETER")
    fun event(name: String, vararg params: Pair<String, String>) {
    }

    private fun installId(context: Context): String {
        val p = prefs(context)
        return p.getString("install_id", null) ?: UUID.randomUUID().toString().also { p.edit().putString("install_id", it).apply() }
    }

    private fun isTv(context: Context): Boolean =
        (context.getSystemService(Context.UI_MODE_SERVICE) as? UiModeManager)?.currentModeType == Configuration.UI_MODE_TYPE_TELEVISION

    /** One "I am online" message. Does nothing unless the user allowed it and statsUrl is set. */
    fun ping(context: Context) {
        if (!ready || baseUrl.isEmpty()) return
        val app = context.applicationContext
        val url = "$baseUrl/ping"
        val id = installId(app)
        val platform = if (isTv(app)) "tv" else "phone"
        CoroutineScope(Dispatchers.IO).launch {
            runCatching {
                val body = JSONObject().put("id", id).put("v", BuildConfig.VERSION_NAME).put("p", platform).toString()
                    .toRequestBody("application/json".toMediaType())
                client.newCall(Request.Builder().url(url).post(body).build()).execute().close()
            }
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
                    "app version and whether you use a phone or TV. No name, phone number or contacts are collected."
            )
        },
        confirmButton = { TextButton(onClick = { Stats.setAllowed(context, true); onDone() }) { Text("Allow") } },
        dismissButton = { TextButton(onClick = { Stats.setAllowed(context, false); onDone() }) { Text("No thanks") } }
    )
}
