# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for VeilBox standalone Windows desktop application."""

from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve()

datas = [
    (str(ROOT / "backend" / "static"), "backend/static"),
    (str(ROOT / "backend" / "self_test.html"), "backend"),
    (str(ROOT / "backend" / "search_home.html"), "backend"),
    (str(ROOT / "assets" / "veilbox.ico"), "assets"),
]
binaries = []
hiddenimports = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.http.httptools_impl",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "uvicorn.lifespan.off",
    "httpx",
    "httpcore",
    "socksio",
    "socks",
    "anyio._backends._asyncio",
    "webview.platforms.edgechromium",
    "webview.platforms.winforms",
    "clr_loader",
    "pythonnet",
]

# Collect full package data/binaries/submodules for dynamic runtime packages
for pkg in (
    "camoucat",
    "camoufox",
    "camoucore",
    "cursory",
    "myuri",
    "screeninfo",
    "browserforge",
    "playwright",
    "webview",
    "clr_loader",
    "pythonnet",
    "ua_parser",
    "ua_parser_builtins",
    "language_tags",
    "certifi",
    "maxminddb",
):
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception:
        pass

hiddenimports += collect_submodules("backend")

a = Analysis(
    [str(ROOT / "desktop_app.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "scipy", "IPython", "pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="VeilBox",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # True native GUI desktop app, zero black terminal window
    disable_windowed_traceback=False,
    icon=str(ROOT / "assets" / "veilbox.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="VeilBox",
)
