import Foundation
import XCTest
@testable import MoltskinKit

final class MoltskinKitTests: XCTestCase {
    func testSmartProxyParserDecodoCurlAndVendorFormats() throws {
        let curlSnippet = """
        美国住宅
        curl -U "user-region-us-ip-48.45.79.140:Pass_2026!" -x "isp.decodo.com:10001" "https://ip.decodo.com/json"
        """
        let parsedCurl = try SmartProxyParser.parseSingle(curlSnippet)
        XCTAssertEqual(parsedCurl.scheme, .http)
        XCTAssertEqual(parsedCurl.host, "isp.decodo.com")
        XCTAssertEqual(parsedCurl.port, 10001)
        XCTAssertEqual(parsedCurl.username, "user-region-us-ip-48.45.79.140")
        XCTAssertEqual(parsedCurl.password, "Pass_2026!")
        XCTAssertEqual(parsedCurl.countryCode, "US")
        XCTAssertEqual(parsedCurl.exitIP, "48.45.79.140")
        XCTAssertEqual(parsedCurl.timezone, "America/New_York")
        XCTAssertTrue(parsedCurl.name.contains("48.45.79.140"))

        let bulk = try SmartProxyParser.parseBulk("""
        socks5://alice:s3cr3t@198.51.100.12:1080
        gate.oxylabs.io:7777:customer-cc-jp:p@ss:colon
        [2001:db8::1]:8080:v6user:v6pass
        """)
        XCTAssertEqual(bulk.count, 3)
        XCTAssertEqual(bulk[0].scheme, .socks5)
        XCTAssertEqual(bulk[0].host, "198.51.100.12")
        XCTAssertEqual(bulk[0].port, 1080)
        XCTAssertEqual(bulk[0].username, "alice")
        XCTAssertEqual(bulk[1].countryCode, "JP")
        XCTAssertEqual(bulk[1].password, "p@ss:colon")
        XCTAssertEqual(bulk[2].host, "2001:db8::1")
        XCTAssertEqual(bulk[2].port, 8080)
    }

    func testFernetDesktopCompatibleRoundTripAndTamperRejection() throws {
        let key = FernetCipher.generateKey()
        let secret = "Moltskin-Desktop-Sync-2026 🔐"
        let encrypted = try FernetCipher.encrypt(secret, key: key)
        XCTAssertTrue(encrypted.hasPrefix("enc:v1:gAAAAA"))
        let decrypted = try FernetCipher.decrypt(encrypted, key: key)
        XCTAssertEqual(decrypted, secret)

        // Flip last byte to verify HMAC-SHA256 tamper rejection
        var tampered = encrypted
        tampered.removeLast()
        tampered.append(encrypted.last == "A" ? "B" : "A")
        XCTAssertThrowsError(try FernetCipher.decrypt(tampered, key: key))
    }

    func testTOTPRFC6238AndOtpAuthURI() {
        // RFC 6238 ASCII "12345678901234567890" -> Base32 "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
        // At Unix timestamp 59 -> SHA1 6-digit TOTP = "287082"
        let uri = "otpauth://totp/Moltskin:alice@example.com?secret=GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ&issuer=Moltskin"
        let res = TOTPGenerator.generate(secretOrURI: uri, at: Date(timeIntervalSince1970: 59))
        XCTAssertNotNil(res)
        XCTAssertEqual(res?.code, "287082")
        XCTAssertEqual(res?.remainingSeconds, 1)
    }

    func testSafariIdentityAndWebRTCGuard() {
        let ua = SafariIdentityBuilder.genuineMobileSafariUserAgent(
            osVersion: OperatingSystemVersion(majorVersion: 18, minorVersion: 2, patchVersion: 0)
        )
        XCTAssertTrue(ua.contains("CPU iPhone OS 18_2 like Mac OS X"))
        XCTAssertTrue(ua.contains("Version/18.2 Mobile/15E148 Safari/604.1"))
        XCTAssertEqual(SafariIdentityBuilder.acceptLanguageHeader(for: "ja-JP"), "ja-JP,ja;q=0.9")
        XCTAssertNil(SafariIdentityBuilder.webrtcLeakGuardScript(policy: .standard))
        XCTAssertTrue(SafariIdentityBuilder.webrtcLeakGuardScript(policy: .proxyOnly)?.contains("relay") == true)
    }

    func testDesktopPairingParserAnd20LanguageCatalogCompleteness() {
        let pair = DesktopCompanionClient.parsePairingPayload(
            "moltskin://pair?url=http%3A%2F%2F192.168.1.88%3A8765&token=tok_live_99"
        )
        XCTAssertEqual(pair?.serverURL, "http://192.168.1.88:8765")
        XCTAssertEqual(pair?.token, "tok_live_99")

        XCTAssertEqual(AppLanguage.allCases.count, 20)
        XCTAssertTrue(AppLanguage.ar.isRTL)
        XCTAssertTrue(AppLanguage.fa.isRTL)
        XCTAssertFalse(AppLanguage.en.isRTL)

        for lang in AppLanguage.allCases {
            for key in L10nKey.allCases {
                let translated = LocalizationCatalog.tr(key, lang: lang)
                XCTAssertFalse(translated.isEmpty, "Missing \(key) for \(lang)")
                XCTAssertNotEqual(translated, key.rawValue, "Untranslated fallback for \(key) in \(lang)")
            }
        }
    }
}
