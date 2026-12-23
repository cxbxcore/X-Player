# Cambios de X-PLAYER

## 1.5.0

- BORING HUMAN MODE con 11 perfiles monocromáticos (tecla Z).
- PIXEL HELL pixeleado (tecla C).
- Perfil X WAVEFORM (estilo de waveform).
- Pre-análisis de la pista con barra de progreso antes de grabar; grabación fluida y sincronizada en zoom mínimo y máximo.

### Errores corregidos

- Grabación sincronizada con el audio y el playhead siguiendo la reproducción real.
- Sin congelamiento del video al final.
- Corregido el error `Invalid argument ... returned 22` al escribir el MP4.
- Meters sin lag en el video.
- Audio y playhead sin desfase por el pre-calentamiento.
- Nombres de archivo limpios de caracteres inválidos en Windows.
- La grabación se detiene sola al terminar la pista.
- Grabación fluida en zoom extremo: la pista se pre-analiza antes de grabar con una barra de progreso (zoom mínimo y máximo).

## 1.4.2

- Graves en rojo carmesí más intenso (peso de graves en la saturación).
- Medios y medios-graves con más rojo, más cerca del waveform clásico.
- Ajuste de la mezcla de bandas para el modelo de color clásico.

## 1.4.1

- Modelo de color clásico de 3 bandas seleccionable desde `serato_waveform.json`.
- Mezcla configurable de 8 bandas a 3 bandas.

## 1.4.0

- Waveform con 8 bandas de frecuencia por columna de píxel.
- Caché de análisis actualizada con las bandas nuevas.

## 1.3.x

- Paleta clásica del waveform (graves rojos, medios verdes, agudos azules).
- Mejoras generales del render del waveform.

## 1.2.x

- HUMAN MODE con 3 modos de color (tecla Z).
- Estilos de waveform Serato, Rekordbox, Osciloscopio y MiniMeters (tecla X).
- Pantalla completa, zoom del waveform y lista de reproducción.

## 1.1.x

- Grabador de video MP4 con audio (tecla R).
- Menú Video con resolución hasta 2K y selección de Label, Artwork, Meters y Waveform.
- Nombre de archivo `ARTISTA_PISTA_DD-MM-AAAA_HH-MM-SS.mp4`.
- Instancia única: un segundo archivo se abre en la misma ventana.
- Logo de X-PLAYER cuando un MP3 no tiene portada.

## 1.0.0

- Primera versión: reproductor local con tema oscuro, waveform, BPM, KEY Camelot,
  paneles tipo MiniMeters y atajos de teclado.
