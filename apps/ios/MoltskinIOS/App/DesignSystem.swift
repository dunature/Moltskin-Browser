import SwiftUI
import UIKit

/// Unified visual language for Moltskin iOS (adaptive Light / Dark, hairline borders, tactile haptics).
enum MoltskinTheme {
    static let brand = Color(red: 0.145, green: 0.388, blue: 0.922) // Cobalt #2563EB
    static let brandSoft = Color(red: 0.145, green: 0.388, blue: 0.922).opacity(0.11)
    static let teal = Color(red: 0.051, green: 0.580, blue: 0.533)
    static let indigo = Color(red: 0.310, green: 0.275, blue: 0.898)
    static let success = Color(red: 0.086, green: 0.639, blue: 0.290)
    static let warning = Color(red: 0.851, green: 0.467, blue: 0.024)
    static let danger = Color(red: 0.863, green: 0.149, blue: 0.149)

    static let canvas = Color(.systemGroupedBackground)
    static let cardSurface = Color(.secondarySystemGroupedBackground)
    static let subtleFill = Color(.tertiarySystemFill)
    static let hairline = Color.primary.opacity(0.07)

    static func accentColor(for hex: String) -> Color {
        switch hex.uppercased() {
        case "#0D9488": return teal
        case "#7C3AED": return Color(red: 0.486, green: 0.227, blue: 0.929)
        case "#EA580C": return Color(red: 0.918, green: 0.345, blue: 0.047)
        case "#E11D48": return Color(red: 0.882, green: 0.114, blue: 0.282)
        default: return brand
        }
    }
}

enum MoltskinHaptics {
    static func light() {
        UIImpactFeedbackGenerator(style: .light).impactOccurred()
    }
    static func medium() {
        UIImpactFeedbackGenerator(style: .medium).impactOccurred()
    }
    static func success() {
        UINotificationFeedbackGenerator().notificationOccurred(.success)
    }
    static func warning() {
        UINotificationFeedbackGenerator().notificationOccurred(.warning)
    }
}

/// Hairline-bordered, crisp elevated card container.
struct SurfaceCard<Content: View>: View {
    var cornerRadius: CGFloat = 18
    var padding: CGFloat = 14
    @ViewBuilder let content: () -> Content

    var body: some View {
        content()
            .padding(padding)
            .background(MoltskinTheme.cardSurface, in: RoundedRectangle(cornerRadius: cornerRadius, style: .continuous))
            .overlay(
                RoundedRectangle(cornerRadius: cornerRadius, style: .continuous)
                    .strokeBorder(MoltskinTheme.hairline, lineWidth: 0.75)
            )
    }
}

/// Compact pill chip for group/protocol filters.
struct FilterChip: View {
    let title: String
    var count: Int? = nil
    let selected: Bool
    let action: () -> Void

    var body: some View {
        Button {
            MoltskinHaptics.light()
            action()
        } label: {
            HStack(spacing: 5) {
                Text(title)
                    .font(.subheadline.weight(selected ? .semibold : .medium))
                if let count {
                    Text("\(count)")
                        .font(.caption2.weight(.bold).monospacedDigit())
                        .padding(.horizontal, 5)
                        .padding(.vertical, 1)
                        .background(selected ? Color.white.opacity(0.24) : MoltskinTheme.subtleFill, in: Capsule())
                }
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 7)
            .background(selected ? MoltskinTheme.brand : MoltskinTheme.cardSurface, in: Capsule())
            .foregroundStyle(selected ? .white : .primary)
            .overlay(
                Capsule()
                    .strokeBorder(selected ? Color.clear : MoltskinTheme.hairline, lineWidth: 0.75)
            )
        }
        .buttonStyle(.plain)
    }
}

/// 1Password-style 30-second animated circular countdown ring for live TOTP codes.
struct TOTPRingView: View {
    let remainingSeconds: Int
    var period: Int = 30

    private var progress: Double {
        max(0, min(1, Double(remainingSeconds) / Double(max(1, period))))
    }

    private var ringColor: Color {
        if remainingSeconds <= 5 { return MoltskinTheme.danger }
        if remainingSeconds <= 10 { return MoltskinTheme.warning }
        return MoltskinTheme.brand
    }

    var body: some View {
        ZStack {
            Circle()
                .stroke(ringColor.opacity(0.18), lineWidth: 2.5)
            Circle()
                .trim(from: 0, to: progress)
                .stroke(ringColor, style: StrokeStyle(lineWidth: 2.5, lineCap: .round))
                .rotationEffect(.degrees(-90))
                .animation(.linear(duration: 0.9), value: remainingSeconds)
            Text("\(remainingSeconds)")
                .font(.system(size: 10, weight: .bold, design: .rounded).monospacedDigit())
                .foregroundStyle(ringColor)
        }
        .frame(width: 28, height: 28)
    }
}

/// Subtle live pulsing indicator for active sandboxes / connected desktop.
struct StatusDot: View {
    let color: Color
    var size: CGFloat = 7

    var body: some View {
        Circle()
            .fill(color)
            .frame(width: size, height: size)
            .overlay(
                Circle()
                    .stroke(color.opacity(0.28), lineWidth: 3)
            )
    }
}
