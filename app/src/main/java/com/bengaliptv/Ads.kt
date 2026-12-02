package com.bengaliptv

import android.content.Context
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import com.google.android.gms.ads.AdRequest
import com.google.android.gms.ads.AdSize
import com.google.android.gms.ads.AdView
import com.google.android.gms.ads.MobileAds

/** Ads can be switched off from GitHub: playlist/config.json -> "adsEnabled": false (no new APK needed). */
object AdsState {
    var enabled by mutableStateOf(true)
}

/** Starts the AdMob SDK on a background thread. */
fun initAds(context: Context) {
    val app = context.applicationContext
    Thread { runCatching { MobileAds.initialize(app) } }.start()
}

/** 320x50 AdMob banner. The ad unit id comes from BuildConfig.ADMOB_BANNER_ID (Google TEST id by default). */
@Composable
fun AdBanner(modifier: Modifier = Modifier) {
    AndroidView(
        modifier = modifier.fillMaxWidth().height(50.dp),
        factory = { ctx ->
            AdView(ctx).apply {
                setAdSize(AdSize.BANNER)
                adUnitId = BuildConfig.ADMOB_BANNER_ID
                loadAd(AdRequest.Builder().build())
            }
        },
        onRelease = { it.destroy() }
    )
}
