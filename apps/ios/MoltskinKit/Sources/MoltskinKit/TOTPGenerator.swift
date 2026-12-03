import CryptoKit
import Foundation

public enum TOTPGenerator {
    /// Generates a live RFC 6238 6-digit TOTP code and remaining validity seconds from a Base32 secret or `otpauth://` URI.
    public static func generate(secretOrURI: String, at date: Date = Date(), digits: Int = 6, period: Int = 30) -> (code: String, remainingSeconds: Int)? {
        let cleanSecret = extractBase32Secret(from: secretOrURI)
        guard let keyData = base32Decode(cleanSecret), !keyData.isEmpty else {
            return nil
        }
        let unixSeconds = max(0, Int64(date.timeIntervalSince1970))
        let counter = UInt64(unixSeconds / Int64(period))
        let remaining = period - Int(unixSeconds % Int64(period))

        var bigCounter = counter.bigEndian
        let counterData = withUnsafeBytes(of: &bigCounter) { Data($0) }
        let hmac = Array(HMAC<Insecure.SHA1>.authenticationCode(for: counterData, using: SymmetricKey(data: keyData)))
        let offset = Int(hmac[hmac.count - 1] & 0x0f)
        let b0 = UInt32(hmac[offset] & 0x7f) << 24
        let b1 = UInt32(hmac[offset + 1]) << 16
        let b2 = UInt32(hmac[offset + 2]) << 8
        let b3 = UInt32(hmac[offset + 3])
        let truncated = b0 | b1 | b2 | b3

        var modulus: UInt32 = 1
        for _ in 0..<digits { modulus *= 10 }
        let numeric = truncated % modulus
        let formatted = String(format: "%0*u", digits, numeric)
        return (formatted, remaining)
    }

    public static func extractBase32Secret(from raw: String) -> String {
        let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        if trimmed.lowercased().hasPrefix("otpauth://"),
           let components = URLComponents(string: trimmed),
           let secret = components.queryItems?.first(where: { $0.name.lowercased() == "secret" })?.value {
            return secret
        }
        return trimmed
    }

    public static func base32Decode(_ input: String) -> Data? {
        let alphabet = Array("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567")
        var lookup: [Character: UInt8] = [:]
        for (idx, ch) in alphabet.enumerated() {
            lookup[ch] = UInt8(idx)
        }

        let cleaned = input
            .uppercased()
            .filter { !$0.isWhitespace && $0 != "-" && $0 != "=" }
        guard !cleaned.isEmpty else { return nil }

        var buffer: UInt32 = 0
        var bitsLeft = 0
        var out = Data()

        for ch in cleaned {
            guard let val = lookup[ch] else { return nil }
            buffer = (buffer << 5) | UInt32(val)
            bitsLeft += 5
            if bitsLeft >= 8 {
                bitsLeft -= 8
                out.append(UInt8((buffer >> bitsLeft) & 0xff))
            }
        }
        return out
    }
}
