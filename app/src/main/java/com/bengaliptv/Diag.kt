package com.bengaliptv

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue

/** Shows at the bottom of the list which GitHub repo / playlist the app really reads (to find "channels not showing" problems). */
object ListInfo {
    var text by mutableStateOf("")
}
