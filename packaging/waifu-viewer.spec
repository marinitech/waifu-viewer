# -*- mode: python ; coding: utf-8 -*-
#
# Спека PyInstaller — режим onedir.
#   pyinstaller packaging/waifu-viewer.spec
# Результат: dist/waifu-viewer/  (запускать dist/waifu-viewer/waifu-viewer)
#
# ВАЖНО: из .spec нельзя передавать --onefile / --onedir — режим определяется
# здесь. Для onefile-сборки используйте CLI-флаги без спеки.

import sys
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
SRC = ROOT / "src"
ASSETS = SRC / "waifu_viewer" / "assets"

ICON = ROOT / "packaging" / "waifu-viewer.ico"
if not ICON.exists():
    ICON = None

a = Analysis(
    [str(SRC / "waifu_viewer" / "app.py")],
    pathex=[str(SRC)],
    binaries=[],
    datas=[(str(ASSETS), "assets")],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Только безопасные исключения. НЕ трогать email/html/http —
    # их требует urllib.request, на котором построена загрузка картинок.
    excludes=[
        "tkinter",
        "unittest",
        "pydoc",
        "doctest",
        "pdb",
        "test",
    ],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="waifu-viewer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON) if ICON else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="waifu-viewer",
)
