# Security Policy

VeilBox is built for personal privacy protection and strict environment isolation. We take security and leak vulnerabilities seriously.

## Threat Model & Scope

VeilBox focuses on mitigating browser-level and local network-level tracking vectors:

- **DNS Leaks**: Enforced via Firefox `network.proxy.socks_remote_dns = true`, disabled DoH bypass (`network.trr.mode = 5`), disabled DNS prefetch/speculative connect, and a local dual-protocol bridge that forwards raw domain names (SOCKS5 ATYP `0x03` / HTTP `CONNECT`) without host OS resolution.
- **Direct Connection Fallback**: Mitigated by a fail-closed Kill Switch inside `backend/proxy_bridge.py`.
- **Localhost Port Scanning**: Mitigated by blocking arbitrary `127.0.0.1` / `::1` probes inside the local bridge (allowing only VeilBox's own local portal port).
- **WebRTC IP Leaks**: Mitigated via full WebRTC disable (`media.peerconnection.enabled = false`) by default or controlled proxy/spoof modes.
- **Host Font Fingerprinting**: Mitigated at the C++ engine level via Camoucat `custom_fonts_only` whitelisting.
- **Cross-Profile Contamination**: Mitigated via isolated per-environment `user_data_dir` and ephemeral auto-wipe sessions.

### Out of Scope / Honest Limitations

- VeilBox does **not** replace OS-level full-tunnel VPNs or hardware/VM isolation against compromised host systems.
- VeilBox does **not** bypass CAPTCHAs, bot challenges, or server-side account behavioral heuristics.
- Network anonymity depends on the trustworthiness and quality of the upstream proxy you configure.

## Reporting a Vulnerability

If you discover a DNS leak, WebRTC leak, Kill Switch bypass, localhost shield bypass, or any security vulnerability:

1. **Do not** open a public issue with exploit details before a fix is available.
2. Use GitHub **Security Advisories** ("Report a vulnerability" in the Security tab) to report privately.
3. Include steps to reproduce, VeilBox version, OS version, and proxy configuration type (with credentials redacted).

We aim to acknowledge reports within 48 hours and release a patch promptly once confirmed.
