import CommonCrypto
import CryptoKit
import Foundation
import Security

public enum FernetError: LocalizedError, Equatable {
    case invalidKey
    case invalidToken
    case hmacMismatch
    case cryptoFailure

    public var errorDescription: String? {
        switch self {
        case .invalidKey: return "Invalid 32-byte URL-safe base64 Fernet key."
        case .invalidToken: return "Malformed Fernet token."
        case .hmacMismatch: return "Fernet token signature verification failed."
        case .cryptoFailure: return "AES-128-CBC encryption or decryption failed."
        }
    }
}

/// 100% compatible with Python `cryptography.fernet.Fernet` & desktop `secret_store.py` (`enc:v1:...`).
/// Token layout: `0x80 || uint64_be(timestamp) || iv(16) || aes128_cbc_pkcs7(ciphertext) || hmac_sha256(32)` encoded as URL-safe Base64.
public enum FernetCipher {
    public static let desktopPrefix = "enc:v1:"

    public static func generateKey() -> String {
        var bytes = [UInt8](repeating: 0, count: 32)
        _ = SecRandomCopyBytes(kSecRandomDefault, bytes.count, &bytes)
        return base64URLEncode(Data(bytes))
    }

    public static func deriveKeyFromPassphrase(_ passphrase: String, salt: Data) throws -> String {
        let passData = Data(passphrase.utf8)
        var derived = [UInt8](repeating: 0, count: 32)
        let status = passData.withUnsafeBytes { passPtr in
            salt.withUnsafeBytes { saltPtr in
                CCKeyDerivationPBKDF(
                    CCPBKDFAlgorithm(kCCPBKDF2),
                    passPtr.baseAddress?.assumingMemoryBound(to: Int8.self),
                    passData.count,
                    saltPtr.baseAddress?.assumingMemoryBound(to: UInt8.self),
                    salt.count,
                    CCPseudoRandomAlgorithm(kCCPRFHmacAlgSHA256),
                    480_000,
                    &derived,
                    32
                )
            }
        }
        guard status == kCCSuccess else { throw FernetError.cryptoFailure }
        return base64URLEncode(Data(derived))
    }

    public static func encrypt(_ plaintext: String, key: String, date: Date = Date(), ivOverride: Data? = nil) throws -> String {
        let keyData = try decodeKey(key)
        let signingKey = keyData.prefix(16)
        let encryptionKey = keyData.suffix(16)

        let iv: Data
        if let ivOverride, ivOverride.count == 16 {
            iv = ivOverride
        } else {
            var randomIV = [UInt8](repeating: 0, count: 16)
            _ = SecRandomCopyBytes(kSecRandomDefault, randomIV.count, &randomIV)
            iv = Data(randomIV)
        }

        let ciphertext = try aes128CBC(operation: CCOperation(kCCEncrypt), input: Data(plaintext.utf8), key: encryptionKey, iv: iv)
        var payload = Data([0x80])
        var ts = UInt64(max(0, Int64(date.timeIntervalSince1970))).bigEndian
        withUnsafeBytes(of: &ts) { payload.append(contentsOf: $0) }
        payload.append(iv)
        payload.append(ciphertext)

        let mac = HMAC<SHA256>.authenticationCode(for: payload, using: SymmetricKey(data: signingKey))
        payload.append(contentsOf: mac)
        return desktopPrefix + base64URLEncode(payload)
    }

