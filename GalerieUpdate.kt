// Galerie Imad - local updates, 2026-12-21
package com.librestatic.lightforge

import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.FileProvider
import kotlinx.coroutines.*
import java.io.File

import java.net.URL
import javax.net.ssl.HttpsURLConnection
import java.security.MessageDigest
import org.json.JSONObject



private suspend fun <T> fetch(feed: String, name: String, read: suspend (java.io.InputStream) -> T): T {
    var url = URL(feed + name)
    repeat(6) {
        require(url.protocol == "https" && url.port in listOf(-1,443) &&
            url.userInfo == null && url.host in setOf("github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"))
        val c = url.openConnection() as HttpsURLConnection
        try {
            c.connectTimeout = 15000
            c.readTimeout = 45000
            c.instanceFollowRedirects = false
            c.useCaches = false
            when (c.responseCode) {
                200 -> return c.inputStream.use { read(it) }
                301, 302, 303, 307, 308 -> url = URL(url, checkNotNull(c.getHeaderField("Location")))
                else -> error("HTTP " + c.responseCode)
            }
        } finally { c.disconnect() }
    }
    error("Redirections trop nombreuses")
}

@Suppress("DEPRECATION")
private suspend fun getUpdate(ctx: Context, progress: suspend (String) -> Unit): File? {
    val pm = ctx.packageManager
    val flags = PackageManager.GET_SIGNING_CERTIFICATES
    val old = pm.getPackageInfo(ctx.packageName, flags)
    val feed = "https://github.com/madman93120-rgb/Galerie-Android/releases/latest/download/"
    val info = fetch(feed, "latest.json") { input ->
        val bytes = java.io.ByteArrayOutputStream()
        val block = ByteArray(2048)
        while (true) {
            val n = input.read(block)
            if (n < 0) break
            check(bytes.size() + n <= 16384)
            bytes.write(block, 0, n)
        }
        JSONObject(bytes.toString("UTF-8"))
    }
    check(info.getString("package") == ctx.packageName)
    val code = info.getLong("versionCode")
    if (code <= old.longVersionCode) return null
    val size = info.getLong("size")
    check(size in 1L..536870912L)
    val dir = File(ctx.cacheDir, "updates").apply { mkdirs() }
    dir.listFiles()?.filter { it.lastModified() < System.currentTimeMillis() - 86400000L }?.forEach { it.delete() }
    val apk = File.createTempFile("galerie-", ".apk", dir)
    try {
        val hash = MessageDigest.getInstance("SHA-256")
        val job = currentCoroutineContext()
        progress("Téléchargement…")
        fetch(feed, "GalerieImad-" + code + ".apk") { input ->
            apk.outputStream().use { out ->
                val buffer = ByteArray(65536)
                var total = 0L
                var previous = -1L
                val started = android.os.SystemClock.elapsedRealtime()
                while (true) {
                    job.ensureActive()
                    val n = input.read(buffer)
                    if (n < 0) break
                    total += n
                    check(total <= size)
                    hash.update(buffer, 0, n)
                    out.write(buffer, 0, n)
                    val percent = total * 100 / size
                    if (percent != previous) {
                        previous = percent
                        val elapsed = (android.os.SystemClock.elapsedRealtime() - started).coerceAtLeast(1L)
                        val speed = if (elapsed < 500L) "" else
                            String.format(java.util.Locale.FRANCE, " · %.1f Mo/s", total / (elapsed * 1000.0))
                        progress("GitHub · " + percent + " %" + speed)
                    }
                }
                check(total == size)
            }
        }
        progress("Vérification de la signature…")
        val digest = hash.digest().joinToString("") { "%02x".format(it) }
        require(digest.equals(info.getString("sha256"), true)) { "Téléchargement endommagé." }
        val next = requireNotNull(pm.getPackageArchiveInfo(apk.absolutePath, flags)) { "APK illisible." }
        require(next.packageName == ctx.packageName && next.longVersionCode == code) { "Version incorrecte." }
        val signers = old.signingInfo?.apkContentsSigners?.toSet().orEmpty()
        require(signers.isNotEmpty() && signers == next.signingInfo?.apkContentsSigners?.toSet()) { "Signature différente. Mise à jour refusée." }
        return apk
    } catch (e: Exception) {
        apk.delete()
        throw e
    }
}

@Composable
internal fun GalerieUpdateButton() {
    val ctx = LocalContext.current
    val scope = rememberCoroutineScope()
    var busy by remember { mutableStateOf(false) }
    var message by remember { mutableStateOf("") }
    var pending by remember { mutableStateOf<File?>(null) }
    fun install(file: File) {
        try {
            val data = FileProvider.getUriForFile(ctx, ctx.packageName + ".fileprovider", file)
            ctx.startActivity(Intent(Intent.ACTION_VIEW).setDataAndType(data, "application/vnd.android.package-archive")
                .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION))
            message = "Confirme la mise à jour dans Android."
        } catch (_: Exception) { message = "Impossible de lancer le programme d’installation Android." }
    }
    val permission = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) {
        val file = pending
        pending = null
        if (file != null && ctx.packageManager.canRequestPackageInstalls()) install(file)
        else message = "Installation non autorisée. Réessaie pour accorder l’autorisation."
    }
    Button(enabled = !busy && pending == null, onClick = {
        busy = true
        message = "Recherche sur GitHub…"
        scope.launch {
            try {
                val file = withContext(Dispatchers.IO) {
                    getUpdate(ctx.applicationContext) { status -> withContext(Dispatchers.Main) { message = status } }
                }
                if (file == null) message = "Galerie Imad est à jour sur GitHub."
                else if (ctx.packageManager.canRequestPackageInstalls()) install(file)
                else {
                    pending = file
                    message = "Autorise Galerie Imad à installer ses mises à jour."
                    permission.launch(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + ctx.packageName)))
                }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                pending = null
                message = if (e is IllegalArgumentException) e.message.orEmpty()
                    else "Mise à jour indisponible. Vérifie ta connexion Internet ou réessaie plus tard."
            } finally { busy = false }
        }
    }) { Text("Rechercher une mise à jour") }
    if (busy) LinearProgressIndicator()
    if (message.isNotBlank()) Text(message)
}


