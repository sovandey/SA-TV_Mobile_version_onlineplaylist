package com.bengaliptv

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.dp
import kotlin.math.sin
import kotlin.random.Random

/** Small SA-TV logo (header / TV menu) that gently "breathes". Give it size and clip in [modifier]. */
@Composable
fun AnimatedLogo(modifier: Modifier = Modifier) {
    val t = rememberInfiniteTransition(label = "logo")
    val s by t.animateFloat(
        1f, 1.06f,
        infiniteRepeatable(tween(1700, easing = FastOutSlowInEasing), RepeatMode.Reverse),
        label = "logoScale"
    )
    Image(
        painter = painterResource(id = R.drawable.satv_logo),
        contentDescription = "SA-TV",
        contentScale = ContentScale.Crop,
        modifier = modifier.graphicsLayer {
            scaleX = s
            scaleY = s
        }
    )
}

private class Flake(val x: Float, val y: Float, val speed: Float, val radius: Float, val phase: Float)

/**
 * Start screen: the Christmas SA-TV logo zooms in, keeps breathing, a light shine sweeps over it
 * and snow falls over the whole screen.
 */
@Composable
fun ChristmasSplash() {
    val intro = remember { Animatable(0f) }
    LaunchedEffect(Unit) { intro.animateTo(1f, tween(1400, easing = FastOutSlowInEasing)) }
    val t = rememberInfiniteTransition(label = "splash")
    val breathe by t.animateFloat(
        1f, 1.03f,
        infiniteRepeatable(tween(2200, easing = FastOutSlowInEasing), RepeatMode.Reverse),
        label = "breathe"
    )
    val snow by t.animateFloat(0f, 1f, infiniteRepeatable(tween(9000, easing = LinearEasing), RepeatMode.Restart), label = "snow")
    val shine by t.animateFloat(0f, 1f, infiniteRepeatable(tween(2800, easing = LinearEasing), RepeatMode.Restart), label = "shine")
    // whole-number speeds, so the snow does not jump when the 9 second loop restarts
    val flakes = remember {
        List(70) {
            Flake(
                x = Random.nextFloat(), y = Random.nextFloat(),
                speed = (1 + Random.nextInt(3)).toFloat(),
                radius = 1.5f + Random.nextFloat() * 3.5f,
                phase = Random.nextFloat() * 6.2832f
            )
        }
    }
    Box(Modifier.fillMaxSize().background(Color(0xFF0B142C)), contentAlignment = Alignment.Center) {
        Image(
            painter = painterResource(id = R.drawable.satv_splash),
            contentDescription = "SA-TV",
            contentScale = ContentScale.Fit,
            modifier = Modifier.fillMaxSize().graphicsLayer {
                val sc = (0.85f + 0.15f * intro.value) * breathe
                scaleX = sc
                scaleY = sc
                alpha = intro.value
            }
        )
        Canvas(Modifier.fillMaxSize()) {
            val w = size.width
            val x = -w * 0.3f + w * 1.6f * shine
            drawRect(
                Brush.horizontalGradient(
                    listOf(Color.Transparent, Color.White.copy(alpha = 0.16f), Color.Transparent),
                    startX = x - w * 0.15f, endX = x + w * 0.15f
                )
            )
            for (f in flakes) {
                val y = ((snow * f.speed + f.y) % 1f) * size.height
                val sway = 0.03f * sin(6.2832f * snow * f.speed + f.phase)
                drawCircle(
                    Color.White.copy(alpha = 0.45f + 0.12f * f.speed),
                    radius = f.radius.dp.toPx(),
                    center = Offset((f.x + sway) * w, y)
                )
            }
        }
    }
}
