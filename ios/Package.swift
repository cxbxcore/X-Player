// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "XPlayerIOS",
    platforms: [
        .iOS(.v16),
        .macOS(.v13)
    ],
    products: [
        .library(name: "XPlayerCore", targets: ["XPlayerCore"])
    ],
    targets: [
        .target(
            name: "XPlayerCore",
            path: "Sources/XPlayerCore"
        ),
        .testTarget(
            name: "XPlayerCoreTests",
            dependencies: ["XPlayerCore"],
            path: "Tests/XPlayerCoreTests"
        )
    ]
)
