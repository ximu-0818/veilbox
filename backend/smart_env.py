"""Smart proxy port discovery & exit-IP-driven coherent environment synthesizer."""

from __future__ import annotations

import asyncio
import random
import secrets
from typing import Any, Optional

from .launcher import test_proxy_connection
from .models import (
    BoxProfile,
    GeoMode,
    HardeningConfig,
    HardwareConfig,
    LocaleFontConfig,
    ProxyConfig,
    ProxyScheme,
    ProxyTestRequest,
    ProxyTestResult,
    TargetOS,
    TimezoneMode,
    WebRTCPolicy,
)
from .presets import FONT_PRESETS

COMMON_LOCAL_PROXIES: list[dict[str, Any]] = [
    {"label": "Clash / Mihomo 混合端口", "scheme": ProxyScheme.SOCKS5, "host": "127.0.0.1", "port": 7890},
    {"label": "Clash Verge Rev 混合端口", "scheme": ProxyScheme.SOCKS5, "host": "127.0.0.1", "port": 7897},
    {"label": "v2rayN SOCKS5 端口", "scheme": ProxyScheme.SOCKS5, "host": "127.0.0.1", "port": 10808},
    {"label": "v2rayN HTTP 端口", "scheme": ProxyScheme.HTTP, "host": "127.0.0.1", "port": 10809},
    {"label": "Clash 独立 SOCKS5", "scheme": ProxyScheme.SOCKS5, "host": "127.0.0.1", "port": 7891},
    {"label": "Sing-box / Nekoray SOCKS5", "scheme": ProxyScheme.SOCKS5, "host": "127.0.0.1", "port": 2080},
    {"label": "通用本地 SOCKS5 (1080)", "scheme": ProxyScheme.SOCKS5, "host": "127.0.0.1", "port": 1080},
    {"label": "通用本地 HTTP (8080)", "scheme": ProxyScheme.HTTP, "host": "127.0.0.1", "port": 8080},
]

# Country -> natural locale, accept-languages, default timezone fallback, and display info
COUNTRY_PROFILES: dict[str, dict[str, Any]] = {
    "US": {"name": "美国", "locale": "en-US", "accept": ["en-US", "en"], "tz": "America/Los_Angeles", "color": "#10b981"},
    "GB": {"name": "英国", "locale": "en-GB", "accept": ["en-GB", "en"], "tz": "Europe/London", "color": "#38bdf8"},
    "CA": {"name": "加拿大", "locale": "en-CA", "accept": ["en-CA", "en"], "tz": "America/Toronto", "color": "#10b981"},
    "AU": {"name": "澳大利亚", "locale": "en-AU", "accept": ["en-AU", "en"], "tz": "Australia/Sydney", "color": "#14b8a6"},
    "SG": {"name": "新加坡", "locale": "en-SG", "accept": ["en-SG", "en"], "tz": "Asia/Singapore", "color": "#06b6d4"},
    "DE": {"name": "德国", "locale": "de-DE", "accept": ["de-DE", "de", "en-US", "en"], "tz": "Europe/Berlin", "color": "#a78bfa"},
    "NL": {"name": "荷兰", "locale": "nl-NL", "accept": ["nl-NL", "nl", "en-US", "en"], "tz": "Europe/Amsterdam", "color": "#8b5cf6"},
    "FR": {"name": "法国", "locale": "fr-FR", "accept": ["fr-FR", "fr", "en-US", "en"], "tz": "Europe/Paris", "color": "#6366f1"},
    "CH": {"name": "瑞士", "locale": "de-CH", "accept": ["de-CH", "de", "en-US", "en"], "tz": "Europe/Zurich", "color": "#a78bfa"},
    "IE": {"name": "爱尔兰", "locale": "en-IE", "accept": ["en-IE", "en"], "tz": "Europe/Dublin", "color": "#10b981"},
    "SE": {"name": "瑞典", "locale": "sv-SE", "accept": ["sv-SE", "sv", "en-US", "en"], "tz": "Europe/Stockholm", "color": "#38bdf8"},
    "JP": {"name": "日本", "locale": "ja-JP", "accept": ["ja-JP", "ja", "en-US", "en"], "tz": "Asia/Tokyo", "color": "#f43f5e"},
    "KR": {"name": "韩国", "locale": "ko-KR", "accept": ["ko-KR", "ko", "en-US", "en"], "tz": "Asia/Seoul", "color": "#ec4899"},
    "TW": {"name": "台湾", "locale": "en-US", "accept": ["en-US", "en"], "tz": "Asia/Taipei", "color": "#f59e0b"},
    "HK": {"name": "香港", "locale": "en-US", "accept": ["en-US", "en"], "tz": "Asia/Hong_Kong", "color": "#f59e0b"},
}


