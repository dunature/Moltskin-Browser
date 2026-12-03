package org.moltskin.core

import java.net.URI
import java.nio.ByteBuffer
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec
import kotlin.math.pow

data class TotpCode(
    val code: String,
    val remainingSeconds: Int,
)

/**
 * RFC 6238 / RFC 4226 TOTP generator supporting raw Base32 secrets and `otpauth://totp/...` URIs.
 */
object TotpGenerator {
    fun generate(
        secretOrUri: String,
        timestampSeconds: Long = System.currentTimeMillis() / 1000L,
        period: Int = 30,
        digits: Int = 6,
    ): TotpCode? {
        val (rawSecret, resolvedPeriod, resolvedDigits) = parseSecretAndParams(secretOrUri, period, digits)
        val keyBytes = decodeBase32(rawSecret) ?: return null
        if (keyBytes.isEmpty()) return null

        val counter = timestampSeconds / resolvedPeriod
        val counterBytes = ByteBuffer.allocate(8).putLong(counter).array()
        val mac = Mac.getInstance("HmacSHA1")
        mac.init(SecretKeySpec(keyBytes, "HmacSHA1"))
        val hash = mac.doFinal(counterBytes)

        val offset = hash[hash.size - 1].toInt() and 0x0F
        val b0 = (hash[offset].toInt() and 0x7F) shl 24
        val b1 = (hash[offset + 1].toInt() and 0xFF) shl 16
        val b2 = (hash[offset + 2].toInt() and 0xFF) shl 8
        val b3 = hash[offset + 3].toInt() and 0xFF
        val binary = b0 or b1 or b2 or b3

        val mod = 10.0.pow(resolvedDigits).toInt()
        val otp = (binary % mod).toString().padStart(resolvedDigits, '0')
        val remaining = resolvedPeriod - (timestampSeconds % resolvedPeriod).toInt()
        return TotpCode(code = otp, remainingSeconds = remaining)
    }

    private fun parseSecretAndParams(input: String, defaultPeriod: Int, defaultDigits: Int): Triple<String, Int, Int> {
        val trimmed = input.trim()
        if (!trimmed.lowercase().startsWith("otpauth://")) {
            return Triple(trimmed, defaultPeriod, defaultDigits)
        }
        val uri = runCatching { URI(trimmed) }.getOrNull() ?: return Triple(trimmed, defaultPeriod, defaultDigits)
        val params = (uri.rawQuery ?: "")
            .split("&")
            .mapNotNull { pair ->
                val idx = pair.indexOf('=')
                if (idx <= 0) null else pair.substring(0, idx).lowercase() to pair.substring(idx + 1)
            }.toMap()
        val secret = params["secret"] ?: trimmed
        val period = params["period"]?.toIntOrNull()?.coerceIn(10, 120) ?: defaultPeriod
        val digits = params["digits"]?.toIntOrNull()?.coerceIn(6, 8) ?: defaultDigits
        return Triple(secret, period, digits)
    }

    private fun decodeBase32(input: String): ByteArray? {
        val alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
        val clean = input.uppercase().replace("=", "").replace(" ", "").replace("-", "")
        if (clean.isEmpty()) return null
        val out = ArrayList<Byte>(clean.length * 5 / 8)
        var buffer = 0
        var bitsLeft = 0
        for (ch in clean) {
            val val5 = alphabet.indexOf(ch)
            if (val5 < 0) return null
            buffer = (buffer shl 5) or val5
            bitsLeft += 5
            if (bitsLeft >= 8) {
                out.add(((buffer shr (bitsLeft - 8)) and 0xFF).toByte())
                bitsLeft -= 8
            }
        }
        return out.toByteArray()
    }
}
