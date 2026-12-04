package org.moltskin.android

import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.moltskin.core.WorkspaceProfile
import java.io.File

data class CppChromiumEngineStatus(
    val installedPackage: String? = null,
    val installedVersion: String? = null,
    val bundledAssetName: String? = null,
) {
    val isInstalled: Boolean get() = !installedPackage.isNullOrBlank()
    val hasBundledAsset: Boolean get() = !bundledAssetName.isNullOrBlank()
}

/**
 * Dual-Engine bridge for the self-compiled 42-patch Moltskin Android Chromium (arm64-v8a) APK.
 * - Detects installed `org.moltskin.chromium` / `org.chromium.chrome` packages via `QUERY_ALL_PACKAGES`.
 * - Detects staged engine APKs under `assets/engines/` (produced by `chromium/build_android.py --stage-into-app`)
 *   and offers 1-tap extraction + FileProvider installation.
 * - Launches workspaces into the 42-patch C++ Chromium engine with workspace URL & local proxy bridge context.
 */
object ChromiumEngineManager {
    private val candidatePackages = listOf(
        "org.moltskin.chromium",
        "org.chromium.chrome",
        "org.chromium.content_shell_apk",
    )

    fun detectStatus(context: Context): CppChromiumEngineStatus {
        val pm = context.packageManager
        var foundPkg: String? = null
        var foundVer: String? = null
        for (pkg in candidatePackages) {
            val info = runCatching { pm.getPackageInfo(pkg, 0) }.getOrNull()
            if (info != null) {
                foundPkg = pkg
                foundVer = info.versionName ?: "158.0.8127.88"
                break
            }
        }
        val assetApk = runCatching {
            context.assets.list("engines")?.firstOrNull { it.endsWith(".apk", ignoreCase = true) }
        }.getOrNull()
        return CppChromiumEngineStatus(
            installedPackage = foundPkg,
            installedVersion = foundVer,
            bundledAssetName = assetApk,
        )
    }

    suspend fun installBundledEngineApk(context: Context, assetName: String): Result<Unit> = withContext(Dispatchers.IO) {
        runCatching {
            val dir = File(context.cacheDir, "updates").apply { mkdirs() }
            val outApk = File(dir, assetName)
            context.assets.open("engines/$assetName").use { inp ->
                outApk.outputStream().use { out -> inp.copyTo(out) }
            }
            val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", outApk)
            val intent = Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, "application/vnd.android.package-archive")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            withContext(Dispatchers.Main) {
                context.startActivity(intent)
            }
        }
    }

    fun launchWorkspaceInCppEngine(
        context: Context,
        packageName: String,
        workspace: WorkspaceProfile,
        localProxyPort: Int?,
    ): Boolean {
        val startUrl = workspace.tabs.firstOrNull()?.urlString
            ?.takeIf { !it.startsWith("moltskin://") }
            ?: "https://example.com"
        val intent = Intent(Intent.ACTION_VIEW, Uri.parse(startUrl)).apply {
            setPackage(packageName)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            putExtra("moltskin_workspace_id", workspace.profileStoreKey)
            putExtra("moltskin_accept_language", workspace.preferredLanguage)
            if (localProxyPort != null && localProxyPort > 0) {
                putExtra("moltskin_proxy_url", "http://127.0.0.1:$localProxyPort")
            }
        }
        return runCatching {
            context.startActivity(intent)
            true
        }.getOrDefault(false)
    }
}
