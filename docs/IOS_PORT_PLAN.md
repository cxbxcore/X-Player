# Plan de port a iOS — X-PLAYER

Estado: plan inicial. El port Android esta completo y compilado (`android/app/build/outputs/apk/debug/app-debug.apk`). No existe aun ningun codigo iOS en el repositorio.

## 1. Objetivo y alcance

Portar a iPhone (iOS) la misma funcionalidad que tiene el port Android, sin cambios de comportamiento:

- Biblioteca local de audio con busqueda, filtros (pistas/albumes/artistas) y ordenacion.
- Reproduccion con controles (play/pausa, siguiente/anterior, seek, repeat), caratula, metadatos.
- Analisis de pista: BPM, KEY en Camelot (con edicion manual), waveform de 8 bandas, grid de beats.
- 4 ventanas en tiempo real: espectrograma, osciloscopio, espectro, estereometro.
- Favoritos (likes) persistentes.
- Tema oscuro con la misma paleta.

Fuera de alcance inicial: grabador de video con audio (feature del desktop), instalador, multi-idioma.

## 2. Stack tecnico recomendado

- Lenguaje: Swift 5.10+.
- UI: SwiftUI (equivalente a Jetpack Compose), con Canvas para waveform y metros.
- Audio: AVFoundation (AVPlayer para reproduccion, AVAssetReader + AVAudioFile para decodificar PCM).
- DSP: Accelerate (vDSP) para FFT y operaciones vectoriales; portar los algoritmos de `audio/*` de Kotlin a Swift.
- Biblioteca: MediaPlayer (MPMediaQuery) para la biblioteca de Musica del dispositivo, mas importacion de archivos via `UIDocumentPickerViewController` / Files.
- Persistencia: UserDefaults para likes y preferencias; FileManager (binario/Codable) para cache de analisis en disco.
- Concurrencia: Swift Concurrency (async/await, Task, actors) en lugar de coroutines.
- Dependencias: Swift Package Manager (sin CocoaPods si es posible).

## 3. Arquitectura propuesta

```
XPlayerIOS/
  App/                # @main, scene, AVAudioSession
  Data/
    LibraryRepository.swift   # MPMediaQuery + importacion de archivos
    Track.swift
    LikesStore.swift
  Audio/
    PlayerController.swift    # AVPlayer wrapper, estado observable
    PcmDecoder.swift          # decodificacion PCM + analisis
    TrackAnalysis.swift       # modelo (equivalente al data class Kotlin)
    Camelot.swift
  Analysis/                  # DSP: FFT, beats, BPM, key, bands8, spec, osc, spectrum, stereo
  UI/
    Theme.swift               # colores XBg, XAccent, etc.
    LibraryScreen.swift
    PlayerScreen.swift
    WaveformView.swift
    VisualizerGrid.swift
    ...
  Resources/                 # assets, icono
```

Patron: MVVM con `ObservableObject`/`@Observable` y SwiftUI. Equivalente al estado con `StateFlow`/`collectAsState`.

## 4. Mapeo de features Android -> iOS

| Feature Android | Equivalente iOS | Notas |
|---|---|---|
| MediaStore scan | MPMediaQuery (Music library) + document picker | iOS no expone filesystem global; pedir `NSAppleMusicUsageDescription` |
| ExoPlayer | AVPlayer | seek, repeat, cola de items |
| Audio focus / becoming noisy | AVAudioSession + `.playback` category, interruptions | |
| Permiso READ_MEDIA_AUDIO | NSAppleMusicUsageDescription | |
| SharedPreferences (likes) | UserDefaults | |
| Canvas waveform/metros | SwiftUI Canvas / GraphicsContext | portar el dibujo |
| Coroutines/Dispatchers | async/await + Task.detached | |
| Cache de analisis en disco | FileManager + Codable o binario | portar formato o redefinir |
| BackHandler (salir con doble back) | no aplica (gesto de sistema) | usar swipe/back del sistema |

## 5. Port del DSP (mayor esfuerzo)

Los archivos `audio/Camelot.kt`, `Fft.kt`, `PcmDecoder.kt`, `StreamAnalyzer.kt`, `TrackAnalysis.kt` contienen toda la logica de analisis. Plan:

1. Portar `Fft.kt` a Swift usando `vDSP` (Accelerate) o `swift-fft`; mantener la misma semantica (tamaño de FFT, ventanas).
2. Portar `PcmDecoder.analyze(...)` paso a paso, preservando parametros: `frameHop`, `sampleRate`, `bands8Hop`, `bands8Nfft`, etc., para que el waveform sea identico.
3. Portar deteccion de BPM y KEY Camelot (`Camelot.kt`).
4. Portar las 4 ventanas (spec, osc, spectrum, stereo) con los mismos tamaños y escalas.
5. Validar por paridad: correr ambos (Android y iOS) sobre el mismo audio y comparar BPM/KEY y peaks dentro de tolerancia.

Riesgo: diferencias de precision de float y de decodificacion (Android MediaCodec vs iOS AVAssetReader) pueden cambiar ligeramente los resultados. Aceptar tolerancia pequeña o normalizar el PCM a un formato comun antes del analisis.

## 6. Permisos y privacidad (Info.plist)

- `NSAppleMusicUsageDescription`: acceso a la biblioteca de musica.
- `UIBackgroundModes`: `audio` para reproduccion en segundo plano.
- Posiblemente `NSDocumentsFolderUsageDescription` si se importan archivos.

