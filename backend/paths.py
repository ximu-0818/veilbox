"""Path helpers that work seamlessly in both source dev mode and frozen PyInstaller EXE mode."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"))


def get_backend_resource_dir() -> Path:
    """Directory holding bundled backend assets (`static/`, `self_test.html`)."""
    if is_frozen():
        return Path(sys._MEIPASS) / "backend"  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent


def get_app_icon_path() -> Path | None:
    if is_frozen():
        candidate = Path(sys._MEIPASS) / "assets" / "veilbox.ico"  # type: ignore[attr-defined]
    else:
        candidate = Path(__file__).resolve().parent.parent / "assets" / "veilbox.ico"
    return candidate if candidate.exists() else None


def get_data_dir() -> Path:
    """Portable data dir next to VeilBox.exe when writable, else %LOCALAPPDATA%/VeilBox/data."""
    override = os.environ.get("VEILBOX_DATA_DIR")
    if override:
        p = Path(override)
        p.mkdir(parents=True, exist_ok=True)
        return p

    if is_frozen():
        portable = Path(sys.executable).resolve().parent / "VeilBoxData"
        try:
            portable.mkdir(parents=True, exist_ok=True)
            probe = portable / ".write_test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            return portable
        except OSError:
            local_app = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
            fallback = local_app / "VeilBox" / "data"
            fallback.mkdir(parents=True, exist_ok=True)
            return fallback

    dev_data = Path(__file__).resolve().parent.parent / "data"
    dev_data.mkdir(parents=True, exist_ok=True)
    return dev_data
