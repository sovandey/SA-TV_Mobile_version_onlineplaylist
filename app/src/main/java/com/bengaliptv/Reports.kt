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

/**
 * "Is this channel working? Yes / No" report. No GitHub page opens: the answer is sent in the background
 * to a Google Form that you own (set reportUrl + entry ids in playlist/config.json, see UPDATE-GUIDE.md).
 */
object Reporter {
    private val client = OkHttpClient.Builder()
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(10, TimeUnit.SECONDS)
        .build()

    /** true = sent (or already sent recently), false = could not be sent. */
    suspend fun send(context: Context, channel: Channel, category: String, working: Boolean): Boolean =
        withContext(Dispatchers.IO) {
            val app = context.applicationContext
            val prefs = app.getSharedPreferences("satv_reports", Context.MODE_PRIVATE)
            val key = "r_" + channel.url.hashCode() + "_" + working
            val now = System.currentTimeMillis()
            if (now - prefs.getLong(key, 0L) < 6 * 60 * 60 * 1000L) return@withContext true // no spam
            try {
                val cfg = RemoteSources.loadConfig(app) ?: return@withContext false
                if (!cfg.reportUrl.startsWith("https://docs.google.com/forms/")) return@withContext false
                val form = FormBody.Builder()
                fun put(entry: String, value: String) {
                    if (entry.isNotBlank()) form.add(entry, value)
                }
                put(cfg.reportEntryChannel, channel.name)
                put(cfg.reportEntryStatus, if (working) "Working" else "Not working")
                put(cfg.reportEntryInfo, "$category | v${BuildConfig.VERSION_NAME} | ${channel.url}")
                val req = Request.Builder().url(cfg.reportUrl).post(form.build()).build()
                client.newCall(req).execute().use { r ->
                    if (r.isSuccessful) {
                        prefs.edit().putLong(key, now).apply()
                        true
                    } else false
                }
            } catch (e: Exception) {
                false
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
            val ok = Reporter.send(context, channel, category, working)
            Toast.makeText(
                context,
                if (ok) "Thank you for your feedback!" else "Could not send. Please check your internet.",
                Toast.LENGTH_SHORT
            ).show()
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
