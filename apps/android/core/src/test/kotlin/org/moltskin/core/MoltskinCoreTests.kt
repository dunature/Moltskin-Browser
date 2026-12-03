package org.moltskin.core

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertTrue

class MoltskinCoreTests {
    @Test
    fun fernetRoundTripAndTamperRejection() {
        val key = FernetCipher.generateKey()
        val secret = "Moltskin-Android-GitHub#2026"
        val token = FernetCipher.encrypt(secret, key, timestampSeconds = 1_760_000_000L)
        assertEquals(secret, FernetCipher.decrypt(token, key))

        val tampered = token.dropLast(2) + if (token.endsWith("AA")) "BB" else "AA"
        assertFailsWith<Exception> {
            FernetCipher.decrypt(tampered, key)
        }
    }

    @Test
    fun totpRfc6238StandardVectorAndOtpAuth() {
        // RFC 6238 SHA1 test secret "12345678901234567890" -> Base32 GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ
        val otp = TotpGenerator.generate("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ", timestampSeconds = 59L, period = 30, digits = 8)
        assertNotNull(otp)
        assertEquals("94287082", otp.code)

        val uriOtp = TotpGenerator.generate(
            "otpauth://totp/Moltskin:test@example.com?secret=GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ&digits=6&period=30",
            timestampSeconds = 59L,
        )
        assertNotNull(uriOtp)
        assertEquals(6, uriOtp.code.length)
        assertEquals(1, uriOtp.remainingSeconds)
    }

    @Test
    fun smartProxyParserVendorFormats() {
        val decodo = SmartProxyParser.parseBatch(
            """curl -U "user-region-us-ip-48.45.79.140:P@ss123" -x "isp.decodo.com:10001""""
        )
        assertEquals(1, decodo.size)
        assertEquals("isp.decodo.com", decodo[0].host)
        assertEquals(10001, decodo[0].port)
        assertEquals("US", decodo[0].countryCode)
        assertEquals("48.45.79.140", decodo[0].exitIP)

        val multi = SmartProxyParser.parseBatch(
            """
            socks5://jpuser:jppass@proxy.jp.example:1080
            de.proxy.example:8080:user-country-de:p@ss:extra
            [2001:db8::1]:9050
            """.trimIndent()
        )
        assertEquals(3, multi.size)
        assertEquals(ProxyScheme.SOCKS5, multi[0].scheme)
        assertEquals("DE", multi[1].countryCode)
        assertEquals("p@ss:extra", multi[1].password)
        assertEquals("2001:db8::1", multi[2].host)
        assertEquals(9050, multi[2].port)
    }

    @Test
    fun fingerprintHardeningAndPairingParser() {
        val ua = FingerprintHardening.genuineMobileChromeUserAgent()
        assertFalse(ua.contains("; wv)"))
        assertTrue(ua.contains("Chrome/"))

        val ws = WorkspaceProfile(name = "US Test", preferredLanguage = "en-US", webrtcPolicy = WebRTCLeakPolicy.PROXY_ONLY)
        val script = FingerprintHardening.buildDocumentStartScript(ws)
        assertTrue(script.contains("navigator, 'webdriver'"))
        assertTrue(script.contains("iceTransportPolicy = 'relay'"))

        val pair = DesktopCompanionClient.parsePairingPayload("moltskin://pair?url=http%3A%2F%2F192.168.1.9%3A8765&token=abc123")
        assertNotNull(pair)
        assertEquals("http://192.168.1.9:8765", pair.serverURL)
        assertEquals("abc123", pair.token)

        assertEquals(20, AppLanguage.entries.size)
        assertTrue(AppLanguage.AR.isRTL)
        assertTrue(AppLanguage.FA.isRTL)
        assertFalse(AppLanguage.ZH_CN.isRTL)
        for (lang in AppLanguage.entries) {
            for (key in L10nKey.entries) {
                assertTrue(LocalizationCatalog.tr(key, lang).isNotBlank())
            }
        }
    }
}
