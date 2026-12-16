package com.bengaliptv

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.platform.LocalContext
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.NetworkType
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import com.bengaliptv.data.RemoteConfig
import com.bengaliptv.data.RemoteSources
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.util.concurrent.TimeUnit

/**
 * Notifications WITHOUT Firebase: the app reads playlist/config.json (noticeId / noticeTitle / noticeText / noticeUrl)
 * every ~3 hours in the background and shows a notification when noticeId is new. If the phone blocks
 * notifications, the same message is shown as a popup the next time the app is opened.
 * Send one with the GitHub workflow "Send notification".
 */
data class Notice(val id: Int, val title: String, val text: String, val url: String)

object Notices {
    private const val CHANNEL_ID = "satv_news"

    private fun prefs(ctx: Context) = ctx.getSharedPreferences("satv_prefs", Context.MODE_PRIVATE)

    /** A notice this phone has not shown yet. A fresh install only remembers the current id (no old news). */
    fun pending(ctx: Context, cfg: RemoteConfig): Notice? {
        val p = prefs(ctx)
        val seen = p.getInt("notice_seen", -1)
        if (seen == -1) {
            p.edit().putInt("notice_seen", maxOf(cfg.noticeId, 0)).apply()
            return null
        }
        if (cfg.noticeId <= 0 || cfg.noticeTitle.isBlank()) return null
        return if (cfg.noticeId > seen) Notice(cfg.noticeId, cfg.noticeTitle, cfg.noticeText, cfg.noticeUrl) else null
    }

    fun markSeen(ctx: Context, id: Int) {
        prefs(ctx).edit().putInt("notice_seen", id).apply()
    }

    fun schedule(ctx: Context) {
        val work = PeriodicWorkRequestBuilder<NoticeWorker>(15, TimeUnit.MINUTES)
            .setConstraints(Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build())
            .build()
        WorkManager.getInstance(ctx.applicationContext)
            .enqueueUniquePeriodicWork("satv_notice", ExistingPeriodicWorkPolicy.UPDATE, work)
    }

    /** The notification channel must exist before the first notification (also used by Firebase push). */
    fun ensureChannel(ctx: Context) {
        if (Build.VERSION.SDK_INT >= 26) {
            val m = ctx.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            m.createNotificationChannel(NotificationChannel(CHANNEL_ID, "SA-TV news", NotificationManager.IMPORTANCE_DEFAULT))
        }
    }

    /** Android 13+: ask once for the notification permission. */
    fun askPermission(activity: Activity) {
        if (Build.VERSION.SDK_INT < 33) return
        val p = prefs(activity)
        if (p.getBoolean("notif_asked", false)) return
        if (activity.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED) return
        p.edit().putBoolean("notif_asked", true).apply()
        activity.requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), 102)
    }

    /** Shows a system notification. Returns false when notifications are switched off for the app. */
    @SuppressLint("MissingPermission")
    fun post(ctx: Context, n: Notice): Boolean {
        val nm = NotificationManagerCompat.from(ctx)
        if (!nm.areNotificationsEnabled()) return false
        ensureChannel(ctx)
        val intent = if (n.url.startsWith("https://")) Intent(Intent.ACTION_VIEW, Uri.parse(n.url))
        else ctx.packageManager.getLaunchIntentForPackage(ctx.packageName) ?: Intent()
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        val pi = PendingIntent.getActivity(ctx, n.id, intent, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
        val notification = NotificationCompat.Builder(ctx, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(n.title)
            .setContentText(n.text)
            .setStyle(NotificationCompat.BigTextStyle().bigText(n.text))
            .setAutoCancel(true)
            .setContentIntent(pi)
            .build()
        return try {
            nm.notify(n.id, notification)
            true
        } catch (e: SecurityException) {
            false
        }
    }
}

class NoticeWorker(ctx: Context, params: WorkerParameters) : CoroutineWorker(ctx, params) {
    override suspend fun doWork(): Result {
        val app = applicationContext
        val cfg = withContext(Dispatchers.IO) { RemoteSources.loadConfig(app) } ?: return Result.retry()
        val n = Notices.pending(app, cfg) ?: return Result.success()
        if (Notices.post(app, n)) Notices.markSeen(app, n.id)  // not posted (notifications off): the app shows a popup instead
        return Result.success()
    }
}

@Composable
fun NoticeDialog(n: Notice, onDone: () -> Unit) {
    val context = LocalContext.current
    val hasUrl = n.url.startsWith("https://")
    fun close(open: Boolean) {
        Notices.markSeen(context, n.id)
        if (open) {
            try {
                context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(n.url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
            } catch (e: Exception) {
                // no browser
            }
        }
        onDone()
    }
    if (hasUrl) {
        AlertDialog(
            onDismissRequest = { close(false) },
            title = { Text(n.title) },
            text = { Text(n.text) },
            confirmButton = { TextButton(onClick = { close(true) }) { Text("Open") } },
            dismissButton = { TextButton(onClick = { close(false) }) { Text("Close") } }
        )
    } else {
        AlertDialog(
            onDismissRequest = { close(false) },
            title = { Text(n.title) },
            text = { Text(n.text) },
            confirmButton = { TextButton(onClick = { close(false) }) { Text("OK") } }
        )
    }
}
