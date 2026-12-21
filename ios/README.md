# X-PLAYER iOS (en desarrollo)

Este directorio contiene el port iOS en Swift. Aun no hay un proyecto Xcode (.xcodeproj): se crea en una Mac con Xcode.

## Estructura

- `Package.swift`: paquete Swift (SPM) con el modulo `XPlayerCore` (logica pura, compilable en macOS/Linux) y sus tests.
- `Sources/XPlayerCore/`: codigo Swift compartido (modelos, Camelot, FFT placeholder, tema).
- `Tests/XPlayerCoreTests/`: tests unitarios del modulo.

## Compilar el modulo (sin Mac, en CI o Linux)

```bash
cd ios
swift build
swift test
```

## Crear la app iOS (requiere Mac + Xcode)

1. Abrir Xcode -> New Project -> App (SwiftUI, iOS 16+).
2. Guardar el proyecto en `ios/XPlayerApp/`.
3. Anadir `XPlayerCore` como dependencia local (File -> Add Package Dependencies -> Add Local, apuntando a `ios/`).
4. Importar `XPlayerCore` en la app y usar sus tipos.
5. Configurar `Info.plist`: `NSAppleMusicUsageDescription`, `UIBackgroundModes` = audio.

## CI

El workflow `.github/workflows/build-ios.yml` compila el paquete Swift en `macos-latest` y ejecuta los tests. No firma ni genera .ipa (requiere cuenta Apple Developer).
