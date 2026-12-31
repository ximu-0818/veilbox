"""Compiles a BoxProfile into verified Camoufox C++ config + Firefox user_prefs.

Design principle: 100% transparent, zero hidden black-box overrides. Every compiled knob can be
inspected in the UI before launch and overridden via custom_camoufox_config / custom_firefox_prefs.
"""

from __future__ import annotations

import hashlib
from typing import Any, Optional

from .models import (
    BoxProfile,
    GeoMode,
    ProxyScheme,
    ReferrerPolicy,
    WebRTCPolicy,
)
from .presets import FONT_PRESETS


def _seed_to_int(seed: str, salt: str, modulo: int = 2_147_483_647) -> int:
    digest = hashlib.sha256(f"{seed}:{salt}".encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") % modulo


def _split_locale(locale_code: str) -> tuple[str, str]:
    clean = (locale_code or "en-US").replace("_", "-").strip()
    parts = [p for p in clean.split("-") if p]
    if len(parts) >= 2:
        return parts[0].lower(), parts[-1].upper()
    if len(parts) == 1:
        lang = parts[0].lower()
        default_region = {
            "en": "US",
            "de": "DE",
            "fr": "FR",
            "ja": "JP",
            "ko": "KR",
            "nl": "NL",
            "zh": "CN",
        }.get(lang, "US")
        return lang, default_region
    return "en", "US"


def resolve_font_list(box: BoxProfile) -> list[str]:
    lf = box.locale_font
    if lf.allowed_fonts:
        return [f.strip() for f in lf.allowed_fonts if f.strip()]
    preset = FONT_PRESETS.get(lf.font_preset)
    if preset:
        return list(preset["fonts"])
    return list(FONT_PRESETS["win11_us"]["fonts"])


def compile_firefox_prefs(
    box: BoxProfile,
    bridge_port: Optional[int] = None,
) -> dict[str, Any]:
    """Compile comprehensive Firefox about:config hardening + proxy + DNS shield preferences."""
    p = box.proxy
    h = box.hardening
    lf = box.locale_font
    prefs: dict[str, Any] = {}

    # ------------------------------------------------------------------
    # 1. Proxy & Zero-DNS-Leak Shield
    # ------------------------------------------------------------------
    if bridge_port is not None and p.scheme != ProxyScheme.DIRECT:
        # Force ALL browser traffic through our local SOCKS5 bridge
        prefs.update(
            {
                "network.proxy.type": 1,
                "network.proxy.socks": "127.0.0.1",
                "network.proxy.socks_port": int(bridge_port),
                "network.proxy.socks_version": 5,
                "network.proxy.socks_remote_dns": bool(p.force_remote_dns),
                "network.proxy.http": "",
                "network.proxy.http_port": 0,
                "network.proxy.ssl": "",
                "network.proxy.ssl_port": 0,
                "network.proxy.no_proxies_on": "",
                # Crucial: allow localhost requests to ALSO pass through our bridge so our bridge
                # can block arbitrary localhost port scanning while permitting only /self-test.
                "network.proxy.allow_hijacking_localhost": True,
                "network.proxy.failover_direct": False,
            }
        )
    elif p.scheme == ProxyScheme.DIRECT:
        prefs["network.proxy.type"] = 0

    if p.disable_doh_bypass:
        # Mode 5 = Off by choice (prevents Firefox bypassing SOCKS5 proxy via Cloudflare/NextDNS DoH)
        prefs["network.trr.mode"] = 5
        prefs["network.trr.default_provider_uri"] = ""

    if p.disable_dns_prefetch:
        prefs.update(
            {
                "network.dns.disablePrefetch": True,
                "network.dns.disablePrefetchFromHTTPS": True,
                "network.prefetch-next": False,
                "network.predictor.enabled": False,
                "network.predictor.enable-prefetch": False,
                "network.http.speculative-parallel-limit": 0,
                "browser.urlbar.speculativeConnect.enabled": False,
                "browser.places.speculativeConnect.enabled": False,
            }
        )

    if p.disable_ipv6:
        prefs["network.dns.disableIPv6"] = True

    # ------------------------------------------------------------------
    # 2. WebRTC Policy
    # ------------------------------------------------------------------
    if p.webrtc_policy == WebRTCPolicy.BLOCK:
        prefs.update(
            {
                "media.peerconnection.enabled": False,
                "media.peerconnection.ice.default_address_only": True,
                "media.peerconnection.ice.no_host": True,
                "media.peerconnection.ice.proxy_only_if_behind_proxy": True,
            }
        )
    elif p.webrtc_policy == WebRTCPolicy.PROXY_ONLY:
        prefs.update(
            {
                "media.peerconnection.enabled": True,
                "media.peerconnection.ice.default_address_only": True,
                "media.peerconnection.ice.no_host": True,
                "media.peerconnection.ice.proxy_only_if_behind_proxy": True,
                "media.peerconnection.ice.proxy_only": True,
            }
        )
    else:  # SPOOF (Camoufox C++ WebRTC spoofing)
        prefs.update(
            {
                "media.peerconnection.ice.default_address_only": True,
                "media.peerconnection.ice.proxy_only_if_behind_proxy": True,
            }
        )

    # ------------------------------------------------------------------
    # 3. Language & Geolocation Preferences
    # ------------------------------------------------------------------
    accept_langs = ", ".join(lf.accept_languages) if lf.accept_languages else lf.primary_locale
    prefs["intl.accept_languages"] = accept_langs
    prefs["intl.locale.requested"] = lf.primary_locale

    if lf.geo_mode == GeoMode.BLOCK:
        prefs.update(
            {
                "geo.enabled": False,
                "geo.provider.use_corelocation": False,
                "geo.provider.use_gpsd": False,
                "geo.provider.use_geoclue": False,
                "permissions.default.geo": 2,  # Deny by default
            }
        )
    else:
        prefs["geo.enabled"] = True

    # ------------------------------------------------------------------
    # 4. Privacy & Anti-Telemetry Hardening
    # ------------------------------------------------------------------
    if h.total_cookie_protection:
        # 5 = Reject trackers and partition third-party storage (Total Cookie Protection / dFPI)
        prefs["network.cookie.cookieBehavior"] = 5
        prefs["privacy.partition.network_state"] = True
        prefs["privacy.partition.serviceWorkers"] = True

    if h.strict_tracking_protection:
        prefs.update(
            {
                "browser.contentblocking.category": "strict",
                "privacy.trackingprotection.enabled": True,
                "privacy.trackingprotection.socialtracking.enabled": True,
                "privacy.trackingprotection.cryptomining.enabled": True,
                "privacy.trackingprotection.fingerprinting.enabled": True,
                "privacy.query_stripping.enabled": True,
                "privacy.query_stripping.enabled.pbmode": True,
                "privacy.globalprivacycontrol.enabled": True,
                "privacy.donottrackheader.enabled": True,
            }
        )

    if h.https_only_mode:
        prefs["dom.security.https_only_mode"] = True
        prefs["dom.security.https_only_mode_ever_enabled"] = True

    if h.kill_telemetry:
        prefs.update(
            {
                "toolkit.telemetry.enabled": False,
                "toolkit.telemetry.unified": False,
                "toolkit.telemetry.server": "data:,",
                "toolkit.telemetry.archive.enabled": False,
                "toolkit.telemetry.newProfilePing.enabled": False,
                "toolkit.telemetry.shutdownPingSender.enabled": False,
                "toolkit.telemetry.updatePing.enabled": False,
                "toolkit.telemetry.bhrPing.enabled": False,
                "toolkit.telemetry.firstShutdownPing.enabled": False,
                "datareporting.healthreport.uploadEnabled": False,
                "datareporting.policy.dataSubmissionEnabled": False,
                "app.shield.optoutstudies.enabled": False,
                "app.normandy.enabled": False,
                "breakpad.reportURL": "",
                "browser.tabs.crashReporting.sendReport": False,
                "browser.ping-centre.telemetry": False,
                "browser.newtabpage.activity-stream.feeds.telemetry": False,
                "browser.newtabpage.activity-stream.telemetry": False,
                "captivedetect.canonicalURL": "",
                "network.captive-portal-service.enabled": False,
                "network.connectivity-service.enabled": False,
            }
        )

    if h.block_beacon_api:
        prefs["beacon.enabled"] = False

    if h.disable_battery_api:
        prefs["dom.battery.enabled"] = False

    if h.disable_gamepad_api:
        prefs["dom.gamepad.enabled"] = False

    if h.disable_sensors:
        prefs["device.sensors.enabled"] = False
        prefs["device.sensors.motion.enabled"] = False
        prefs["device.sensors.orientation.enabled"] = False

    if h.disable_autofill:
        prefs.update(
            {
                "signon.rememberSignons": False,
                "signon.autofillForms": False,
                "extensions.formautofill.addresses.enabled": False,
                "extensions.formautofill.creditCards.enabled": False,
                "browser.formfill.enable": False,
            }
        )

    if h.disable_clipboard_events:
        prefs["dom.event.clipboardevents.enabled"] = False

    if h.disable_service_workers:
        prefs["dom.serviceWorkers.enabled"] = False

    if h.clear_cache_on_exit:
        prefs["privacy.sanitize.sanitizeOnShutdown"] = True
        prefs["privacy.clearOnShutdown.cache"] = True
        prefs["privacy.clearOnShutdown.offlineApps"] = True
        prefs["privacy.clearOnShutdown.cookies"] = bool(box.ephemeral)

    if h.resist_fingerprinting_extras:
        prefs["privacy.resistFingerprinting.letterboxing"] = True

    if not box.hardware.webgl_enabled:
        prefs["webgl.disabled"] = True

    if h.referrer_policy == ReferrerPolicy.NO_REFERRER:
        prefs["network.http.referer.XOriginPolicy"] = 2
        prefs["network.http.referer.XOriginTrimmingPolicy"] = 2
        prefs["network.http.sendRefererHeader"] = 0
    elif h.referrer_policy == ReferrerPolicy.SAME_ORIGIN:
        prefs["network.http.referer.XOriginPolicy"] = 2
        prefs["network.http.referer.XOriginTrimmingPolicy"] = 2
    else:  # STRICT_ORIGIN
        prefs["network.http.referer.XOriginPolicy"] = 0
        prefs["network.http.referer.XOriginTrimmingPolicy"] = 2

    # Enable VeilBox custom minimalist dark browser chrome (userChrome.css) & clean new-tab UX
    prefs.update(
        {
            "toolkit.legacyUserProfileCustomizations.stylesheets": True,
            "ui.systemUsesDarkTheme": 1,
            "browser.theme.content-theme": 0,
            "browser.theme.toolbar-theme": 0,
            "browser.aboutConfig.showWarning": False,
            "browser.newtabpage.activity-stream.feeds.topsites": False,
            "browser.newtabpage.activity-stream.feeds.section.topstories": False,
            "browser.newtabpage.activity-stream.showSponsored": False,
            "browser.newtabpage.activity-stream.showSponsoredTopSites": False,
            "extensions.pocket.enabled": False,
        }
    )

    # Finally apply power-user custom Firefox preferences verbatim (highest precedence)
    if h.custom_firefox_prefs:
        prefs.update(h.custom_firefox_prefs)

    return prefs


def compile_camoufox_config(box: BoxProfile) -> dict[str, Any]:
    """Compile Camoufox C++ fingerprint configuration dictionary."""
    lf = box.locale_font
    hw = box.hardware
    p = box.proxy
    h = box.hardening

    lang, region = _split_locale(lf.primary_locale)
    accept_all = ", ".join(lf.accept_languages) if lf.accept_languages else lf.primary_locale

    cfg: dict[str, Any] = {
        "locale:language": lang,
        "locale:region": region,
        "locale:all": accept_all,
        "navigator.hardwareConcurrency": int(hw.hardware_concurrency),
        "screen.width": int(hw.screen_width),
        "screen.height": int(hw.screen_height),
        "screen.availWidth": int(hw.screen_width),
        "screen.availHeight": max(400, int(hw.screen_height) - 40),
        "window.devicePixelRatio": float(hw.device_pixel_ratio),
    }

    if lf.timezone_mode.value == "manual" and lf.timezone:
        cfg["timezone"] = lf.timezone

    if lf.geo_mode == GeoMode.MANUAL and lf.latitude is not None and lf.longitude is not None:
        cfg["geolocation:latitude"] = float(lf.latitude)
        cfg["geolocation:longitude"] = float(lf.longitude)
        cfg["geolocation:accuracy"] = float(lf.accuracy)

    if hw.webgl_vendor:
        cfg["webGl:vendor"] = hw.webgl_vendor
    if hw.webgl_renderer:
        cfg["webGl:renderer"] = hw.webgl_renderer

    if p.webrtc_policy == WebRTCPolicy.SPOOF and p.webrtc_spoof_ip:
        cfg["webrtc:ipv4"] = p.webrtc_spoof_ip.strip()

    # Apply power-user custom Camoufox C++ config overrides verbatim
    if h.custom_camoufox_config:
        cfg.update(h.custom_camoufox_config)

    return cfg


def compile_launch_preview(
    box: BoxProfile,
    bridge_port: Optional[int] = None,
) -> dict[str, Any]:
    """Return a transparent JSON-serializable summary of everything passed into Camoufox."""
    fonts = resolve_font_list(box) if box.locale_font.block_host_fonts else []
    camou_cfg = compile_camoufox_config(box)
    ff_prefs = compile_firefox_prefs(box, bridge_port=bridge_port)

    use_geoip = (
        box.proxy.scheme != ProxyScheme.DIRECT
        and box.proxy.scheme != ProxyScheme.BLOCK_ALL
        and (
            box.locale_font.timezone_mode.value == "auto_geoip"
            or box.locale_font.geo_mode == GeoMode.AUTO_GEOIP
        )
    )

    return {
        "os": box.hardware.target_os.value,
        "locale": box.locale_font.primary_locale,
        "fonts_isolated": box.locale_font.block_host_fonts,
        "fonts": fonts,
        "block_webrtc": box.proxy.webrtc_policy == WebRTCPolicy.BLOCK,
        "block_images": box.hardening.block_images,
        "humanize": box.hardware.humanize_input,
        "geoip": use_geoip,
        "ephemeral": box.ephemeral,
        "camoufox_config": camou_cfg,
        "firefox_user_prefs": ff_prefs,
    }