    public static func decrypt(_ stored: String, key: String) throws -> String {
        let token = stored.hasPrefix(desktopPrefix)
            ? String(stored.dropFirst(desktopPrefix.count))
            : stored
        let keyData = try decodeKey(key)
        let signingKey = keyData.prefix(16)
        let encryptionKey = keyData.suffix(16)

        guard let raw = base64URLDecode(token),
              raw.count >= 1 + 8 + 16 + 16 + 32,
              raw[raw.startIndex] == 0x80 else {
            throw FernetError.invalidToken
        }

        let signedPart = raw.prefix(raw.count - 32)
        let expectedMAC = raw.suffix(32)
        guard HMAC<SHA256>.isValidAuthenticationCode(expectedMAC, authenticating: signedPart, using: SymmetricKey(data: signingKey)) else {
            throw FernetError.hmacMismatch
        }

        let ivStart = raw.startIndex + 9
        let ivEnd = ivStart + 16
        let iv = raw[ivStart..<ivEnd]
        let ciphertext = raw[ivEnd..<(raw.endIndex - 32)]
        guard ciphertext.count % 16 == 0 else {
            throw FernetError.invalidToken
        }

        let plainData = try aes128CBC(operation: CCOperation(kCCDecrypt), input: Data(ciphertext), key: encryptionKey, iv: Data(iv))
        guard let str = String(data: plainData, encoding: .utf8) else {
            throw FernetError.invalidToken
        }
        return str
    }

    private static func decodeKey(_ key: String) throws -> Data {
        let trimmed = key.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let data = base64URLDecode(trimmed), data.count == 32 else {
            throw FernetError.invalidKey
        }
        return data
    }

    private static func aes128CBC(operation: CCOperation, input: Data, key: Data, iv: Data) throws -> Data {
        let capacity = input.count + kCCBlockSizeAES128
        var output = Data(count: capacity)
        var outLength: size_t = 0

        let status = output.withUnsafeMutableBytes { outPtr in
            input.withUnsafeBytes { inPtr in
                key.withUnsafeBytes { keyPtr in
                    iv.withUnsafeBytes { ivPtr in
                        CCCrypt(
                            operation,
                            CCAlgorithm(kCCAlgorithmAES),
                            CCOptions(kCCOptionPKCS7Padding),
                            keyPtr.baseAddress,
                            kCCKeySizeAES128,
                            ivPtr.baseAddress,
                            inPtr.baseAddress,
                            input.count,
                            outPtr.baseAddress,
                            capacity,
                            &outLength
                        )
                    }
                }
            }
        }
        guard status == kCCSuccess else {
            throw FernetError.cryptoFailure
        }
        output.count = outLength
        return output
    }

    public static func base64URLEncode(_ data: Data) -> String {
        data.base64EncodedString()
            .replacingOccurrences(of: "+", with: "-")
            .replacingOccurrences(of: "/", with: "_")
    }

    public static func base64URLDecode(_ text: String) -> Data? {
        var b64 = text
            .replacingOccurrences(of: "-", with: "+")
            .replacingOccurrences(of: "_", with: "/")
        let rem = b64.count % 4
        if rem > 0 {
            b64.append(String(repeating: "=", count: 4 - rem))
        }
        return Data(base64Encoded: b64)
    }
}

public enum KeychainVaultStore {
    private static let service = "org.moltskin.ios.vault"

    public static func loadOrCreateMasterKey() -> String {
        if let existing = readString(account: "fernet-master-key"), !existing.isEmpty {
            return existing
        }
        let generated = FernetCipher.generateKey()
        saveString(generated, account: "fernet-master-key")
        return generated
    }

    public static func saveString(_ value: String, account: String) {
        let data = Data(value.utf8)
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account,
        ]
        SecItemDelete(query as CFDictionary)
        var addQuery = query
        addQuery[kSecValueData as String] = data
        addQuery[kSecAttrAccessible as String] = kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
        SecItemAdd(addQuery as CFDictionary, nil)
    }

    public static func readString(account: String) -> String? {
        let query: [String: Any] = [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrService as String: service,
            kSecAttrAccount as String: account,
            kSecReturnData as String: true,
            kSecMatchLimit as String: kSecMatchLimitOne,
        ]
        var item: CFTypeRef?
        guard SecItemCopyMatching(query as CFDictionary, &item) == errSecSuccess,
              let data = item as? Data else {
            return nil
        }
        return String(data: data, encoding: .utf8)
    }
}
