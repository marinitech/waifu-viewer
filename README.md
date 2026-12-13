# ✿ Waifu Viewer ✿

[![build](https://github.com/marinitech/waifu-viewer/actions/workflows/build.yml/badge.svg)](https://github.com/marinitech/waifu-viewer/actions/workflows/build.yml)
[![release](https://img.shields.io/github/v/release/marinitech/waifu-viewer?include_prereleases)](https://github.com/marinitech/waifu-viewer/releases/latest)
[![license](https://img.shields.io/github/license/marinitech/waifu-viewer)](LICENSE)
[![platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-pink)]()

A cute pink anime image viewer built with PySide6. It pulls artwork from several
public sources and lets you flip through it with a single key press.

![Screenshot](docs/screenshot.png)

## Features

- **Three content modes** — SFW only, 18+ allowed, and 18+ only (with an age confirmation dialog).
- **"No AI" filter** — hides images tagged as AI-generated on Danbooru and Safebooru.
- **Four sources** — Danbooru, Safebooru, NekosAPI and nekos.best, switchable on the fly.
- **Smooth paging** — random sampling with a background preload buffer, so the next picture is already in memory.
- **Auto slideshow** — advances every 5 seconds.
- **One-key saving** — drops the current image into your Pictures folder.
- **Kawaii UI** — animated buttons, rounded Varela Round font, gradient background, flowers in the margins.

## Keyboard shortcuts

| Key | Action |
|---|---|
| `Space` / `→` | Next image |
| `S` | Save current image |
| `O` | Switch source |

Saved files land in `<Pictures>/Waifu/`.

---

## Installation

### Windows

1. Download `waifu-viewer-windows-x64.zip` from the [latest release](../../releases/latest).
2. Extract it anywhere.
3. Run `waifu-viewer.exe`.

No Python required. On first launch Windows SmartScreen may warn you —
click **More info** → **Run anyway**. The binary is not code-signed.

### Linux — AppImage

```bash
chmod +x waifu-viewer-x86_64.AppImage
./waifu-viewer-x86_64.AppImage
```

If it fails with a FUSE error (common on Ubuntu 24.04+):

```bash
./waifu-viewer-x86_64.AppImage --appimage-extract-and-run
```

### Linux — Flatpak

```bash
flatpak install --user io.github.marinitech.WaifuViewer.flatpak
flatpak run io.github.marinitech.WaifuViewer
```

### From source

```bash
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install .
waifu-viewer
```

Or with pipx:

```bash
pipx install .
```

Requires Python 3.9+ and PySide6 6.5+.

---

## Building

| Target | Command | Output |
|---|---|---|
| Native binary | `pyinstaller packaging/waifu-viewer.spec` | `dist/waifu-viewer/` |
| AppImage | `bash packaging/build_appimage.sh` | `packaging/dist/*.AppImage` |
| Flatpak | `bash packaging/build_flatpak.sh` | `packaging/dist/*.flatpak` |

The build uses PyInstaller in **onedir** mode rather than `--onefile`: a
single-file PySide6 bundle has to unpack itself into a temp directory on every
launch, which costs 5–15 seconds of startup time. Onedir starts instantly and is
what the AppImage bundles internally.

Windows binaries must be built on Windows — PyInstaller does not cross-compile.
The CI workflow handles this automatically.

### Releasing

```bash
git tag -a v1.0.0 -m "Waifu Viewer 1.0.0"
git push origin v1.0.0
```

The `release.yml` workflow builds the Windows archive, the AppImage and the
Flatpak bundle, then attaches all three to the GitHub release.

---

## Development

Run a headless smoke test — it launches the app offscreen, waits for the first
image to load and prints where it came from:

```bash
QT_QPA_PLATFORM=offscreen WAIFU_SELFTEST=1 python src/waifu_viewer/app.py
```

Expected output:

```
SELFTEST current: yes
  origin: Safebooru rating: general is_ai: False
  url: https://safebooru.org/images/...
```

### Project layout

```
src/waifu_viewer/app.py          application, single file
src/waifu_viewer/assets/         icon, chevron, Varela Round font
flatpak/                         Flathub manifest and AppStream metadata
packaging/                       PyInstaller spec, AppImage and Flatpak scripts
.github/workflows/               CI: build and release
```

### Metadata validation

```bash
appstreamcli validate --no-net flatpak/*.metainfo.xml
desktop-file-validate flatpak/*.desktop
```

---

## Content notice

This application can fetch adult content when the corresponding mode is
selected and the age confirmation is accepted. All images come from third-party
public APIs and remain the property of their respective authors. The repository
itself ships no images.

The app is rated `moderate` for `sex-nudity` and `sex-themes` under
[OARS 1.1](https://hughsie.github.io/oars/).

## License

Source code is released under the [MIT License](LICENSE).

Bundled Varela Round font is licensed under the SIL Open Font License 1.1.
