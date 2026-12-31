"""VeilBox FastAPI backend — REST API, live audit, proxy test, kernel status, and self-test page."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel

from .auditor import audit_box
from .hardening import compile_launch_preview
from .launcher import BoxLauncher, get_kernel_status, kernel_installer, test_proxy_connection
from .models import (
    BoxCreateRequest,
    BoxProfile,
    BoxUpdateRequest,
    ProxyScheme,
    ProxyTestRequest,
    TargetOS,
)
from .paths import get_backend_resource_dir, get_data_dir
from .presets import FONT_PRESETS, LOCALE_CATALOG, PRESETS, TIMEZONE_CATALOG
from .smart_env import auto_detect_and_probe, synthesize_coherent_box
from .storage import BoxStorage

RESOURCE_DIR = get_backend_resource_dir()
DATA_DIR = get_data_dir()
STATIC_DIR = RESOURCE_DIR / "static"
SELF_TEST_HTML = RESOURCE_DIR / "self_test.html"
SEARCH_HOME_HTML = RESOURCE_DIR / "search_home.html"
SERVER_PORT = int(os.environ.get("VEILBOX_PORT", "18420"))

# Desktop window bridge callbacks (populated by desktop_app.py when running as EXE)
WINDOW_HOOKS: dict[str, Any] = {
    "focus": None,
    "minimize": None,
}

storage = BoxStorage(DATA_DIR, server_port=SERVER_PORT)
launcher = BoxLauncher(storage, server_port=SERVER_PORT)


def _restore_launcher_when_idle() -> None:
    fn = WINDOW_HOOKS.get("focus")
    if callable(fn):
        fn()


launcher.on_all_closed = _restore_launcher_when_idle


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    await launcher.stop_all()


app = FastAPI(
    title="VeilBox Privacy Sandbox Controller",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _enrich_box(box: BoxProfile) -> dict[str, Any]:
    return {
        "box": box.model_dump(mode="json"),
        "audit": audit_box(box).model_dump(mode="json"),
        "runtime": launcher.get_status(box.id).model_dump(mode="json"),
        "disk_bytes": storage.profile_disk_size_bytes(box.id),
    }


# ------------------------------------------------------------------
# System & Catalogs
# ------------------------------------------------------------------
@app.get("/api/system/status")
async def api_system_status() -> dict[str, Any]:
    return {
        "kernel": get_kernel_status(),
        "server_port": SERVER_PORT,
        "data_dir": str(DATA_DIR),
        "running_count": sum(1 for s in launcher.sessions.values() if not s.closed),
        "total_boxes": len(storage.list_boxes()),
        "events": launcher.event_log[-40:],
    }


@app.post("/api/system/install-kernel")
async def api_install_kernel() -> dict[str, Any]:
    return kernel_installer.start_install()


@app.post("/api/system/focus-launcher")
async def api_focus_launcher() -> dict[str, Any]:
    fn = WINDOW_HOOKS.get("focus")
    if callable(fn):
        fn()
        return {"ok": True}
    return {"ok": False, "detail": "Not running in desktop window mode"}


@app.post("/api/system/minimize-launcher")
async def api_minimize_launcher() -> dict[str, Any]:
    fn = WINDOW_HOOKS.get("minimize")
    if callable(fn):
        fn()
        return {"ok": True}
    return {"ok": False}


class AutoGenerateRequest(BaseModel):
    scheme: ProxyScheme = ProxyScheme.SOCKS5
    host: str = "127.0.0.1"
    port: int = 7890
    username: str = ""
    password: str = ""
    target_os: TargetOS = TargetOS.WINDOWS
    prefer_english: bool = True
    ephemeral: bool = False
    name: str = ""
    launch_immediately: bool = False


@app.post("/api/proxy/auto-detect")
async def api_proxy_auto_detect(req: ProxyTestRequest | None = None) -> dict[str, Any]:
    return await auto_detect_and_probe(req)


@app.post("/api/boxes/auto-generate")
async def api_auto_generate_box(req: AutoGenerateRequest) -> dict[str, Any]:
    import secrets

    proxy_req = ProxyTestRequest(
        scheme=req.scheme,
        host=req.host,
        port=req.port,
        username=req.username,
        password=req.password,
    )
    probe = await test_proxy_connection(proxy_req)
    if not probe.ok:
        raise HTTPException(
            status_code=400,
            detail=f"无法通过代理 {req.scheme.value}://{req.host}:{req.port} 获取出口 IP：{probe.error}",
        )
    box_id = "box_" + secrets.token_hex(4)
    box = synthesize_coherent_box(
        box_id=box_id,
        proxy_req=proxy_req,
        proxy_result=probe,
        target_os=req.target_os,
        prefer_english=req.prefer_english,
        ephemeral=req.ephemeral,
        custom_name=req.name,
        server_port=SERVER_PORT,
    )
    storage.save(box)
    if req.launch_immediately:
        try:
            await launcher.launch(box)
            fn = WINDOW_HOOKS.get("minimize")
            if callable(fn):
                fn()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _enrich_box(box)


@app.post("/api/boxes/seed-presets")
async def api_seed_presets() -> dict[str, Any]:
    added = storage.seed_missing_presets()
    return {
        "added_count": len(added),
        "boxes": [_enrich_box(b) for b in storage.list_boxes()],
    }


@app.get("/api/catalogs")
async def api_catalogs() -> dict[str, Any]:
    presets_summary = [
        {
            "id": pid,
            "title": meta["title"],
            "description": meta["description"],
            "tag": meta["tag"],
            "color": meta["color"],
            "ephemeral": meta["ephemeral"],
            "target_os": meta["hardware"].target_os.value,
            "timezone": meta["locale_font"].timezone,
            "locale": meta["locale_font"].primary_locale,
        }
        for pid, meta in PRESETS.items()
    ]
    return {
        "presets": presets_summary,
        "font_presets": FONT_PRESETS,
        "timezones": TIMEZONE_CATALOG,
        "locales": LOCALE_CATALOG,
    }


# ------------------------------------------------------------------
# Box CRUD
# ------------------------------------------------------------------
@app.get("/api/boxes")
async def api_list_boxes() -> list[dict[str, Any]]:
    return [_enrich_box(b) for b in storage.list_boxes()]


@app.post("/api/boxes")
async def api_create_box(req: BoxCreateRequest) -> dict[str, Any]:
    box = storage.create(req)
    return _enrich_box(box)


@app.get("/api/boxes/{box_id}")
async def api_get_box(box_id: str) -> dict[str, Any]:
    box = storage.get(box_id)
    if not box:
        raise HTTPException(status_code=404, detail="Box not found")
    return _enrich_box(box)


@app.put("/api/boxes/{box_id}")
async def api_update_box(box_id: str, req: BoxUpdateRequest) -> dict[str, Any]:
    box = storage.update(box_id, req)
    if not box:
        raise HTTPException(status_code=404, detail="Box not found")
    return _enrich_box(box)


@app.delete("/api/boxes/{box_id}")
async def api_delete_box(box_id: str) -> dict[str, Any]:
    await launcher.stop(box_id)
    ok = storage.delete(box_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Box not found")
    return {"deleted": True, "box_id": box_id}


@app.post("/api/boxes/{box_id}/clone")
async def api_clone_box(box_id: str) -> dict[str, Any]:
    cloned = storage.clone(box_id)
    if not cloned:
        raise HTTPException(status_code=404, detail="Box not found")
    return _enrich_box(cloned)


@app.post("/api/boxes/{box_id}/regenerate-seed")
async def api_regenerate_seed(box_id: str) -> dict[str, Any]:
    box = storage.regenerate_seed(box_id)
    if not box:
        raise HTTPException(status_code=404, detail="Box not found")
    return _enrich_box(box)


@app.post("/api/boxes/{box_id}/wipe")
async def api_wipe_box(box_id: str) -> dict[str, Any]:
    box = storage.get(box_id)
    if not box:
        raise HTTPException(status_code=404, detail="Box not found")
    await launcher.stop(box_id)
    storage.wipe_profile_data(box_id)
    return _enrich_box(box)


@app.get("/api/boxes/{box_id}/compiled-config")
async def api_compiled_config(box_id: str) -> dict[str, Any]:
    box = storage.get(box_id)
    if not box:
        raise HTTPException(status_code=404, detail="Box not found")
    sess = launcher.sessions.get(box_id)
    bridge_port = sess.bridge.listen_port if (sess and not sess.closed and sess.bridge) else None
    return compile_launch_preview(box, bridge_port=bridge_port)


# ------------------------------------------------------------------
# Runtime Launch / Stop & Proxy Testing
# ------------------------------------------------------------------
@app.post("/api/boxes/{box_id}/launch")
async def api_launch_box(box_id: str, minimize_launcher: bool = False) -> dict[str, Any]:
    box = storage.get(box_id)
    if not box:
        raise HTTPException(status_code=404, detail="Box not found")
    try:
        await launcher.launch(box)
        if minimize_launcher:
            fn = WINDOW_HOOKS.get("minimize")
            if callable(fn):
                fn()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _enrich_box(box)


@app.post("/api/boxes/{box_id}/burn-relaunch")
async def api_burn_relaunch(box_id: str) -> dict[str, Any]:
    box = storage.get(box_id)
    if not box:
        raise HTTPException(status_code=404, detail="Box not found")
    await launcher.stop(box_id)
    storage.wipe_profile_data(box_id)
    fresh = storage.regenerate_seed(box_id) or box
    await launcher.launch(fresh)
    return _enrich_box(fresh)


@app.post("/api/boxes/{box_id}/stop")
async def api_stop_box(box_id: str) -> dict[str, Any]:
    box = storage.get(box_id)
    if not box:
        raise HTTPException(status_code=404, detail="Box not found")
    await launcher.stop(box_id)
    return _enrich_box(box)


@app.post("/api/proxy/test")
async def api_test_proxy(req: ProxyTestRequest, box_id: str | None = None) -> dict[str, Any]:
    result = await test_proxy_connection(req)
    data = result.model_dump(mode="json")
    if box_id:
        box = storage.get(box_id)
        if box:
            box.last_proxy_check = data
            storage.save(box)
    return data


# ------------------------------------------------------------------
# Built-in Privacy & Fingerprint Self-Test Page (Served Inside Boxes)
# ------------------------------------------------------------------
@app.get("/search", response_class=HTMLResponse)
async def search_home_page() -> HTMLResponse:
    return HTMLResponse(SEARCH_HOME_HTML.read_text(encoding="utf-8"))


@app.get("/self-test", response_class=HTMLResponse)
async def self_test_page() -> HTMLResponse:
    return HTMLResponse(SELF_TEST_HTML.read_text(encoding="utf-8"))


@app.get("/api/self-test-headers")
async def self_test_headers(request: Request) -> dict[str, Any]:
    return {
        "user_agent": request.headers.get("user-agent", ""),
        "accept_language": request.headers.get("accept-language", ""),
        "sec_fetch_site": request.headers.get("sec-fetch-site", ""),
        "dnt": request.headers.get("dnt", ""),
        "sec_gpc": request.headers.get("sec-gpc", ""),
        "all_headers": dict(request.headers),
    }


# ------------------------------------------------------------------
# Serve Built React Frontend SPA (when built into backend/static)
# ------------------------------------------------------------------
if STATIC_DIR.exists():
    assets_dir = STATIC_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str) -> Any:
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = STATIC_DIR / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        index_file = STATIC_DIR / "index.html"
        if index_file.is_file():
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend not built yet")