async def _is_tcp_port_open(host: str, port: int, timeout: float = 0.25) -> bool:
    try:
        reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=timeout)
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass
        return True
    except Exception:
        return False


async def scan_local_proxies() -> list[dict[str, Any]]:
    """Probe localhost for running proxy clients (Clash, v2rayN, Sing-box, etc.)."""
    tasks = [_is_tcp_port_open(item["host"], item["port"]) for item in COMMON_LOCAL_PROXIES]
    results = await asyncio.gather(*tasks)
    found: list[dict[str, Any]] = []
    for item, is_open in zip(COMMON_LOCAL_PROXIES, results):
        if is_open:
            found.append(
                {
                    "label": item["label"],
                    "scheme": item["scheme"].value,
                    "host": item["host"],
                    "port": item["port"],
                }
            )
    return found


def synthesize_coherent_box(
    *,
    box_id: str,
    proxy_req: ProxyTestRequest,
    proxy_result: ProxyTestResult,
    target_os: TargetOS = TargetOS.WINDOWS,
    prefer_english: bool = True,
    ephemeral: bool = False,
    custom_name: str = "",
    server_port: int = 18420,
) -> BoxProfile:
    """Create a 100%-coherent A+ BoxProfile aligned with the detected proxy exit IP."""
    cc = (proxy_result.country_code or "US").upper()
    meta = COUNTRY_PROFILES.get(
        cc,
        {
            "name": proxy_result.country or cc,
            "locale": "en-US",
            "accept": ["en-US", "en"],
            "tz": proxy_result.timezone or "UTC",
            "color": "#10b981",
        },
    )

    tz = proxy_result.timezone or meta["tz"] or "UTC"

    if prefer_english:
        # Keep natural English locale matching region if English-speaking, else clean en-US
        if meta["locale"].startswith("en-"):
            primary_locale = meta["locale"]
            accept_languages = list(meta["accept"])
        else:
            primary_locale = "en-US"
            accept_languages = ["en-US", "en"]
    else:
        primary_locale = meta["locale"]
        accept_languages = list(meta["accept"])

    # Choose OS-consistent font preset with zero CJK host leakage
    if target_os == TargetOS.MACOS:
        font_preset = "macos_us"
        sw, sh, vw, vh, dpr = 2560, 1600, 1440, 900, 2.0
    elif target_os == TargetOS.LINUX:
        font_preset = "linux_en"
        sw, sh, vw, vh, dpr = 1920, 1080, 1366, 768, 1.0
    else:
        font_preset = "win11_jp" if primary_locale.startswith("ja") else "win11_us"
        sw, sh, vw, vh, dpr = 1920, 1080, 1440, 900, 1.0

    # Slight city-level coordinate jitter (~2 km) so it doesn't pin exact datacenter coords
    lat = proxy_result.latitude
    lon = proxy_result.longitude
    if lat is not None and lon is not None:
        lat = round(float(lat) + random.uniform(-0.02, 0.02), 4)
        lon = round(float(lon) + random.uniform(-0.02, 0.02), 4)

    city_part = proxy_result.city or proxy_result.region or cc
    auto_name = custom_name.strip() or f"{meta['name']} · {city_part}"
    if ephemeral and not custom_name.strip():
        auto_name = f"{meta['name']} · {city_part} (临时会话)"

    proxy_cfg = ProxyConfig(
        scheme=proxy_req.scheme,
        host=proxy_req.host,
        port=proxy_req.port,
        username=proxy_req.username,
        password=proxy_req.password,
        kill_switch=True,
        force_remote_dns=True,
        disable_doh_bypass=True,
        disable_dns_prefetch=True,
        disable_ipv6=True,
        webrtc_policy=WebRTCPolicy.BLOCK,
        webrtc_spoof_ip=proxy_result.exit_ip or "",
        block_localhost_probe=True,
    )

    locale_font_cfg = LocaleFontConfig(
        timezone_mode=TimezoneMode.MANUAL,
        timezone=tz,
        primary_locale=primary_locale,
        accept_languages=accept_languages,
        geo_mode=GeoMode.BLOCK,
        latitude=lat,
        longitude=lon,
        accuracy=50.0,
        block_host_fonts=True,
        font_preset=font_preset,
        allowed_fonts=list(FONT_PRESETS[font_preset]["fonts"]),
        font_spacing_noise=True,
    )

    hw_cfg = HardwareConfig(
        target_os=target_os,
        screen_width=sw,
        screen_height=sh,
        viewport_width=vw,
        viewport_height=vh,
        device_pixel_ratio=dpr,
        hardware_concurrency=8,
        device_memory=8,
        webgl_enabled=True,
        canvas_anti_fp=True,
        audio_anti_fp=True,
        identity_seed=secrets.token_hex(8),
    )

    notes = (
        f"根据代理出口 {proxy_result.exit_ip} ({proxy_result.country_code} / {city_part} / {proxy_result.isp}) "
        f"自动生成的自洽隐私环境：时区 {tz}、语言 {primary_locale}、{font_preset} 无中文字体白名单。"
    )

    return BoxProfile(
        id=box_id,
        name=auto_name,
        tag=f"{cc}-{target_os.value.upper()}",
        color=meta["color"],
        notes=notes,
        ephemeral=ephemeral,
        startup_urls=[f"http://127.0.0.1:{server_port}/search?box_id={box_id}"],
        proxy=proxy_cfg,
        locale_font=locale_font_cfg,
        hardware=hw_cfg,
        hardening=HardeningConfig(),
        last_proxy_check=proxy_result.model_dump(mode="json"),
    )


