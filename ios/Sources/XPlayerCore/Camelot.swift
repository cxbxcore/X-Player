import Foundation

/// Conversiones Camelot <-> nota clasica y colores. Equivalente a `audio/Camelot.kt`.
public enum Camelot {
    /// Las 24 claves Camelot ordenadas para el editor (4 filas x 6 columnas).
    public static func allCodes() -> [String] {
        var out: [String] = []
        for n in 1...12 {
            out.append("\(n)A")
            out.append("\(n)B")
        }
        // Reordenar a 4 filas x 6 columnas como en el editor Android.
        var grid: [String] = []
        let rowSize = 6
        for row in 0..<4 {
            for col in 0..<rowSize {
                let idx = row * rowSize + col
                if idx < out.count { grid.append(out[idx]) }
            }
        }
        return grid.isEmpty ? out : grid
    }

    /// Nombre clasico (nota) para una clave Camelot. Tabla simplificada.
    public static func toName(_ code: String?) -> String {
        guard let code = code, !code.isEmpty else { return "" }
        let names: [String: String] = [
            "1A": "Ab", "2A": "Eb", "3A": "Bb", "4A": "F", "5A": "C", "6A": "G",
            "7A": "D", "8A": "A", "9A": "E", "10A": "B", "11A": "F#", "12A": "C#",
            "1B": "B", "2B": "F#", "3B": "C#", "4B": "Ab", "5B": "Eb", "6B": "Bb",
            "7B": "F", "8B": "C", "9B": "G", "10B": "D", "11B": "A", "12B": "E"
        ]
        return names[code] ?? ""
    }

    /// Color (hex) asociado a una clave Camelot.
    public static func color(_ code: String) -> UInt32 {
        let aColors: [UInt32] = [
            0x1E90FF, 0x00BFFF, 0x00CED1, 0x20B2AA, 0x3CB371, 0x32CD32,
            0x7CFC00, 0xFFD700, 0xFFA500, 0xFF8C00, 0xFF6347, 0xFF4500
        ]
        let bColors: [UInt32] = [
            0x8A2BE2, 0x9400D3, 0x9932CC, 0xBA55D3, 0xDDA0DD, 0xEE82EE,
            0xFF69B4, 0xFF1493, 0xDC143C, 0xB22222, 0x8B0000, 0x800000
        ]
        guard code.count >= 2, let n = Int(code.dropLast()) else { return 0x4A4A58 }
        let idx = (n - 1).clamped(to: 0...11)
        if code.hasSuffix("A") { return aColors[idx] }
        if code.hasSuffix("B") { return bColors[idx] }
        return 0x4A4A58
    }
}

private extension Int {
    func clamped(to range: ClosedRange<Int>) -> Int {
        return min(max(self, range.lowerBound), range.upperBound)
    }
}
