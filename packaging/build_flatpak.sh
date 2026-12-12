#!/usr/bin/env bash
# Сборка Flatpak-бандла для локальной раздачи (не для Flathub).
# Для Flathub используется flatpak/io.github.marinitech.WaifuViewer.yml
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

APP_ID="io.github.marinitech.WaifuViewer"
MANIFEST="flatpak/dev.yml"
OUT="packaging/dist/${APP_ID}.flatpak"

echo "== Builder =="
if ! flatpak info org.flatpak.Builder >/dev/null 2>&1; then
  flatpak install -y --user flathub org.flatpak.Builder
fi

echo "== Runtime / SDK / BaseApp =="
flatpak install -y --user flathub \
  org.kde.Platform//6.11 \
  org.kde.Sdk//6.11 \
  io.qt.PySide.BaseApp//6.11 || true

echo "== Сборка =="
mkdir -p flatpak/build flatpak/repo packaging/dist
flatpak run org.flatpak.Builder \
  --user \
  --force-clean \
  --repo="$ROOT/flatpak/repo" \
  "$ROOT/flatpak/build" \
  "$MANIFEST"

echo "== Бандл =="
flatpak build-bundle "$ROOT/flatpak/repo" "$OUT" "$APP_ID"
echo "Готово: $OUT"
echo
echo "Установка:"
echo "  flatpak install --user $OUT"
echo "  flatpak run $APP_ID"
