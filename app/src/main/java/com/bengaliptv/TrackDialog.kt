package com.bengaliptv

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Checkbox
import androidx.compose.material3.CheckboxDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.RadioButton
import androidx.compose.material3.RadioButtonDefaults
import androidx.compose.material3.Surface
import androidx.compose.material3.Switch
import androidx.compose.material3.SwitchDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.media3.common.TrackGroup

/** One selectable video or audio track of the stream that is playing. */
data class TrackOpt(val group: TrackGroup, val index: Int, val label: String, val height: Int) {
    val key: String get() = "${System.identityHashCode(group)}:$index"
}

private val TAccent = Color(0xFF13C5D4)
private val TCard = Color(0xFF111A24)
private val TMuted = Color(0xFF8FA1B3)

/**
 * "Select tracks" window: VIDEO (None / Auto / each quality with checkbox) and AUDIO tabs,
 * plus "Slow internet mode". videoMode: 0 = Auto, 1 = None (no video), 2 = chosen qualities.
 */
@Composable
fun TrackDialog(
    video: List<TrackOpt>,
    audio: List<TrackOpt>,
    startVideoMode: Int,
    startVideoKeys: Set<String>,
    startAudioKey: String?,
    startSlow: Boolean,
    onApply: (videoMode: Int, videoKeys: Set<String>, audioKey: String?, slow: Boolean) -> Unit,
    onCancel: () -> Unit
) {
    var tab by remember { mutableStateOf(0) }
    var vMode by remember { mutableStateOf(startVideoMode) }
    var vKeys by remember { mutableStateOf(startVideoKeys) }
    var aKey by remember { mutableStateOf(startAudioKey) }
    var slow by remember { mutableStateOf(startSlow) }
    val maxList = (LocalConfiguration.current.screenHeightDp * 0.42f).dp

    Dialog(onDismissRequest = onCancel, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        Surface(
            shape = RoundedCornerShape(24.dp),
            color = TCard,
            border = BorderStroke(1.dp, Color(0xFF263444)),
            modifier = Modifier.fillMaxWidth(0.92f).widthIn(max = 460.dp)
        ) {
            Column(Modifier.padding(horizontal = 16.dp, vertical = 14.dp)) {
                Text("Select tracks", color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.SemiBold)
                Text("Choose video quality and audio", color = TMuted, fontSize = 13.sp)
                Spacer(Modifier.height(10.dp))
                Row(Modifier.fillMaxWidth()) {
                    TabLabel("VIDEO", tab == 0, Modifier.weight(1f)) { tab = 0 }
                    TabLabel("AUDIO", tab == 1, Modifier.weight(1f)) { tab = 1 }
                }
                Spacer(Modifier.height(8.dp))
                Column(Modifier.heightIn(max = maxList).verticalScroll(rememberScrollState())) {
                    if (tab == 0) {
                        OptionRow("None (no video)", vMode == 1, false) { vMode = 1; vKeys = emptySet() }
                        OptionRow("Auto", vMode == 0, false) { vMode = 0; vKeys = emptySet() }
                        video.forEach { t ->
                            OptionRow(t.label, vMode == 2 && t.key in vKeys, true) {
                                val next = if (vMode == 2) (if (t.key in vKeys) vKeys - t.key else vKeys + t.key) else setOf(t.key)
                                if (next.isEmpty()) {
                                    vMode = 0
                                    vKeys = emptySet()
                                } else {
                                    vMode = 2
                                    vKeys = next
                                }
                            }
                        }
                        if (video.size < 2) {
                            Text(
                                "This stream has only one video quality, so there is nothing lower to choose.",
                                color = TMuted, fontSize = 12.sp, modifier = Modifier.padding(12.dp)
                            )
                        }
                    } else {
                        OptionRow("Auto", aKey == null, false) { aKey = null }
                        audio.forEach { t -> OptionRow(t.label, aKey == t.key, false) { aKey = t.key } }
                        if (audio.size < 2) {
                            Text(
                                "This stream has only one audio track.",
                                color = TMuted, fontSize = 12.sp, modifier = Modifier.padding(12.dp)
                            )
                        }
                    }
                }
                Spacer(Modifier.height(8.dp))
                Row(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).clickable { slow = !slow }.padding(horizontal = 12.dp, vertical = 8.dp),
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Column(Modifier.weight(1f)) {
                        Text("Slow internet mode", color = Color.White, fontSize = 15.sp)
                        Text(
                            "Picks the lowest quality (if the stream has more than one) and stays further behind live, so it stops less.",
                            color = TMuted, fontSize = 11.sp
                        )
                    }
                    Switch(
                        checked = slow, onCheckedChange = null,
                        colors = SwitchDefaults.colors(checkedTrackColor = TAccent, checkedThumbColor = Color.White)
                    )
                }
                Spacer(Modifier.height(10.dp))
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    OutlinedButton(onClick = onCancel, modifier = Modifier.weight(1f)) { Text("Cancel", color = TMuted) }
                    Button(
                        onClick = { onApply(vMode, vKeys, aKey, slow) },
                        modifier = Modifier.weight(1f),
                        colors = ButtonDefaults.buttonColors(containerColor = TAccent, contentColor = Color(0xFF06222A))
                    ) { Text("Apply", fontWeight = FontWeight.SemiBold) }
                }
            }
        }
    }
}

@Composable
private fun TabLabel(text: String, selected: Boolean, modifier: Modifier, onClick: () -> Unit) {
    Column(modifier.clickable(onClick = onClick).padding(vertical = 8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Text(text, color = if (selected) Color.White else TMuted, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
        Spacer(Modifier.height(6.dp))
        Surface(
            color = if (selected) TAccent else Color.Transparent,
            modifier = Modifier.height(3.dp).fillMaxWidth(0.55f)
        ) {}
    }
}

@Composable
private fun OptionRow(text: String, selected: Boolean, checkbox: Boolean, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).clickable(onClick = onClick).padding(horizontal = 12.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        Text(text, color = Color.White, fontSize = 16.sp, modifier = Modifier.weight(1f))
        if (checkbox) {
            Checkbox(
                checked = selected, onCheckedChange = null,
                colors = CheckboxDefaults.colors(checkedColor = TAccent, uncheckedColor = TMuted)
            )
        } else {
            RadioButton(
                selected = selected, onClick = null,
                colors = RadioButtonDefaults.colors(selectedColor = TAccent, unselectedColor = TMuted)
            )
        }
    }
}
