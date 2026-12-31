"""VeilBox Native Windows Desktop App Entrypoint (WebView2 + Embedded FastAPI)."""

from __future__ import annotations

import ctypes
import multiprocessing
import os
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import webbrowser
from pathlib import Path


def _configure_frozen_stdio() -> Path:
    """In PyInstaller --noconsole mode, sys.stdout/stderr are None; route to veilbox.log."""
    from backend.paths import get_data_dir

    log_path = get_data_dir() / "veilbox.log"
    if sys.stdout is None or sys.stderr is None:
        log_file = open(log_path, "a", encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = log_file
        if sys.stderr is None:
            sys.stderr = log_file
    return log_path


def _pick_port(preferred: int = 18420) -> int:
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return int(s.getsockname()[1])
            except OSError:
                continue
    return preferred


def _wait_for_server(url: str, timeout: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.15)
    return False


def _apply_windows_dark_titlebar(window_title: str) -> None:
    """Apply native Windows 10/11 dark title bar & app icon to the VeilBox window."""
    if sys.platform != "win32":
        return
    try:
        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi
        for _ in range(25):
            hwnd = user32.FindWindowW(None, window_title)
            if hwnd:
                val = ctypes.c_int(1)
                res = dwmapi.DwmSetWindowAttribute(
                    hwnd, 20, ctypes.byref(val), ctypes.sizeof(val)
                )
                if res != 0:
                    dwmapi.DwmSetWindowAttribute(
                        hwnd, 19, ctypes.byref(val), ctypes.sizeof(val)
                    )
                from backend.paths import get_app_icon_path

                ico = get_app_icon_path()
                if ico and ico.exists():
                    IMAGE_ICON = 1
                    LR_LOADFROMFILE = 0x00000010
                    WM_SETICON = 0x0080
                    hicon_small = user32.LoadImageW(0, str(ico), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
                    hicon_big = user32.LoadImageW(0, str(ico), IMAGE_ICON, 32, 32, LR_LOADFROMFILE)
                    if hicon_small:
                        user32.SendMessageW(hwnd, WM_SETICON, 0, hicon_small)
                    if hicon_big:
                        user32.SendMessageW(hwnd, WM_SETICON, 1, hicon_big)
                return
            time.sleep(0.1)
    except Exception:
        pass


def _fallback_open_edge_app(url: str) -> bool:
    """Fallback: launch Microsoft Edge in frameless --app mode if WebView2 fails."""
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ]
    for exe in candidates:
        if exe.exists():
            proc = subprocess.Popen([str(exe), f"--app={url}", "--window-size=1360,860"])
            proc.wait()
            return True
    webbrowser.open(url)
    return False


def main() -> None:
    multiprocessing.freeze_support()
    _configure_frozen_stdio()

    port = _pick_port(int(os.environ.get("VEILBOX_PORT", "18420")))
    os.environ["VEILBOX_PORT"] = str(port)

    import uvicorn
    from backend.main import WINDOW_HOOKS, app

    url = f"http://127.0.0.1:{port}"
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_config=None,  # Prevent uvicorn TTY isatty() crash in --noconsole EXE
        access_log=False,
    )
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None  # type: ignore[method-assign]

    def _run_server() -> None:
        try:
            server.run()
        except Exception:
            traceback.print_exc()

    srv_thread = threading.Thread(target=_run_server, name="veilbox-api", daemon=True)
    srv_thread.start()

    if not _wait_for_server(f"{url}/api/system/status", timeout=15.0):
        print(f"[VeilBox] Failed to start embedded API server on {url}", flush=True)
        return

    window_title = "VeilBox — 隐私沙箱浏览器"

    try:
        import webview

        window = webview.create_window(
            title=window_title,
            url=url,
            width=1360,
            height=860,
            min_size=(960, 640),
            background_color="#0b0e13",
            text_select=True,
        )

        def on_shown() -> None:
            threading.Thread(
                target=_apply_windows_dark_titlebar,
                args=(window_title,),
                daemon=True,
            ).start()

        def _minimize_window() -> None:
            try:
                window.minimize()
            except Exception:
                pass

        def _focus_window() -> None:
            try:
                window.restore()
                if sys.platform == "win32":
                    hwnd = ctypes.windll.user32.FindWindowW(None, window_title)
                    if hwnd:
                        ctypes.windll.user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                        ctypes.windll.user32.SetForegroundWindow(hwnd)
            except Exception:
                pass

        WINDOW_HOOKS["minimize"] = _minimize_window
        WINDOW_HOOKS["focus"] = _focus_window

        window.events.shown += on_shown
        webview.start(gui="edgechromium", debug=False)
    except Exception:
        traceback.print_exc()
        _fallback_open_edge_app(url)
    finally:
        server.should_exit = True
        srv_thread.join(timeout=5.0)


if __name__ == "__main__":
    main()
