package org.moltskin.core

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.BufferedInputStream
import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.io.OutputStream
import java.net.InetAddress
import java.net.InetSocketAddress
import java.net.ServerSocket
import java.net.Socket
import java.util.Base64
import java.util.concurrent.Executors
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicReference

data class ProxyProbeResult(
    val exitIP: String,
    val countryCode: String?,
    val latencyMs: Int,
)

/**
 * Pure-Kotlin local HTTP/CONNECT bridge bound on `127.0.0.1:<ephemeralPort>` that tunnels
 * Android WebView traffic cleanly through authenticated HTTP/HTTPS or SOCKS5 (RFC 1928/1929)
 * upstream residential proxies without requiring root or fighting system VPN slots.
 */
class LocalProxyBridgeServer {
    private val running = AtomicBoolean(false)
    private val upstreamRef = AtomicReference<ProxyConfigItem?>(null)
    private val executor = Executors.newCachedThreadPool()
    private var serverSocket: ServerSocket? = null

    val localPort: Int
        get() = serverSocket?.localPort ?: 0

    fun startIfNeeded(): Int {
        if (running.compareAndSet(false, true)) {
            val ss = ServerSocket(0, 64, InetAddress.getByName("127.0.0.1"))
            serverSocket = ss
            executor.submit { acceptLoop(ss) }
        }
        return localPort
    }

    fun setUpstream(proxy: ProxyConfigItem?) {
        upstreamRef.set(proxy)
    }

    fun stop() {
        running.set(false)
        runCatching { serverSocket?.close() }
        serverSocket = null
    }

    private fun acceptLoop(ss: ServerSocket) {
        while (running.get() && !ss.isClosed) {
            val client = runCatching { ss.accept() }.getOrNull() ?: break
            executor.submit { handleClient(client) }
        }
    }

    private fun handleClient(client: Socket) {
        client.use { c ->
            c.soTimeout = 30_000
            val input = BufferedInputStream(c.getInputStream())
            val output = c.getOutputStream()
            val headerBlock = readHttpHeaderBlock(input) ?: return
            val lines = headerBlock.split("\r\n")
            val requestLine = lines.firstOrNull() ?: return
            val parts = requestLine.split(" ")
            if (parts.size < 3) return
            val method = parts[0].uppercase()
            val target = parts[1]

            val upstream = upstreamRef.get()
            if (upstream == null) {
                output.write("HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n".toByteArray())
                output.flush()
                return
            }

            if (method == "CONNECT") {
                val hostPort = target.split(":")
                val destHost = hostPort[0]
                val destPort = hostPort.getOrNull(1)?.toIntOrNull() ?: 443
                val remote = runCatching { openTunnelThroughUpstream(upstream, destHost, destPort) }.getOrNull()
                if (remote == null) {
                    output.write("HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n".toByteArray())
                    output.flush()
                    return
                }
                remote.use { r ->
                    output.write("HTTP/1.1 200 Connection Established\r\n\r\n".toByteArray())
                    output.flush()
                    relayBidirectional(input, output, r.getInputStream(), r.getOutputStream())
                }
            } else {
                // Plain HTTP request forwarding
                val uriHostPort = extractHostPortFromHttp(target, lines)
                val remote = runCatching {
                    openTunnelThroughUpstream(upstream, uriHostPort.first, uriHostPort.second)
                }.getOrNull()
                if (remote == null) {
                    output.write("HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\n\r\n".toByteArray())
                    output.flush()
                    return
                }
                remote.use { r ->
                    val rOut = r.getOutputStream()
                    rOut.write(headerBlock.toByteArray(Charsets.ISO_8859_1))
                    rOut.flush()
                    relayBidirectional(input, output, r.getInputStream(), rOut)
                }
            }
        }
    }

