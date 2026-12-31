# Changelog

All notable changes to **VeilBox** are documented in this file.

## [0.1.0] - 2026-12-31

### Added
- **Local Dual-Protocol Proxy Bridge (`backend/proxy_bridge.py`)**: Per-environment local SOCKS5 + HTTP CONNECT bridge enforcing zero local DNS resolution, upstream authentication forwarding, fail-closed Kill Switch, IPv6 leak blocking, and localhost port-scan protection.
- **Camoucat C++ Privacy Kernel Integration (`backend/launcher.py`, `backend/hardening.py`)**: Native C++ font whitelisting (`custom_fonts_only`), timezone/locale/geolocation isolation, WebRTC blocking/spoofing, Total Cookie Protection (dFPI), telemetry removal, and raw Camoucat/Firefox JSON override support.
- **Smart Local Proxy Discovery & Coherent Environment Generator (`backend/smart_env.py`)**: Auto-scans local proxy ports (Clash, v2rayN, Sing-box, Shadowsocks), probes exit IP/country/timezone, and generates A+ internally consistent isolated profiles.
- **Pre-Launch Consistency & Leak Auditor (`backend/auditor.py`)**: Real-time 0–100 scoring (A+ to D) that flags DNS/WebRTC/Kill Switch gaps, proxy-vs-timezone conflicts, OS-vs-font mismatches, and CJK host font exposure.
- **Dedicated Browser Skin & Private Search Portal (`backend/browser_theme.py`, `backend/search_home.html`, `backend/self_test.html`)**: Minimalist dark `userChrome.css`, ASCII-safe URL bar environment badge, built-in privacy search portal, and local fingerprint & leak audit dashboard.
- **Windows Native Desktop Application (`desktop_app.py`, `veilbox.spec`, `build_exe.ps1`)**: Standalone `VeilBox.exe` using WebView2 with native dark title bar, portable `VeilBoxData/`, in-app kernel installer, and clean session teardown on exit.
