import Foundation

/// Placeholder para el modulo FFT. Equivalente a `audio/Fft.kt`.
/// Pendiente de portar la implementacion real (usar Accelerate/vDSP en iOS).
public enum Fft {
    /// Calcula la magnitud del espectro de una ventana de muestras reales.
    /// Implementacion temporal: devuelve ceros hasta portar la logica.
    public static func magnitude(_ samples: [Float], fftSize: Int) -> [Float] {
        // TODO: portar desde audio/Fft.kt usando vDSP_fft_zrip o swift-fft.
        return Array(repeating: 0, count: fftSize / 2)
    }
}
