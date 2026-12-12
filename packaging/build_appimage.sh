#!/usr/bin/env bash
# Сборка AppImage. Использует onedir-сборку PyInstaller (быстрый старт),
# а не --onefile (он распаковывается в /tmp при каждом запуске).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

VENV="$ROOT/.venv-build"
PY="$VENV/bin/python"

if [ ! -x "$PY" ]; then
  echo "== создаю venv =="
  if command -v uv >/dev/null 2>&1; then
    uv venv "$VENV"
    uv pip install --python "$PY" "PySide6>=6.5" "Pillow>=10" pyinstaller
  else
    python3 -m venv "$VENV"
    "$PY" -m pip install -U pip "PySide6>=6.5" "Pillow>=10" pyinstaller
  fi
fi

echo "== PyInstaller (onedir) =="
rm -rf build dist
"$PY" -m PyInstaller --noconfirm --clean packaging/waifu-viewer.spec

echo "== AppDir =="
APPDIR="$ROOT/packaging/AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin" \
         "$APPDIR/usr/share/applications" \
         "$APPDIR/usr/share/icons/hicolor/512x512/apps"

# Всё содержимое onedir (бинарь + _internal) кладём рядом, чтобы
# bootloader нашёл свои библиотеки.
cp -r dist/waifu-viewer/. "$APPDIR/usr/bin/"
chmod +x "$APPDIR/usr/bin/waifu-viewer"

ICON_DST="$APPDIR/usr/share/icons/hicolor/512x512/apps/waifu-viewer.png"
"$PY" - <<'PYEOF'
from PIL import Image
Image.open("src/waifu_viewer/assets/icon.png").convert("RGBA") \
    .resize((512, 512), Image.LANCZOS) \
    .save("packaging/AppDir/usr/share/icons/hicolor/512x512/apps/waifu-viewer.png")
PYEOF
cp "$ICON_DST" "$APPDIR/waifu-viewer.png"
ln -sf waifu-viewer.png "$APPDIR/.DirIcon"

cat > "$APPDIR/waifu-viewer.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Waifu Viewer
Comment=Kawaii anime image viewer
Exec=waifu-viewer
Icon=waifu-viewer
Categories=Graphics;
Terminal=false
X-AppImage-Version=1.0.0
EOF
cp "$APPDIR/waifu-viewer.desktop" "$APPDIR/usr/share/applications/waifu-viewer.desktop"

cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/waifu-viewer" "$@"
EOF
chmod +x "$APPDIR/AppRun"

echo "== appimagetool =="
TOOL="$ROOT/packaging/appimagetool-x86_64.AppImage"
if [ ! -x "$TOOL" ]; then
  curl -fL -o "$TOOL" \
    "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage"
  chmod +x "$TOOL"
fi

mkdir -p "$ROOT/packaging/dist"
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$TOOL" --no-appstream \
  "$APPDIR" "$ROOT/packaging/dist/waifu-viewer-x86_64.AppImage"

echo "Готово: $ROOT/packaging/dist/waifu-viewer-x86_64.AppImage"
