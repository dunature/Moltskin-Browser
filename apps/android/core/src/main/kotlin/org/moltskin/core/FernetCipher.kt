package org.moltskin.core

import java.nio.ByteBuffer
import java.security.MessageDigest
import java.security.SecureRandom
import java.util.Base64
import javax.crypto.Cipher
import javax.crypto.Mac
import javax.crypto.spec.IvParameterSpec
import javax.crypto.spec.SecretKeySpec

/**
 * 100% Desktop & iOS compatible Fernet symmetric encryption:
 * Token layout = 0x80 || 8-byte big-endian timestamp || 16-byte IV || AES-128-CBC(PKCS5) || 32-byte HMAC-SHA256.
 * Matches desktop `moltskin/services/core/secret_store.py` and iOS `FernetCrypto.swift`.
 */
object FernetCipher {
    private val rng = SecureRandom()

    fun generateKey(): String {
        val raw = ByteArray(32)
        rng.nextBytes(raw)
        return Base64.getUrlEncoder().encodeToString(raw)
    }

    fun encrypt(plaintext: String, key: String, timestampSeconds: Long = System.currentTimeMillis() / 1000L): String {
        val keyBytes = decodeKey(key)
        val signingKey = keyBytes.copyOfRange(0, 16)
        val encKey = keyBytes.copyOfRange(16, 32)

        val iv = ByteArray(16)
        rng.nextBytes(iv)

        val cipher = Cipher.getInstance("AES/CBC/PKCS5Padding")
        cipher.init(Cipher.ENCRYPT_MODE, SecretKeySpec(encKey, "AES"), IvParameterSpec(iv))
        val ciphertext = cipher.doFinal(plaintext.toByteArray(Charsets.UTF_8))

        val payload = ByteBuffer.allocate(1 + 8 + 16 + ciphertext.size)
            .put(0x80.toByte())
            .putLong(timestampSeconds)
            .put(iv)
            .put(ciphertext)
            .array()

        val hmac = computeHmac(signingKey, payload)
        val full = ByteArray(payload.size + hmac.size)
        System.arraycopy(payload, 0, full, 0, payload.size)
        System.arraycopy(hmac, 0, full, payload.size, hmac.size)
        return Base64.getUrlEncoder().encodeToString(full)
    }

    fun decrypt(token: String, key: String): String {
        val keyBytes = decodeKey(key)
        val signingKey = keyBytes.copyOfRange(0, 16)
        val encKey = keyBytes.copyOfRange(16, 32)

        val raw = try {
            Base64.getUrlDecoder().decode(padBase64(token.trim()))
        } catch (e: IllegalArgumentException) {
            throw IllegalArgumentException("Invalid Fernet token encoding", e)
        }
        if (raw.size < 1 + 8 + 16 + 16 + 32) {
            throw IllegalArgumentException("Fernet token too short")
        }
        if (raw[0] != 0x80.toByte()) {
            throw IllegalArgumentException("Unsupported Fernet version")
        }

        val payload = raw.copyOfRange(0, raw.size - 32)
        val givenHmac = raw.copyOfRange(raw.size - 32, raw.size)
        val expectedHmac = computeHmac(signingKey, payload)
        if (!MessageDigest.isEqual(givenHmac, expectedHmac)) {
            throw SecurityException("Fernet HMAC verification failed")
        }

        val iv = payload.copyOfRange(9, 25)
        val ciphertext = payload.copyOfRange(25, payload.size)
        val cipher = Cipher.getInstance("AES/CBC/PKCS5Padding")
        cipher.init(Cipher.DECRYPT_MODE, SecretKeySpec(encKey, "AES"), IvParameterSpec(iv))
        return String(cipher.doFinal(ciphertext), Charsets.UTF_8)
    }

    private fun decodeKey(key: String): ByteArray {
        val raw = Base64.getUrlDecoder().decode(padBase64(key.trim()))
        require(raw.size == 32) { "Fernet key must decode to 32 bytes" }
        return raw
    }

    private fun padBase64(input: String): String {
        val rem = input.length % 4
        return if (rem == 0) input else input + "=".repeat(4 - rem)
    }

    private fun computeHmac(signingKey: ByteArray, data: ByteArray): ByteArray {
        val mac = Mac.getInstance("HmacSHA256")
        mac.init(SecretKeySpec(signingKey, "HmacSHA256"))
        return mac.doFinal(data)
    }
}
