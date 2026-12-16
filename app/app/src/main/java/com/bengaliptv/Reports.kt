package com.bengaliptv

import android.content.Context
import android.widget.Toast
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalContext
import com.bengaliptv.data.Channel
import com.bengaliptv.data.RemoteSources
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import okhttp3.FormBody
import okhttp3.OkHttpClient
import okhttp3.Request
import java.util.concurrent.TimeUnit

enum class ReportResult { SENT, FAILED, NOT_SET, DUPLICATE }

/**
 * "Is this channel working? Yes / No" report. No GitHub page opens: the answer is sent in the background
 * to a Google Form that you own. Set it up with the GitHub workflow "Set report form" (UPDATE-GUIDE.md).
 */
object Reporter {
    private val client = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.SECONDS)
        .build()

    suspend fun send(context: Context, channel: Channel, category: String, working: Boolean): ReportResult =
        withContext(Dispatchers.IO) {
            val app = context.applicationContext
            val prefs = app.getSharedPreferences("satv_reports", Context.MODE_PRIVATE)
            val key = "r_" + channel.url.hashCode() + "_" + working
            val now = System.currentTimeMillis()
            try {
                val cfg = RemoteSources.loadConfig(app) ?: return@withContext ReportResult.FAILED
                // same phone + same channel + same answer is sent only once per "reportCooldownHours" (config.json, 0 = always send)
                val cooldownMs = cfg.reportCooldownHours.coerceAtLeast(0) * 60L * 60L * 1000L
                if (cooldownMs > 0 && now - prefs.getLong(key, 0L) < cooldownMs) return@withContext ReportResult.DUPLICATE
                // a pasted ".../viewform?..." link is turned into the ".../formResponse" address that accepts answers
                val formUrl = cfg.reportUrl.substringBefore('?').replace("/viewform", "/formResponse")
                if (!formUrl.startsWith("https://docs.google.com/forms/")) return@withContext ReportResult.NOT_SET
                val form = FormBody.Builder()
                fun put(entry: String, value: String) {
                    if (entry.isNotBlank()) form.add(entry, value)
                }
                put(cfg.reportEntryChannel, channel.name)
                put(cfg.reportEntryStatus, if (working) "Working" else "Not working")
                put(cfg.reportEntryInfo, "$category | v${BuildConfig.VERSION_NAME} | ${channel.url}")
                val req = Request.Builder().url(formUrl).post(form.build()).build()
                client.newCall(req).execute().use { r ->
                    if (r.isSuccessful) {
                        prefs.edit().putLong(key, now).apply()
                        ReportResult.SENT
                    } else ReportResult.FAILED
                }
            } catch (e: Exception) {
                ReportResult.FAILED
            }
        }
}

@Composable
fun ReportDialog(channel: Channel, category: String, onDismiss: () -> Unit) {
    val context = LocalContext.current
    fun answer(working: Boolean) {
        onDismiss()
        // own scope: the dialog leaves the screen right after the tap
        CoroutineScope(Dispatchers.Main).launch {
            val msg = when (Reporter.send(context, channel, category, working)) {
                ReportResult.SENT -> "Thank you for your feedback!"
                ReportResult.FAILED -> "Could not send. Please check your internet."
                ReportResult.NOT_SET -> "Reports are not available right now."
                ReportResult.DUPLICATE -> "You already sent this report recently. Thank you!"
            }
            Toast.makeText(context, msg, Toast.LENGTH_SHORT).show()
        }
    }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Is this channel working?") },
        text = { Text(channel.name) },
        confirmButton = { TextButton(onClick = { answer(true) }) { Text("Yes, working") } },
        dismissButton = { TextButton(onClick = { answer(false) }) { Text("No, not working") } }
    )
}
