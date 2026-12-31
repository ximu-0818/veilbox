"""VeilBox one-click server launcher."""

from __future__ import annotations

import os
import threading
import time
import webbrowser

import uvicorn


def _open_browser_soon(url: str) -> None:
    time.sleep(1.2)
    webbrowser.open(url)


def main() -> None:
    port = int(os.environ.get("VEILBOX_PORT", "18420"))
    host = os.environ.get("VEILBOX_HOST", "127.0.0.1")
    url = f"http://{host}:{port}"
    if os.environ.get("VEILBOX_NO_OPEN", "0") != "1":
        threading.Thread(target=_open_browser_soon, args=(url,), daemon=True).start()
    print(f"[VeilBox] Starting Privacy Sandbox Controller at {url}")
    uvicorn.run("backend.main:app", host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
