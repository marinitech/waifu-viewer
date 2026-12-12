# ✿ Waifu Viewer ✿

Кавайный просмотрщик аниме-вафу картинок. Подтягивает изображения из нескольких
источников (Danbooru, Safebooru, NekosAPI, nekos.best), с режимами SFW / 18+ и
фильтром «Без ИИ» (по тегам нейросетевых генераций).

![Скриншот](docs/screenshot.png)

## Возможности

- Режимы: **Только SFW**, **18+ разрешены**, **Только 18+** (с подтверждением возраста).
- Фильтр **«Без ИИ»** — исключает изображения, помеченные как сгенерированные.
- Несколько источников, случайная выборка, предзагрузка (плавное листание).
- Кнопки с анимацией нажатия, цветочки по бокам, скруглённый шрифт.
- Сохранение в папку «Изображения» (кроссплатформенно).
- Горячие клавиши: `Space`/`→` — следующая, `S` — сохранить, `O` — источник.

---

## Установка

### Windows

1. Скачай `waifu-viewer-windows-x64.zip` со страницы [Releases](../../releases/latest).
2. Распакуй в любую папку.
3. Запусти `waifu-viewer.exe`.

Python не нужен. При первом запуске SmartScreen может показать
«Windows защитила ваш компьютер» → **Подробнее** → **Выполнить в любом случае**
(файл не подписан сертификатом).

### Linux — AppImage

```bash
chmod +x waifu-viewer-x86_64.AppImage
./waifu-viewer-x86_64.AppImage
```

Если падает с ошибкой FUSE (Ubuntu 24.04+):

```bash
./waifu-viewer-x86_64.AppImage --appimage-extract-and-run
```

### Linux — Flatpak

```bash
flatpak install --user io.github.marinitech.WaifuViewer.flatpak
flatpak run io.github.marinitech.WaifuViewer
```

### Из исходников

```bash
python -m venv .venv
. .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install .
waifu-viewer
```

или через pipx:

```bash
pipx install .
```

---

## Сборка

| Цель | Команда | Результат |
|---|---|---|
| Локальный бинарник | `pyinstaller packaging/waifu-viewer.spec` | `dist/waifu-viewer/` |
| AppImage | `bash packaging/build_appimage.sh` | `packaging/dist/*.AppImage` |
| Flatpak | `bash packaging/build_flatpak.sh` | `packaging/dist/*.flatpak` |

Windows собирается только на Windows (PyInstaller не кросс-компилирует) —
через CI-workflow `.github/workflows/build.yml`.

### Релиз

```bash
git tag v1.0.0
git push origin v1.0.0
```

Workflow `release.yml` соберёт Windows-архив, AppImage и Flatpak-бандл
и приложит их к GitHub Release.

---

## Разработка

Смоук-тест без GUI:

```bash
QT_QPA_PLATFORM=offscreen WAIFU_SELFTEST=1 python src/waifu_viewer/app.py
```

Выведет источник, рейтинг и URL первой загруженной картинки.

---

## Лицензия

Код — MIT (см. `LICENSE`). Шрифт Varela Round — SIL Open Font License 1.1.
Изображения загружаются с внешних API; права принадлежат их авторам.
