package com.bengaliptv

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.widget.Toast
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.size
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp

const val BLOG_URL = "https://itsupportbangla.blogspot.com"

/** Opens the share sheet (WhatsApp, Telegram, Messenger, SMS ...) with a download link of this app. */
fun shareApp(context: Context) {
    Stats.event("share_tap")
    val link = "https://github.com/${BuildConfig.REPO}/releases/latest/download/SA-TV.apk"
    val text = "SA-TV: Bengali, Bangladesh, Hindi, Sports TV ar FM Radio, free live! Download the app:\n$link"
    val send = Intent(Intent.ACTION_SEND).apply {
        type = "text/plain"
        putExtra(Intent.EXTRA_SUBJECT, "SA-TV")
        putExtra(Intent.EXTRA_TEXT, text)
    }
    try {
        context.startActivity(Intent.createChooser(send, "Share SA-TV").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (e: Exception) {
        Toast.makeText(context, "Could not open the share menu.", Toast.LENGTH_SHORT).show()
    }
}

/** Opens the blog in the browser. Only when the user taps it (never automatically). */
fun openWebsite(context: Context) {
    try {
        context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(BLOG_URL)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    } catch (e: Exception) {
        Toast.makeText(context, "No browser found.", Toast.LENGTH_SHORT).show()
    }
}

/** Share icon (three dots joined by lines) for the header, next to search. */
@Composable
fun HeaderShare(onClick: () -> Unit) {
    TextButton(onClick = onClick, contentPadding = PaddingValues(0.dp), modifier = Modifier.size(38.dp)) {
        Canvas(Modifier.size(22.dp)) {
            val w = size.width
            val h = size.height
            val r = w * 0.14f
            val top = Offset(w * 0.78f, h * 0.18f)
            val mid = Offset(w * 0.22f, h * 0.50f)
            val bottom = Offset(w * 0.78f, h * 0.82f)
            val stroke = w * 0.07f
            drawLine(Color.White, mid, top, strokeWidth = stroke)
            drawLine(Color.White, mid, bottom, strokeWidth = stroke)
            drawCircle(Color.White, r, top)
            drawCircle(Color.White, r, mid)
            drawCircle(Color.White, r, bottom)
        }
    }
}

/** Shown ONCE after install: the user chooses whether to open the blog. */
@Composable
fun WelcomeDialog(onDone: () -> Unit) {
    val context = LocalContext.current
    fun finish(open: Boolean) {
        context.getSharedPreferences("satv_prefs", Context.MODE_PRIVATE).edit().putBoolean("welcome_done", true).apply()
        if (open) openWebsite(context)
        onDone()
    }
    AlertDialog(
        onDismissRequest = { finish(false) },
        title = { Text("Welcome to SA-TV") },
        text = { Text("Open our blog for tech tips and app news? You can also open it any time from the bottom of the channel list.") },
        confirmButton = { TextButton(onClick = { finish(true) }) { Text("Open blog") } },
        dismissButton = { TextButton(onClick = { finish(false) }) { Text("Not now") } }
    )
}