async def auto_detect_and_probe(
    proxy_req: Optional[ProxyTestRequest] = None,
) -> dict[str, Any]:
    """Either probe a specified proxy or discover the first working local proxy and inspect its exit IP."""
    detected_ports = await scan_local_proxies()

    if proxy_req is not None:
        result = await test_proxy_connection(proxy_req)
        return {
            "detected_local_proxies": detected_ports,
            "selected_proxy": proxy_req.model_dump(mode="json"),
            "probe": result.model_dump(mode="json"),
        }

    for candidate in detected_ports:
        req = ProxyTestRequest(
            scheme=ProxyScheme(candidate["scheme"]),
            host=candidate["host"],
            port=int(candidate["port"]),
        )
        res = await test_proxy_connection(req)
        if res.ok:
            return {
                "detected_local_proxies": detected_ports,
                "selected_proxy": req.model_dump(mode="json"),
                "probe": res.model_dump(mode="json"),
            }

    return {
        "detected_local_proxies": detected_ports,
        "selected_proxy": None,
        "probe": ProxyTestResult(
            ok=False,
            error=(
                "未自动探测到可用的本机代理端口（已扫描 7890/7897/10808/10809/1080/2080），"
                "请手动输入代理地址与端口。"
            ),
        ).model_dump(mode="json"),
    }
