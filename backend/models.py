from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class ProxyScheme(str, Enum):
    DIRECT = "direct"
    SOCKS5 = "socks5"
    HTTP = "http"
    HTTPS = "https"
    BLOCK_ALL = "block_all"


class WebRTCPolicy(str, Enum):
    BLOCK = "block"          # Completely disable WebRTC (media.peerconnection.enabled = false)
    SPOOF = "spoof"          # Camoufox native WebRTC IP spoofing to match exit IP
    PROXY_ONLY = "proxy_only"  # Disable non-proxied UDP


class TimezoneMode(str, Enum):
    MANUAL = "manual"
    AUTO_GEOIP = "auto_geoip"


class GeoMode(str, Enum):
    BLOCK = "block"
    MANUAL = "manual"
    AUTO_GEOIP = "auto_geoip"


class TargetOS(str, Enum):
    WINDOWS = "windows"
    MACOS = "macos"
    LINUX = "linux"


class ReferrerPolicy(str, Enum):
    NO_REFERRER = "no_referrer"
    STRICT_ORIGIN = "strict_origin"
    SAME_ORIGIN = "same_origin"


class ProxyConfig(BaseModel):
    scheme: ProxyScheme = ProxyScheme.SOCKS5
    host: str = "127.0.0.1"
    port: int = 7890
    username: str = ""
    password: str = ""
    kill_switch: bool = True
    force_remote_dns: bool = True
    disable_doh_bypass: bool = True
    disable_dns_prefetch: bool = True
    disable_ipv6: bool = True
    webrtc_policy: WebRTCPolicy = WebRTCPolicy.BLOCK
    webrtc_spoof_ip: str = ""
    block_localhost_probe: bool = True


class LocaleFontConfig(BaseModel):
    timezone_mode: TimezoneMode = TimezoneMode.MANUAL
    timezone: str = "America/Los_Angeles"
    primary_locale: str = "en-US"
    accept_languages: list[str] = Field(default_factory=lambda: ["en-US", "en"])
    geo_mode: GeoMode = GeoMode.BLOCK
    latitude: Optional[float] = 34.0522
    longitude: Optional[float] = -118.2437
    accuracy: float = 50.0
    block_host_fonts: bool = True
    font_preset: str = "win11_us"
    allowed_fonts: list[str] = Field(default_factory=list)
    font_spacing_noise: bool = True


class HardwareConfig(BaseModel):
    target_os: TargetOS = TargetOS.WINDOWS
    screen_width: int = 1920
    screen_height: int = 1080
    viewport_width: int = 1440
    viewport_height: int = 900
    device_pixel_ratio: float = 1.0
    hardware_concurrency: int = 8
    device_memory: int = 8
    webgl_enabled: bool = True
    webgl_vendor: str = ""
    webgl_renderer: str = ""
    canvas_anti_fp: bool = True
    audio_anti_fp: bool = True
    humanize_input: bool = False
    identity_seed: str = ""


class HardeningConfig(BaseModel):
    total_cookie_protection: bool = True      # dFPI (network.cookie.cookieBehavior = 5)
    strict_tracking_protection: bool = True
    https_only_mode: bool = True
    kill_telemetry: bool = True
    block_beacon_api: bool = True
    disable_battery_api: bool = True
    disable_gamepad_api: bool = True
    disable_sensors: bool = True
    disable_autofill: bool = True
    disable_clipboard_events: bool = False
    disable_service_workers: bool = False
    clear_cache_on_exit: bool = True
    resist_fingerprinting_extras: bool = False
    referrer_policy: ReferrerPolicy = ReferrerPolicy.STRICT_ORIGIN
    block_images: bool = False
    custom_camoufox_config: dict[str, Any] = Field(default_factory=dict)
    custom_firefox_prefs: dict[str, Any] = Field(default_factory=dict)


class BoxProfile(BaseModel):
    id: str
    name: str
    tag: str = "Privacy"
    color: str = "#10b981"
    notes: str = ""
    ephemeral: bool = False
    startup_urls: list[str] = Field(default_factory=lambda: ["http://127.0.0.1:18420/self-test"])
    proxy: ProxyConfig = Field(default_factory=ProxyConfig)
    locale_font: LocaleFontConfig = Field(default_factory=LocaleFontConfig)
    hardware: HardwareConfig = Field(default_factory=HardwareConfig)
    hardening: HardeningConfig = Field(default_factory=HardeningConfig)
    last_proxy_check: Optional[dict[str, Any]] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class BoxCreateRequest(BaseModel):
    name: str
    preset_id: Optional[str] = "us_west_clean"
    tag: Optional[str] = None
    color: Optional[str] = None
    notes: Optional[str] = None
    ephemeral: Optional[bool] = None
    proxy: Optional[ProxyConfig] = None
    locale_font: Optional[LocaleFontConfig] = None
    hardware: Optional[HardwareConfig] = None
    hardening: Optional[HardeningConfig] = None
    startup_urls: Optional[list[str]] = None


class BoxUpdateRequest(BaseModel):
    name: Optional[str] = None
    tag: Optional[str] = None
    color: Optional[str] = None
    notes: Optional[str] = None
    ephemeral: Optional[bool] = None
    startup_urls: Optional[list[str]] = None
    proxy: Optional[ProxyConfig] = None
    locale_font: Optional[LocaleFontConfig] = None
    hardware: Optional[HardwareConfig] = None
    hardening: Optional[HardeningConfig] = None


class AuditFinding(BaseModel):
    id: str
    severity: str  # "critical" | "warning" | "pass"
    category: str  # "dns" | "webrtc" | "locale" | "fonts" | "hardware" | "hardening"
    title: str
    detail: str
    suggestion: str = ""


class AuditReport(BaseModel):
    score: int
    grade: str  # "A+" | "A" | "B" | "C" | "D"
    critical_count: int
    warning_count: int
    pass_count: int
    findings: list[AuditFinding]


class ProxyTestRequest(BaseModel):
    scheme: ProxyScheme
    host: str
    port: int
    username: str = ""
    password: str = ""


class ProxyTestResult(BaseModel):
    ok: bool
    exit_ip: str = ""
    country: str = ""
    country_code: str = ""
    region: str = ""
    city: str = ""
    isp: str = ""
    timezone: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    latency_ms: int = 0
    error: str = ""


class RuntimeStatus(BaseModel):
    box_id: str
    running: bool
    pid: Optional[int] = None
    bridge_port: Optional[int] = None
    started_at: Optional[str] = None
    ephemeral: bool = False
    proxied_connections: int = 0
    blocked_connections: int = 0
    last_error: str = ""
