import SwiftUI

/// Colores del tema oscuro. Equivalente a las constantes X* del port Android.
public enum XTheme {
    public static let bg = Color(hex: 0x0A0A0F)
    public static let panel = Color(hex: 0x12121A)
    public static let border = Color(hex: 0x22222C)
    public static let text = Color(hex: 0xECECEC)
    public static let textDim = Color(hex: 0x9A9AA8)
    public static let textMuted = Color(hex: 0x5A5A68)
    public static let accent = Color(hex: 0xDC143C)
    public static let accentSoft = Color(hex: 0xFF4D6D)
}

extension Color {
    public init(hex: UInt32, alpha: Double = 1.0) {
        let r = Double((hex >> 16) & 0xFF) / 255.0
        let g = Double((hex >> 8) & 0xFF) / 255.0
        let b = Double(hex & 0xFF) / 255.0
        self.init(.sRGB, red: r, green: g, blue: b, opacity: alpha)
    }
}