    private fun extractHostPortFromHttp(target: String, lines: List<String>): Pair<String, Int> {
        val hostHeader = lines.firstOrNull { it.startsWith("Host:", ignoreCase = true) }
            ?.substringAfter(":")?.trim()
        val raw = hostHeader ?: target.substringAfter("://").substringBefore("/")
        val colon = raw.lastIndexOf(':')
        return if (colon > 0 && !raw.endsWith("]")) {
            raw.substring(0, colon) to (raw.substring(colon + 1).toIntOrNull() ?: 80)
        } else {
            raw to 80
        }
    }

    private fun relayBidirectional(cIn: InputStream, cOut: OutputStream, rIn: InputStream, rOut: OutputStream) {
        val t = executor.submit {
            runCatching { copyStream(cIn, rOut) }
        }
        runCatching { copyStream(rIn, cOut) }
        t.cancel(true)
    }

    private fun copyStream(src: InputStream, dst: OutputStream) {
        val buf = ByteArray(16 * 1024)
        while (true) {
            val n = src.read(buf)
            if (n <= 0) break
            dst.write(buf, 0, n)
            dst.flush()
        }
    }

    companion object {
        fun openTunnelThroughUpstream(upstream: ProxyConfigItem, destHost: String, destPort: Int, timeoutMs: Int = 10_000): Socket {
            val sock = Socket()
            sock.connect(InetSocketAddress(upstream.host, upstream.port), timeoutMs)
            sock.soTimeout = timeoutMs
            try {
                when (upstream.scheme) {
                    ProxyScheme.SOCKS5 -> performSocks5Handshake(sock, upstream, destHost, destPort)
                    ProxyScheme.HTTP, ProxyScheme.HTTPS -> performHttpConnectHandshake(sock, upstream, destHost, destPort)
                }
                return sock
            } catch (e: Exception) {
                runCatching { sock.close() }
                throw e
            }
        }

        private fun performHttpConnectHandshake(sock: Socket, upstream: ProxyConfigItem, destHost: String, destPort: Int) {
            val sb = StringBuilder()
            sb.append("CONNECT ").append(destHost).append(":").append(destPort).append(" HTTP/1.1\r\n")
            sb.append("Host: ").append(destHost).append(":").append(destPort).append("\r\n")
            if (!upstream.username.isNullOrEmpty()) {
                val creds = "${upstream.username}:${upstream.password ?: ""}"
                val b64 = Base64.getEncoder().encodeToString(creds.toByteArray(Charsets.UTF_8))
                sb.append("Proxy-Authorization: Basic ").append(b64).append("\r\n")
            }
            sb.append("Proxy-Connection: Keep-Alive\r\n\r\n")
            val out = sock.getOutputStream()
            out.write(sb.toString().toByteArray(Charsets.ISO_8859_1))
            out.flush()

            val resp = readHttpHeaderBlock(sock.getInputStream())
                ?: throw IllegalStateException("Empty CONNECT response from proxy")
            val statusLine = resp.lineSequence().firstOrNull() ?: ""
            if (!statusLine.contains(" 200")) {
                throw IllegalStateException("Upstream proxy rejected CONNECT: $statusLine")
            }
        }

        private fun performSocks5Handshake(sock: Socket, upstream: ProxyConfigItem, destHost: String, destPort: Int) {
            val out = sock.getOutputStream()
            val inp = sock.getInputStream()
            val hasAuth = !upstream.username.isNullOrEmpty()
            if (hasAuth) {
                out.write(byteArrayOf(0x05, 0x02, 0x00, 0x02))
            } else {
                out.write(byteArrayOf(0x05, 0x01, 0x00))
            }
            out.flush()

            val greet = readExact(inp, 2)
            require(greet[0] == 0x05.toByte()) { "Invalid SOCKS5 version" }
            val chosen = greet[1].toInt() and 0xFF
            if (chosen == 0x02) {
                val u = (upstream.username ?: "").toByteArray(Charsets.UTF_8)
                val p = (upstream.password ?: "").toByteArray(Charsets.UTF_8)
                val auth = ByteArray(3 + u.size + p.size)
                auth[0] = 0x01
                auth[1] = u.size.toByte()
                System.arraycopy(u, 0, auth, 2, u.size)
                auth[2 + u.size] = p.size.toByte()
                System.arraycopy(p, 0, auth, 3 + u.size, p.size)
                out.write(auth)
                out.flush()
                val authResp = readExact(inp, 2)
                require(authResp[1] == 0x00.toByte()) { "SOCKS5 username/password rejected" }
            } else if (chosen != 0x00) {
                throw IllegalStateException("SOCKS5 proxy refused auth method ($chosen)")
            }

            val hostBytes = destHost.toByteArray(Charsets.UTF_8)
            val req = ByteArray(7 + hostBytes.size)
            req[0] = 0x05
            req[1] = 0x01 // CONNECT
            req[2] = 0x00
            req[3] = 0x03 // DOMAINNAME
            req[4] = hostBytes.size.toByte()
            System.arraycopy(hostBytes, 0, req, 5, hostBytes.size)
            req[5 + hostBytes.size] = ((destPort shr 8) and 0xFF).toByte()
            req[6 + hostBytes.size] = (destPort and 0xFF).toByte()
            out.write(req)
            out.flush()

            val head = readExact(inp, 4)
            require(head[1] == 0x00.toByte()) { "SOCKS5 CONNECT failed (code=${head[1]})" }
            when (head[3].toInt() and 0xFF) {
                0x01 -> readExact(inp, 4 + 2)
                0x03 -> {
                    val len = readExact(inp, 1)[0].toInt() and 0xFF
                    readExact(inp, len + 2)
                }
                0x04 -> readExact(inp, 16 + 2)
            }
        }

        private fun readExact(inp: InputStream, count: Int): ByteArray {
            val out = ByteArray(count)
            var off = 0
            while (off < count) {
                val n = inp.read(out, off, count - off)
                if (n < 0) throw IllegalStateException("Unexpected EOF during proxy handshake")
                off += n
            }
            return out
        }

        private fun readHttpHeaderBlock(inp: InputStream): String? {
            val baos = ByteArrayOutputStream()
            var state = 0
            while (baos.size() < 32 * 1024) {
                val b = inp.read()
                if (b < 0) return if (baos.size() == 0) null else baos.toString("ISO-8859-1")
                baos.write(b)
                state = when {
                    state == 0 && b == '\r'.code -> 1
                    state == 1 && b == '\n'.code -> 2
                    state == 2 && b == '\r'.code -> 3
                    state == 3 && b == '\n'.code -> return baos.toString("ISO-8859-1")
                    b == '\r'.code -> 1
                    else -> 0
                }
            }
            return baos.toString("ISO-8859-1")
        }

        /**
         * Pre-Launch Fail-Closed Exit-IP Gate: connects strictly through the workspace's proxy
         * to verify exit IP and latency before opening any browser container.
         */
        suspend fun verifyExitIP(proxy: ProxyConfigItem): ProxyProbeResult = withContext(Dispatchers.IO) {
            val start = System.currentTimeMillis()
            openTunnelThroughUpstream(proxy, "checkip.amazonaws.com", 80, timeoutMs = 8_000).use { sock ->
                val out = sock.getOutputStream()
                out.write("GET / HTTP/1.1\r\nHost: checkip.amazonaws.com\r\nConnection: close\r\n\r\n".toByteArray())
                out.flush()
                val raw = sock.getInputStream().readBytes().toString(Charsets.UTF_8)
                val body = raw.substringAfter("\r\n\r\n", "").trim()
                val ip = body.lineSequence().firstOrNull()?.trim().orEmpty()
                if (ip.isEmpty()) throw IllegalStateException("Empty Exit-IP response")
                val elapsed = (System.currentTimeMillis() - start).toInt().coerceAtLeast(1)
                ProxyProbeResult(exitIP = ip, countryCode = proxy.countryCode, latencyMs = elapsed)
            }
        }
    }
}
