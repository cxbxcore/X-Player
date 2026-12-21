package com.darklordreleases.xplayer.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

// Negro intenso y acento rojo carmesi.
val XBg = Color(0xFF000000)
val XPanel = Color(0xFF050505)
val XPanelDeep = Color(0xFF030303)
val XBorder = Color(0xFF161616)
val XLine = Color(0xFF121212)
val XText = Color(0xFFECECF4)
val XTextDim = Color(0xFF8F8F9E)
val XTextMuted = Color(0xFF6A6A76)
val XAccent = Color(0xFFDC143C)
val XAccentSoft = Color(0xFFFF5A72)
val XCyan = Color(0xFF22D3EE)
val XPurple = Color(0xFFA855F7)

@Composable
fun XPlayerTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = XAccent,
            onPrimary = Color.White,
            secondary = XCyan,
            onSecondary = Color.Black,
            background = XBg,
            onBackground = XText,
            surface = XPanel,
            onSurface = XText,
            surfaceVariant = Color(0xFF0A0A0A),
            onSurfaceVariant = XTextDim,
            outline = XBorder
        ),
        content = content
    )
}
