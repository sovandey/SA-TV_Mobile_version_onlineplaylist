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
import kotlin.math.abs
import kotlin.math.cos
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

private class Spark(val x: Float, val y: Float, val speed: Float, val radius: Float, val phase: Float)

/**
 * Start screen (function name kept so MainActivity does not change; the picture is the festive splash image):
 * the logo zooms in, keeps breathing, a golden shine sweeps over it, gold sparkles rise and twinkle,
 * and three fireworks burst around it.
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
    val loop by t.animateFloat(0f, 1f, infiniteRepeatable(tween(9000, easing = LinearEasing), RepeatMode.Restart), label = "loop")
    val shine by t.animateFloat(0f, 1f, infiniteRepeatable(tween(2800, easing = LinearEasing), RepeatMode.Restart), label = "shine")
    // whole-number speeds, so nothing jumps when the 9 second loop restarts
    val sparks = remember {
        List(60) {
            Spark(
                x = Random.nextFloat(), y = Random.nextFloat(),
                speed = (1 + Random.nextInt(3)).toFloat(),
                radius = 1.2f + Random.nextFloat() * 2.8f,
                phase = Random.nextFloat() * 6.2832f
            )
        }
    }
    val gold = Color(0xFFFFD36B)
    val burstX = floatArrayOf(0.18f, 0.82f, 0.5f)
    val burstY = floatArrayOf(0.2f, 0.3f, 0.1f)
    Box(Modifier.fillMaxSize().background(Color(0xFF0A1220)), contentAlignment = Alignment.Center) {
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
            val h = size.height
            val x = -w * 0.3f + w * 1.6f * shine
            drawRect(
                Brush.horizontalGradient(
                    listOf(Color.Transparent, gold.copy(alpha = 0.14f), Color.Transparent),
                    startX = x - w * 0.15f, endX = x + w * 0.15f
                )
            )
            // gold sparkles rising and twinkling
            for (s in sparks) {
                val y = h - ((loop * s.speed + s.y) % 1f) * h
                val sway = 0.02f * sin(6.2832f * loop * s.speed + s.phase)
                val twinkle = 0.3f + 0.7f * abs(sin(6.2832f * loop * s.speed * 2f + s.phase))
                drawCircle(gold.copy(alpha = 0.75f * twinkle), radius = s.radius.dp.toPx(), center = Offset((s.x + sway) * w, y))
            }
            // three fireworks, one after the other
            for (b in 0 until 3) {
                val p = (loop * 3f + b / 3f) % 1f
                val reach = size.minDimension * 0.22f * p
                for (i in 0 until 20) {
                    val a = 6.2832f * i / 20f + b
                    drawCircle(
                        gold.copy(alpha = (1f - p) * 0.9f),
                        radius = ((1f - p) * 3.5f + 1f).dp.toPx(),
                        center = Offset(burstX[b] * w + cos(a) * reach, burstY[b] * h + sin(a) * reach)
                    )
                }
            }
        }
    }
}
