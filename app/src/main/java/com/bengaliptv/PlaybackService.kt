package com.bengaliptv

import android.content.Context
import android.content.Intent
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.exoplayer.DefaultRenderersFactory
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import androidx.media3.exoplayer.upstream.DefaultLoadErrorHandlingPolicy
import androidx.media3.session.MediaSession
import androidx.media3.session.MediaSessionService

/** One ExoPlayer for the whole app, shared by the screen and the background service. */
object Playback {
    private var player: ExoPlayer? = null

    fun get(context: Context): ExoPlayer {
        player?.let { return it }
        val app = context.applicationContext
        val http = androidx.media3.datasource.DefaultHttpDataSource.Factory()
            .setAllowCrossProtocolRedirects(true)
            .setConnectTimeoutMs(15_000)
            .setReadTimeoutMs(20_000)
            .setUserAgent("Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36")
        // If the hardware decoder fails to start, Android tries the next decoder (often a software one)
        // instead of giving a black screen / "Stream could not be played".
        val renderers = DefaultRenderersFactory(app).setEnableDecoderFallback(true)
        // After a stall the player waits for 12 seconds of video (default 5) before it plays again, so on a
        // slow connection it does not stop every few seconds.
        val loadControl = androidx.media3.exoplayer.DefaultLoadControl.Builder()
            .setBufferDurationsMs(50_000, 50_000, 2_500, 12_000)
            .build()
        val p = ExoPlayer.Builder(app, renderers)
            .setLoadControl(loadControl)
            .setMediaSourceFactory(
                DefaultMediaSourceFactory(app)
                    .setDataSourceFactory(http)
                    .setLoadErrorHandlingPolicy(DefaultLoadErrorHandlingPolicy(8))
            )
            .setAudioAttributes(
                AudioAttributes.Builder()
                    .setUsage(C.USAGE_MEDIA)
                    .setContentType(C.AUDIO_CONTENT_TYPE_MOVIE)
                    .build(),
                true
            )
            .setHandleAudioBecomingNoisy(true)
            .setWakeMode(C.WAKE_MODE_NETWORK)
            .build()
        player = p
        return p
    }
}

/**
 * Keeps playback alive when the screen is locked or the app is in the background and shows the
 * lock-screen / notification player. Android starts it as a "media playback" foreground service.
 */
class PlaybackService : MediaSessionService() {
    private var session: MediaSession? = null

    override fun onCreate() {
        super.onCreate()
        session = MediaSession.Builder(this, Playback.get(this))
            .setCallback(object : MediaSession.Callback {
                override fun onConnect(
                    session: MediaSession,
                    controller: MediaSession.ControllerInfo
                ): MediaSession.ConnectionResult {
                    // other apps must not be able to control SA-TV's player
                    val ok = controller.packageName == this@PlaybackService.packageName ||
                        session.isMediaNotificationController(controller) || controller.isTrusted
                    return if (ok) MediaSession.ConnectionResult.AcceptedResultBuilder(session).build()
                    else MediaSession.ConnectionResult.reject()
                }
            })
            .build()
    }

    override fun onGetSession(controllerInfo: MediaSession.ControllerInfo): MediaSession? = session

    override fun onTaskRemoved(rootIntent: Intent?) {
        // app swiped away from recents: stop the sound
        Playback.get(this).pause()
        stopSelf()
        super.onTaskRemoved(rootIntent)
    }

    override fun onDestroy() {
        session?.release()
        session = null
        super.onDestroy()
    }
}
