"""Camoucat/Camoufox privacy box runtime lifecycle manager & proxy verification."""

from __future__ import annotations

import asyncio
import shutil
import tempfile
import threading
import time
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import httpx

from .browser_theme import inject_browser_skin
from .hardening import compile_camoufox_config, compile_firefox_prefs, resolve_font_list
from .models import (
    BoxProfile,
    GeoMode,
    ProxyScheme,
    ProxyTestRequest,
    ProxyTestResult,
    RuntimeStatus,
    TimezoneMode,
    WebRTCPolicy,
)
from .proxy_bridge import LocalProxyBridge
from .storage import BoxStorage


class KernelInstaller:
    """Runs `camoucat` browser binary + GeoIP fetch in a background thread for EXE users."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.installing: bool = False
        self.status_message: str = ""
        self.error: str = ""

    def start_install(self) -> dict[str, Any]:
        with self._lock:
            if self.installing:
                return self.state()
            self.installing = True
            self.status_message = "正在下载 Camoucat 隐私内核与 GeoIP 数据库（首次约 1.8 GB）…"
            self.error = ""
            threading.Thread(target=self._run, name="veilbox-kernel-fetch", daemon=True).start()
            return self.state()

    def _run(self) -> None:
        try:
            from camoucat.pkgman import PKGMAN

            PKGMAN.install()
            try:
                from camoucore.locale import download_mmdb

                download_mmdb()
            except Exception:
                pass
            with self._lock:
                self.status_message = "Camoucat 隐私内核安装完成！"
                self.error = ""
        except Exception as exc:
            with self._lock:
                self.error = f"{type(exc).__name__}: {exc}"
                self.status_message = "隐私内核下载失败"
        finally:
            with self._lock:
                self.installing = False

    def state(self) -> dict[str, Any]:
        return {
            "installing": self.installing,
            "message": self.status_message,
            "error": self.error,
        }


kernel_installer = KernelInstaller()


def get_kernel_status() -> dict[str, Any]:
    """Check whether the Camoucat/Camoufox C++ browser binary is installed locally."""
    install_state = kernel_installer.state()
    try:
        import camoucat.pkgman as pm

        ver = pm.installed_verstr()
        path = str(pm.camoucat_path()) if hasattr(pm, "camoucat_path") else ""
        return {
            "installed": True,
            "version": str(ver),
            "path": path,
            "engine": "Camoucat / Camoufox (C++ Privacy Firefox)",
            "error": "",
            "installing": install_state["installing"],
            "install_message": install_state["message"],
        }
    except Exception as exc:
        return {
            "installed": False,
            "version": "",
            "path": "",
            "engine": "Camoucat / Camoufox (C++ Privacy Firefox)",
            "error": install_state["error"] or str(exc),
            "installing": install_state["installing"],
            "install_message": install_state["message"],
        }


def _build_httpx_proxy_url(req: ProxyTestRequest) -> Optional[str]:
    if req.scheme in {ProxyScheme.DIRECT, ProxyScheme.BLOCK_ALL}:
        return None
    auth = ""
    if req.username:
        u = urllib.parse.quote(req.username, safe="")
        p = urllib.parse.quote(req.password, safe="")
        auth = f"{u}:{p}@"
    scheme = "socks5" if req.scheme == ProxyScheme.SOCKS5 else req.scheme.value
    return f"{scheme}://{auth}{req.host}:{req.port}"


async def test_proxy_connection(req: ProxyTestRequest) -> ProxyTestResult:
    """Test proxy connectivity and retrieve exit IP, country, ISP, and timezone."""
    if req.scheme == ProxyScheme.BLOCK_ALL:
        return ProxyTestResult(ok=True, exit_ip="OFFLINE (BLOCK_ALL)", country="Isolated")

    proxy_url = _build_httpx_proxy_url(req)
    start = time.perf_counter()

    endpoints = [
        ("https://ipwho.is/", "ipwhois"),
        ("http://ip-api.com/json/?fields=status,message,country,countryCode,regionName,city,isp,timezone,lat,lon,query", "ipapi"),
    ]
    last_err = ""
    try:
        async with httpx.AsyncClient(
            proxy=proxy_url,
            timeout=12.0,
            follow_redirects=True,
        ) as client:
            for url, kind in endpoints:
                try:
                    resp = await client.get(url)
                    if resp.status_code != 200:
                        last_err = f"HTTP {resp.status_code} from {url}"
                        continue
                    data = resp.json()
                    latency_ms = int((time.perf_counter() - start) * 1000)

                    if kind == "ipwhois" and data.get("success", True):
                        tz_obj = data.get("timezone") or {}
                        tz_id = tz_obj.get("id", "") if isinstance(tz_obj, dict) else str(tz_obj)
                        conn = data.get("connection") or {}
                        return ProxyTestResult(
                            ok=True,
                            exit_ip=str(data.get("ip", "")),
                            country=str(data.get("country", "")),
                            country_code=str(data.get("country_code", "")),
                            region=str(data.get("region", "")),
                            city=str(data.get("city", "")),
                            isp=str(conn.get("isp", "") or conn.get("org", "")),
                            timezone=tz_id,
                            latitude=data.get("latitude"),
                            longitude=data.get("longitude"),
                            latency_ms=latency_ms,
                        )

                    if kind == "ipapi" and data.get("status") == "success":
                        return ProxyTestResult(
                            ok=True,
                            exit_ip=str(data.get("query", "")),
                            country=str(data.get("country", "")),
                            country_code=str(data.get("countryCode", "")),
                            region=str(data.get("regionName", "")),
                            city=str(data.get("city", "")),
                            isp=str(data.get("isp", "")),
                            timezone=str(data.get("timezone", "")),
                            latitude=data.get("lat"),
                            longitude=data.get("lon"),
                            latency_ms=latency_ms,
                        )
                except Exception as exc:
                    last_err = str(exc)
    except Exception as exc:
        last_err = str(exc)

    return ProxyTestResult(ok=False, error=last_err or "Unable to reach proxy test endpoint")


@dataclass
class RunningBoxSession:
    box_id: str
    ephemeral: bool
    started_at: str
    user_data_dir: Path
    bridge: Optional[LocalProxyBridge] = None
    stop_event: asyncio.Event = field(default_factory=asyncio.Event)
    task: Optional[asyncio.Task[None]] = None
    last_error: str = ""
    closed: bool = False


class BoxLauncher:
    """Manages launching, monitoring, and cleanly tearing down Camoucat privacy boxes."""

    def __init__(self, storage: BoxStorage, server_port: int = 18420) -> None:
        self.storage = storage
        self.server_port = server_port
        self.sessions: dict[str, RunningBoxSession] = {}
        self.event_log: list[dict[str, str]] = []
        self.on_all_closed: Optional[Any] = None

    def _log(self, box_id: str, level: str, message: str) -> None:
        self.event_log.append(
            {
                "ts": datetime.now(timezone.utc).isoformat(),
                "box_id": box_id,
                "level": level,
                "message": message,
            }
        )
        if len(self.event_log) > 200:
            del self.event_log[: len(self.event_log) - 200]

    def get_status(self, box_id: str) -> RuntimeStatus:
        sess = self.sessions.get(box_id)
        if not sess or sess.closed:
            return RuntimeStatus(
                box_id=box_id,
                running=False,
                last_error=sess.last_error if sess else "",
            )
        return RuntimeStatus(
            box_id=box_id,
            running=True,
            bridge_port=sess.bridge.listen_port if sess.bridge else None,
            started_at=sess.started_at,
            ephemeral=sess.ephemeral,
            proxied_connections=sess.bridge.stats.proxied_connections if sess.bridge else 0,
            blocked_connections=sess.bridge.stats.blocked_connections if sess.bridge else 0,
            last_error=sess.last_error or (sess.bridge.stats.last_error if sess.bridge else ""),
        )

    def list_statuses(self) -> dict[str, RuntimeStatus]:
        return {bid: self.get_status(bid) for bid in list(self.sessions.keys())}

    async def launch(self, box: BoxProfile) -> RuntimeStatus:
        existing = self.sessions.get(box.id)
        if existing and not existing.closed:
            return self.get_status(box.id)

        kernel = get_kernel_status()
        if not kernel["installed"]:
            raise RuntimeError(
                f"Camoucat 隐私内核尚未安装完成，请稍候或运行 `camoucat fetch`。详情：{kernel['error']}"
            )

        if box.ephemeral:
            user_data_dir = Path(
                tempfile.mkdtemp(prefix=f"veilbox_{box.id}_", dir=self.storage.ephemeral_dir)
            )
        else:
            user_data_dir = self.storage.profile_dir(box.id)

        bridge: Optional[LocalProxyBridge] = None
        bridge_port: Optional[int] = None
        if box.proxy.scheme != ProxyScheme.DIRECT:
            bridge = LocalProxyBridge(
                proxy_config=box.proxy,
                allowed_local_port=self.server_port,
            )
            bridge_port = await bridge.start()

        session = RunningBoxSession(
            box_id=box.id,
            ephemeral=box.ephemeral,
            started_at=datetime.now(timezone.utc).isoformat(),
            user_data_dir=user_data_dir,
            bridge=bridge,
        )
        self.sessions[box.id] = session

        ready_event = asyncio.Event()
        launch_error: list[str] = []

        session.task = asyncio.create_task(
            self._run_session(box, session, bridge_port, ready_event, launch_error)
        )

        # Wait briefly so immediate launch errors (e.g., invalid options) surface to API caller
        await asyncio.wait_for(ready_event.wait(), timeout=30.0)
        if launch_error:
            raise RuntimeError(launch_error[0])
        return self.get_status(box.id)

    async def _run_session(
        self,
        box: BoxProfile,
        session: RunningBoxSession,
        bridge_port: Optional[int],
        ready_event: asyncio.Event,
        launch_error: list[str],
    ) -> None:
        from camoucat.async_api import AsyncCamoucat
        from camoucat.fingerprints import Screen

        self._log(box.id, "info", f"Launching box '{box.name}' (ephemeral={box.ephemeral})")
        try:
            # Inject VeilBox minimalist dark browser chrome (userChrome.css) into this profile
            inject_browser_skin(session.user_data_dir, box)

            camou_cfg = compile_camoufox_config(box)
            ff_prefs = compile_firefox_prefs(box, bridge_port=bridge_port)
            # Point home button / startup homepage cleanly to VeilBox private search portal
            search_home = f"http://127.0.0.1:{self.server_port}/search?box_id={box.id}"
            ff_prefs.setdefault("browser.startup.homepage", search_home)
            fonts = resolve_font_list(box)

            use_geoip = (
                box.proxy.scheme not in {ProxyScheme.DIRECT, ProxyScheme.BLOCK_ALL}
                and (
                    box.locale_font.timezone_mode == TimezoneMode.AUTO_GEOIP
                    or box.locale_font.geo_mode == GeoMode.AUTO_GEOIP
                )
            )
            if use_geoip:
                # Let Camoucat derive timezone/geolocation cleanly from exit IP without conflict
                if box.locale_font.timezone_mode == TimezoneMode.AUTO_GEOIP:
                    camou_cfg.pop("timezone", None)
                if box.locale_font.geo_mode == GeoMode.AUTO_GEOIP:
                    camou_cfg.pop("geolocation:latitude", None)
                    camou_cfg.pop("geolocation:longitude", None)
                    camou_cfg.pop("geolocation:accuracy", None)

            kwargs: dict[str, Any] = {
                "headless": False,
                "persistent_context": True,
                "user_data_dir": str(session.user_data_dir),
                "os": box.hardware.target_os.value,
                "locale": box.locale_font.accept_languages or [box.locale_font.primary_locale],
                "block_webrtc": box.proxy.webrtc_policy == WebRTCPolicy.BLOCK,
                "block_webgl": not box.hardware.webgl_enabled,
                "block_images": box.hardening.block_images,
                "canvas_noise": box.hardware.canvas_anti_fp,
                "humanize": box.hardware.humanize_input,
                "screen": Screen(
                    min_width=box.hardware.screen_width,
                    max_width=box.hardware.screen_width,
                    min_height=box.hardware.screen_height,
                    max_height=box.hardware.screen_height,
                ),
                "window": (box.hardware.viewport_width, box.hardware.viewport_height),
                "config": camou_cfg,
                "firefox_user_prefs": ff_prefs,
                "i_know_what_im_doing": True,
                "enable_cache": not box.ephemeral,
            }

            if box.locale_font.block_host_fonts and fonts:
                kwargs["fonts"] = fonts
                kwargs["custom_fonts_only"] = True

            if box.hardware.webgl_enabled and box.hardware.webgl_vendor and box.hardware.webgl_renderer:
                kwargs["webgl_config"] = (box.hardware.webgl_vendor, box.hardware.webgl_renderer)

            if bridge_port is not None and box.proxy.scheme != ProxyScheme.DIRECT:
                kwargs["proxy"] = {"server": f"socks5://127.0.0.1:{bridge_port}"}
                if box.proxy.force_remote_dns:
                    kwargs["proxy_dns"] = "exit"

            kwargs["geoip"] = bool(use_geoip)

            async with AsyncCamoucat(**kwargs) as context:
                close_event = asyncio.Event()
                context.on("close", lambda _ctx=None: close_event.set())

                urls = [u.strip() for u in box.startup_urls if u.strip()]
                if not urls:
                    urls = [search_home]
                else:
                    # Keep dynamic port synced if EXE fell back to an ephemeral local port
                    urls = [
                        u.replace("127.0.0.1:18420", f"127.0.0.1:{self.server_port}")
                        for u in urls
                    ]
                if urls:
                    existing_pages = context.pages
                    first_page = existing_pages[0] if existing_pages else await context.new_page()
                    for idx, url in enumerate(urls):
                        target_page = first_page if idx == 0 else await context.new_page()
                        # Navigate asynchronously so slow proxies don't block readiness
                        asyncio.create_task(self._safe_goto(target_page, url, box.id))

                ready_event.set()
                self._log(
                    box.id,
                    "info",
                    f"Box '{box.name}' running (bridge=127.0.0.1:{bridge_port or 'DIRECT'})",
                )

                # Wait until user closes the browser window OR stop() is requested
                stop_wait = asyncio.create_task(session.stop_event.wait())
                close_wait = asyncio.create_task(close_event.wait())
                done, pending = await asyncio.wait(
                    {stop_wait, close_wait},
                    return_when=asyncio.FIRST_COMPLETED,
                )
                for p_task in pending:
                    p_task.cancel()

        except Exception as exc:
            err_msg = f"{type(exc).__name__}: {exc}"
            session.last_error = err_msg
            self._log(box.id, "error", f"Box '{box.name}' failed: {err_msg}")
            if not ready_event.is_set():
                launch_error.append(err_msg)
                ready_event.set()
        finally:
            session.closed = True
            if session.bridge is not None:
                await session.bridge.stop()
            if session.ephemeral and session.user_data_dir.exists():
                shutil.rmtree(session.user_data_dir, ignore_errors=True)
                self._log(box.id, "info", f"Ephemeral box '{box.name}' wiped on exit")
            else:
                self._log(box.id, "info", f"Box '{box.name}' stopped cleanly")
            if not any(not s.closed for s in self.sessions.values()) and callable(self.on_all_closed):
                try:
                    self.on_all_closed()
                except Exception:
                    pass

    async def _safe_goto(self, page: Any, url: str, box_id: str) -> None:
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        except Exception as exc:
            self._log(box_id, "warn", f"Initial navigation to {url} ended with: {exc}")

    async def stop(self, box_id: str) -> RuntimeStatus:
        sess = self.sessions.get(box_id)
        if not sess or sess.closed:
            return self.get_status(box_id)
        sess.stop_event.set()
        if sess.task:
            try:
                await asyncio.wait_for(sess.task, timeout=10.0)
            except Exception:
                sess.task.cancel()
        return self.get_status(box_id)

    async def stop_all(self) -> None:
        for bid in list(self.sessions.keys()):
            await self.stop(bid)