## 7. Reproduccion en segundo plano y controles

- Configurar `AVAudioSession` categoria `.playback` con opciones.
- `MPRemoteCommandCenter` para play/pause/next/prev en lock screen y Control Center.
- `MPNowPlayingInfoCenter` para titulo, artista, caratula y progreso.
- Integracion con CarPlay opcional (fase posterior).

## 8. Persistencia y cache

- Likes y preferencias en `UserDefaults`.
- Cache de analisis en disco con un identificador por pista (hash de URI + duracion). Usar el mismo esquema de clave que Android cuando sea posible para compartir cache entre plataformas (no obligatorio).
- Invalidacion al cambiar de version de analisis.

## 9. Build, firma y distribucion

Limitacion importante: iOS se compila solo en macOS con Xcode. El desarrollador esta en Windows.

Opciones:
- Usar GitHub Actions con runner `macos-latest` y Xcode (igual que el workflow de macOS existente), generando un .ipa sin firma o firmado.
- Para instalar en un iPhone real se necesita cuenta de Apple Developer (99 USD/año) y certificados/perfiles de aprovisionamiento.
- Para pruebas sin cuenta de pago: Xcode permite instalar en dispositivo propio con cuenta gratuita, pero el build expira a 7 dias y se hace desde un Mac.
- Alternativa: TestFlight (requiere cuenta de pago) para distribuir a testers.

Se recomienda crear un workflow `.github/workflows/build-ios.yml` que compile en macos, genere un .ipa firmado con secrets (certificado + perfil) y lo publique como artefacto/Release, igual al de macOS.

## 10. Fases y hitos

Fase 0 — Preparacion (1-2 dias)
- Crear proyecto Xcode (SwiftUI, iOS 16+), estructura de carpetas, SPM.
- Configurar GitHub Actions para build iOS (sin firma) para validar compilacion.

Fase 1 — Reproduccion basica (3-5 dias)
- LibraryRepository con MPMediaQuery + importacion de archivos.
- PlayerController con AVPlayer, UI de biblioteca y reproductor minimo.
- Permisos, tema oscuro.

Fase 2 — Analisis y waveform (5-10 dias)
- Port de Fft y PcmDecoder, TrackAnalysis.
- Waveform view + grid de beats, BPM/KEY con edicion.

Fase 3 — Visualizadores (3-5 dias)
- Espectrograma, osciloscopio, espectro, estereometro.

Fase 4 — Pulido (2-4 dias)
- Likes, busqueda/filtros/orden, segundo plano, lock screen, cache en disco.
- Pruebas de paridad Android/iOS.

Fase 5 — Distribucion (2-3 dias)
- Firma, TestFlight, documentacion.

Estimacion total: 16-29 dias de desarrollo, mas tiempo de validacion en dispositivo.

## 11. Riesgos

- Sin Mac local: dependencia total de CI para compilar; depuracion en dispositivo mas lenta.
- Cuenta Apple Developer de pago necesaria para distribucion real.
- Diferencias de decodificacion PCM entre Android y iOS pueden romper la paridad exacta del waveform.
- MPMediaLibrary no da acceso a todos los archivos (solo biblioteca de Musica); la importacion manual cubre el resto.
- Rendimiento del analisis en iPhone: verificar que el analisis de pistas largas no bloquea la UI (usar Task.detached).

## 12. Decisiones del usuario (registradas)

- Acceso a Mac: **No** (solo Windows). El build y la depuracion dependeran de GitHub Actions con runner `macos-latest` y, para instalar en dispositivo real, de un Mac remoto o de un servicio de CI con firma.
- Cuenta Apple Developer: **Aun no decidida**. Necesaria (99 USD/año) para TestFlight y App Store. Sin ella solo se puede compilar sin firma en CI o instalar en dispositivo propio con cuenta gratuita (expira a 7 dias).
- Objetivo de distribucion: **App Store publico**. Implica cuenta de pago, firma, revision de Apple y cumplimiento de guias.

## 12b. Informacion aun abierta

- ¿Tienes acceso a una Mac (propia o remota) para desarrollo/depuracion?
- ¿Tienes o piensas crear una cuenta de Apple Developer (99 USD/año)?
- ¿Objetivo de distribucion: solo uso personal/TestFlight, o App Store publico?
- ¿Version minima de iOS objetivo (recomendado iOS 16+)?

## 13. Progreso

- [x] Plan inicial creado (`docs/IOS_PORT_PLAN.md`).
- [x] Estructura Swift base creada en `ios/` (Package.swift, modelos, Camelot, FFT placeholder, tema, tests).
- [x] Workflow de CI `build-ios.yml` agregado (compila el paquete Swift y ejecuta tests en macos-latest, sin firma).
- [ ] Crear proyecto Xcode (.xcodeproj) en una Mac.
- [ ] Portar Fft.kt y PcmDecoder.kt.
- [ ] Portar visualizadores.

## 14. Proximos pasos inmediatos (si se aprueba)

1. Crear el proyecto Xcode base y subirlo al repo en `ios/`.
2. Agregar workflow `build-ios.yml` en GitHub Actions.
3. Portar primero `Camelot.kt` y `Fft.kt` (modulos puros, sin dependencias de plataforma) como prueba de concepto.
4. Validar compilacion en CI antes de seguir.
