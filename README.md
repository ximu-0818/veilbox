<div align="center">

<img src="assets/veilbox.png" alt="VeilBox Icon" width="84" />

# VeilBox

**Open-Source Privacy Sandbox Browser & Environment Controller**

*Zero-DNS-leak proxy bridging · C++ host font isolation · Automated proxy-aligned environments · Built-in leak audit*

[English](README.md) · [简体中文](README.zh-CN.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-10b981.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%20--%203.14-38bdf8.svg)](pyproject.toml)
[![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-6366f1.svg)](#quick-start)

</div>

---

## Why VeilBox?

Modern web applications aggressively fingerprint browsers across **DNS paths, WebRTC candidates, system fonts, timezone offsets, locale headers, and hardware APIs**. Standard browser profiles still share host fonts and leak local DNS, while commercial "antidetect" tools are closed-source black boxes.

**VeilBox** is an open-source, fully transparent personal privacy sandbox powered by the **Camoucat / Camoufox C++ anti-fingerprint Firefox engine** and a dedicated **fail-closed local proxy bridge**.

---

## Core Capabilities

- **Zero DNS Leak & Fail-Closed Kill Switch**
  - Spawns a dedicated local dual-protocol (**SOCKS5 + HTTP CONNECT**) bridge per running environment (`backend/proxy_bridge.py`).
  - Forces remote DNS resolution (`network.proxy.socks_remote_dns = true`), disables DoH bypass (`network.trr.mode = 5`), disables DNS prefetching and speculative connections, and forwards raw domain names directly through your upstream proxy.
  - Supports authenticated `SOCKS5`, `HTTP`, and `HTTPS` upstream proxies with zero browser auth prompts.
  - **Kill Switch**: Fails closed if the upstream proxy drops — never silently falls back to direct host networking.
  - **Localhost Anti-Port-Scan Shield**: Blocks websites from probing arbitrary `127.0.0.1` ports (allowing only VeilBox's local portal port).
- **C++ Host Font Isolation & Locale Control**
  - Enforces `custom_fonts_only` at the Gecko engine layer so host system fonts (e.g. Microsoft YaHei, SimSun, PingFang SC) cannot be enumerated in Western profiles.
  - Full control over IANA timezone, `navigator.language`, HTTP `Accept-Language`, and Geolocation policy.
- **Smart Local Proxy Discovery & Coherent Auto-Provisioning**
  - Scans common local proxy ports (Clash `7890`/`7897`, v2rayN `10808`/`10809`, Sing-box `2080`, Shadowsocks `1080`), inspects the exit IP, and automatically synthesizes an **A+ internally consistent environment** (aligned timezone, matching locale, OS-consistent font whitelist, city-level coordinate jitter, WebRTC & DNS locks).
- **Pre-Launch Consistency & Leak Auditor**
  - Scores every profile `0–100` (`A+` to `D`) before launch and flags contradictions such as exit-IP vs. timezone conflicts, CJK fonts inside Western locales, OS/font mismatches, or missing DNS/WebRTC guards.
- **Dedicated Browser Skin, Private Search Portal & Ephemeral Sessions**
  - Injects a minimalist dark `userChrome.css` theme with a subtle URL-bar profile indicator.
  - Opens directly into a built-in **Private Search Portal** (DuckDuckGo, Startpage, Brave Search, Google, Bing) with live timezone/WebRTC/font-isolation status, quick switching, one-click session reset, and a full **Local Fingerprint Audit** page.
  - Supports **Ephemeral (Temp) Sessions** that physically wipe cookies, cache, and local storage immediately upon window close.
- **100% Transparent & Customizable**
  - Includes raw JSON editors for **Camoucat C++ config** and **Firefox `about:config` (`user_prefs`)**, plus a live compiled-configuration preview before launch.

---

## Architecture

```mermaid
flowchart LR
    UI["VeilBox Desktop App\n(WebView2 + React)"] -->|REST API| API["FastAPI Control Engine\n(Auditor · Smart Env · Hardening)"]
    API -->|Per-Profile Bridge| Bridge["Local SOCKS5 / HTTP Bridge\n(Zero Local DNS · Kill Switch · Localhost Shield)"]
    Bridge -->|Raw Domain Tunnel| Upstream["User Upstream Proxy\n(SOCKS5 / HTTP / HTTPS + Auth)"]
    API -->|Launches Isolated Profile| Kernel["Camoucat C++ Privacy Kernel\n(custom_fonts_only · TZ · WebRTC · userChrome.css)"]
    Kernel -->|100% Traffic via 127.0.0.1| Bridge
```

---

## Quick Start

### Option 1: Prebuilt Windows Desktop App (`VeilBox.exe`)

1. Download the latest `VeilBox-win64.zip` from [GitHub Releases](../../releases).
2. Extract and double-click **`VeilBox.exe`**.
3. On first run on a fresh PC, click **「一键安装内核」** in the top bar to fetch the Camoucat privacy browser binary.
4. Click **「自动生成并启动」** (or choose any preset environment) to launch your isolated browser.

### Option 2: Run from Source

```powershell
git clone https://github.com/ximu-0818/veilbox.git
cd veilbox

# 1. Python environment & dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. Download Camoucat C++ privacy kernel & GeoIP DB
.\.venv\Scripts\camoucat.exe fetch

# 3. Build React frontend
cd frontend
npm install
npm run build
cd ..

# 4. Launch Web Controller (or python desktop_app.py for native window)
.\.venv\Scripts\python.exe run.py
```

### Option 3: Build Standalone `VeilBox.exe` Locally

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
powershell -ExecutionPolicy Bypass -File .\build_exe.ps1
# Output: dist\VeilBox\VeilBox.exe
```

---

## Verification & Tests

```powershell
.\.venv\Scripts\pytest.exe -v
```

Unit tests verify:
- Kill Switch fail-closed behavior when upstream proxy is unreachable
- Localhost port-scan shield (allows only VeilBox portal port; blocks arbitrary local ports)
- Firefox DNS/WebRTC/dFPI hardening compilation & raw override precedence
- Consistency auditor detection of timezone/IP and CJK font leaks
- Smart proxy exit-IP environment synthesis

---

## Honest Scope & Privacy Notice

VeilBox is designed for **personal privacy protection, anti-tracking, and isolated browsing**.
- It does **not** bypass CAPTCHAs or anti-bot verification systems.
- Strict host font isolation (`custom_fonts_only`) hides host CJK fonts by design — websites without embedded webfonts may not render CJK glyphs in Western profiles, matching a genuine non-CJK OS.
- See [SECURITY.md](SECURITY.md) for our threat model and vulnerability disclosure policy.

---

## License

Released under the [MIT License](LICENSE). Built on top of the open-source [Camoucat / Camoufox](https://github.com/daijro/camoucat) privacy engine.
