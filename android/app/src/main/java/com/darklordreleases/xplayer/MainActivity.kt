package com.darklordreleases.xplayer

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import com.darklordreleases.xplayer.ui.AppRoot
import com.darklordreleases.xplayer.ui.XPlayerTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            XPlayerTheme {
                AppRoot()
            }
        }
    }
}
