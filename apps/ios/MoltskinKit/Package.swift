// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "MoltskinKit",
    platforms: [
        .iOS(.v17),
        .macOS(.v14),
    ],
    products: [
        .library(
            name: "MoltskinKit",
            targets: ["MoltskinKit"]
        ),
    ],
    targets: [
        .target(
            name: "MoltskinKit",
            swiftSettings: [.swiftLanguageMode(.v5)]
        ),
        .testTarget(
            name: "MoltskinKitTests",
            dependencies: ["MoltskinKit"],
            swiftSettings: [.swiftLanguageMode(.v5)]
        ),
    ]
)
