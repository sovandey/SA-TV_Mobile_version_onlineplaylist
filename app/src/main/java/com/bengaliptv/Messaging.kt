package com.bengaliptv

import com.google.firebase.messaging.FirebaseMessagingService
import com.google.firebase.messaging.RemoteMessage

/**
 * Firebase Cloud Messaging (free). When the app is CLOSED, Android shows the push by itself.
 * This service shows it when the app is open. Needs app/google-services.json (UPDATE-GUIDE.md section 26).
 */
class SatvMessagingService : FirebaseMessagingService() {
    override fun onMessageReceived(message: RemoteMessage) {
        val title = message.notification?.title ?: message.data["title"] ?: return
        val text = message.notification?.body ?: message.data["body"] ?: ""
        val url = message.data["url"] ?: ""
        Notices.post(applicationContext, Notice((System.currentTimeMillis() / 1000).toInt(), title, text, url))
    }
}
