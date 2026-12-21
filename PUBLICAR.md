# Publicar X-PLAYER en GitHub

Esta guía tiene todo lo que hay que copiar y pegar en GitHub.

## 1. Datos del repositorio

- **Nombre:** `X-Player`
- **Descripción:** `Reproductor de audio local con waveform estilo Serato, BPM, KEY Camelot, paneles tipo MiniMeters y grabador de video con audio. Para Windows.`
- **Visibilidad:** pública
- **Temas (topics):** `python`, `pyside6`, `audio-player`, `dj`, `waveform`, `serato`, `bpm`, `camelot`, `screen-recorder`, `windows`, `music`

## 2. Crear el repositorio y subir el código

Opción A: desde la web de GitHub.

1. Entra a https://github.com/new
2. Escribe el nombre `X-Player` y la descripción de arriba.
3. Elige **Public** y no marques "Add a README" (ya existe).
4. Pulsa **Create repository**.
5. Copia la URL del repositorio y ejecuta en la carpeta `X-Player`:

```bash
git remote add origin https://github.com/TU-USUARIO/X-Player.git
git branch -M main
git push -u origin main
```

Opción B: con GitHub CLI (`gh`), si lo tienes instalado:

```bash
gh repo create X-Player --public --description "Reproductor de audio local con waveform estilo Serato, BPM, KEY Camelot, paneles tipo MiniMeters y grabador de video con audio. Para Windows." --source . --push
```

## 3. Primer Release

1. En el repositorio, entra a **Releases** y pulsa **Draft a new release**.
2. **Tag:** `v1.4.2`
3. **Title:** `X-PLAYER v1.4.2`
4. **Descripción** (copiar y pegar):

```markdown
## X-PLAYER v1.4.2

- Waveform detallado de 8 bandas por columna con la paleta clásica.
- Graves en rojo carmesí más intenso.
- Medios y medios-graves con más rojo, más cerca de Serato.
- BPM, KEY Camelot, paneles MiniMeters y grabador de video con audio.

### Descarga

- **Instalador (recomendado):** `X-Player-Setup.exe` (Windows 10/11, 64 bits, sin permisos de administrador).
- **Portable:** `X-Player.exe` (no requiere instalación).
- **macOS Apple Silicon:** `X-Player-macOS-arm64.zip`
- **macOS Intel:** `X-Player-macOS-x64.zip`

El instalador no está firmado. Si Windows muestra un aviso, elige "Más información" y "Ejecutar de todas formas". En macOS, abre la app con clic derecho → Abrir.

Los ZIP de macOS se crean con el workflow **Actions → Build macOS** al indicar el tag.
```

5. Adjunta estos archivos en **Attach binaries**:
   - `dist/X-Player-Setup.exe`
   - `dist/X-Player.exe`
6. Pulsa **Publish release**.

## 4. Ajustes recomendados del repositorio

- **About**: pega la descripción y los topics de la sección 1.
- **Website**: déjalo vacío o pon tu enlace.
- **Social preview**: sube `docs/logo.png` como imagen de vista previa.
- **Issues**: actívalos si quieres recibir reportes de errores.

## 5. Qué NO se sube al repositorio

Ya está excluido en `.gitignore`:

- `SeratoDJPro2.exe` (instalador de terceros, 300 MB)
- `base.apk` y `t.mp4` (archivos de prueba)
- `.venv/`, `build/`, `dist/`
- `build_tools/InnoSetup/` (herramienta de terceros)
- `android/` (en desarrollo, no se publica todavía)
- `screens/` e `iconandlogo/` (originales; en el repo van las copias optimizadas en `docs/`)

Los binarios del Release se suben a **Releases**, no al código.
