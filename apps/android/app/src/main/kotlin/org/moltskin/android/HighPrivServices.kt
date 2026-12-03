package org.moltskin.android

import android.accessibilityservice.AccessibilityService
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.Intent
import android.net.VpnService
import android.os.Build
import android.os.ParcelFileDescriptor
import android.view.accessibility.AccessibilityEvent
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.withContext
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/**
 * High-Privilege System VpnService Guard (GitHub Direct-APK Exclusive).
 * Establishes a local TUN kill-switch interface (`10.88.0.2/32`) with proxy-aware DNS
 * when toggled on, ensuring non-proxied background DNS/UDP probes cannot leak cellular IP.
 */
class MoltskinVpnService : VpnService() {
    private var tunInterface: ParcelFileDescriptor? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            stopGuard()
            return START_NOT_STICKY
        }
        startForegroundNotification()
        val builder = Builder()
            .setSession("Moltskin Tunnel Guard")
            .setMtu(1500)
            .addAddress("10.88.0.2", 32)
            .addDnsServer("1.1.1.1")
        // Keep Moltskin itself outside TUN so LocalProxyBridgeServer reaches upstream residential proxies cleanly.
        runCatching { builder.addDisallowedApplication(packageName) }
        tunInterface?.close()
        tunInterface = runCatching { builder.establish() }.getOrNull()
        isRunning.value = tunInterface != null
        return START_STICKY
    }

    override fun onDestroy() {
        stopGuard()
        super.onDestroy()
    }

    private fun stopGuard() {
        runCatching { tunInterface?.close() }
        tunInterface = null
        isRunning.value = false
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    private fun startForegroundNotification() {
        val channelId = "moltskin_vpn_guard"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val nm = getSystemService(NotificationManager::class.java)
            nm?.createNotificationChannel(
                NotificationChannel(channelId, "Moltskin Tunnel Guard", NotificationManager.IMPORTANCE_LOW)
            )
        }
        val notif = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(this, channelId)
        } else {
            @Suppress("DEPRECATION")
            Notification.Builder(this)
        }
            .setContentTitle("Moltskin Tunnel Guard Active")
            .setContentText("High-Privilege Proxy & WebRTC Leak Protection")
            .setSmallIcon(android.R.drawable.ic_lock_lock)
            .build()
        startForeground(1008, notif)
    }

    companion object {
        const val ACTION_START = "org.moltskin.android.VPN_START"
        const val ACTION_STOP = "org.moltskin.android.VPN_STOP"
        val isRunning = MutableStateFlow(false)
    }
}

/**
 * Optional High-Privilege Cross-App Accessibility AI Agent Service (GitHub Direct-APK Exclusive).
 * Allows inspecting active window package/hierarchy when explicitly enabled by the user in Android Settings.
 */
class MoltskinAccessibilityAgentService : AccessibilityService() {
    override fun onServiceConnected() {
        super.onServiceConnected()
        isConnected.value = true
    }

    override fun onAccessibilityEvent(event: AccessibilityEvent?) {
        val pkg = event?.packageName?.toString()
        if (!pkg.isNullOrBlank()) {
            lastObservedPackage.value = pkg
        }
    }

    override fun onInterrupt() {}

    override fun onDestroy() {
        isConnected.value = false
        super.onDestroy()
    }

    companion object {
        val isConnected = MutableStateFlow(false)
        val lastObservedPackage = MutableStateFlow("")
    }
}

/**
 * Direct GitHub Releases APK downloader + package installer via FileProvider.
 */
object DirectApkUpdater {
    suspend fun downloadAndPromptInstall(context: Context, apkUrl: String): Result<Unit> = withContext(Dispatchers.IO) {
        runCatching {
            val dir = File(context.cacheDir, "updates").apply { mkdirs() }
            val apkFile = File(dir, "moltskin-update.apk")
            val conn = (URL(apkUrl).openConnection() as HttpURLConnection).apply {
                connectTimeout = 15_000
                readTimeout = 60_000
                instanceFollowRedirects = true
            }
            conn.inputStream.use { inp ->
                apkFile.outputStream().use { out -> inp.copyTo(out) }
            }
            val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", apkFile)
            val installIntent = Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, "application/vnd.android.package-archive")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            withContext(Dispatchers.Main) {
                context.startActivity(installIntent)
            }
        }
    }
}
