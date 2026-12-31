"""Real-time Consistency & Privacy Leak Auditor for VeilBox profiles."""

from __future__ import annotations

from .hardening import resolve_font_list
from .models import (
    AuditFinding,
    AuditReport,
    BoxProfile,
    GeoMode,
    ProxyScheme,
    TimezoneMode,
    WebRTCPolicy,
)
from .presets import CJK_SUSPECT_FONTS, FONT_PRESETS


def audit_box(box: BoxProfile) -> AuditReport:
    findings: list[AuditFinding] = []
    score = 100

    p = box.proxy
    lf = box.locale_font
    hw = box.hardware
    h = box.hardening

    # ------------------------------------------------------------------
    # 1. Proxy & Kill Switch
    # ------------------------------------------------------------------
    if p.scheme == ProxyScheme.DIRECT:
        score -= 30
        findings.append(
            AuditFinding(
                id="proxy_direct",
                severity="critical",
                category="dns",
                title="网络直连模式（暴露真实 IP 与运营商 DNS）",
                detail="当前箱子未走代理，目标网站可直接读取你的本机公网 IP 与真实地理位置。",
                suggestion="切换为 SOCKS5 / HTTP / HTTPS 代理，并开启 Kill Switch 断网保护。",
            )
        )
    elif p.scheme == ProxyScheme.BLOCK_ALL:
        findings.append(
            AuditFinding(
                id="proxy_block_all",
                severity="pass",
                category="dns",
                title="离线隔离模式已开启",
                detail="所有外部网络请求均被本地桥接器硬阻断。",
            )
        )
    else:
        if not p.host or p.port <= 0:
            score -= 25
            findings.append(
                AuditFinding(
                    id="proxy_incomplete",
                    severity="critical",
                    category="dns",
                    title="代理地址或端口未完整填写",
                    detail="开启代理模式但 host/port 无效，启动后 Kill Switch 会拒绝联网。",
                    suggestion="填写有效的代理主机和端口，并点击“测试代理”验证出口 IP。",
                )
            )
        else:
            findings.append(
                AuditFinding(
                    id="proxy_configured",
                    severity="pass",
                    category="dns",
                    title=f"独立代理隧道已配置 ({p.scheme.value.upper()} {p.host}:{p.port})",
                    detail="通过 VeilBox 本地 SOCKS5 防漏桥接器转发，零浏览器认证弹窗。",
                )
            )

        if p.kill_switch:
            findings.append(
                AuditFinding(
                    id="kill_switch_on",
                    severity="pass",
                    category="dns",
                    title="Kill Switch 断网保护已激活",
                    detail="上游代理中断时本地桥接器强制拒绝连接，绝不回退本机直连。",
                )
            )
        else:
            score -= 12
            findings.append(
                AuditFinding(
                    id="kill_switch_off",
                    severity="warning",
                    category="dns",
                    title="未启用 Kill Switch 断网保护",
                    detail="建议始终开启断网保护以防异常配置导致直连泄露。",
                    suggestion="在“网络与 DNS 防护”中开启 Kill Switch。",
                )
            )

    # ------------------------------------------------------------------
    # 2. DNS Leak Shield
    # ------------------------------------------------------------------
    if p.scheme != ProxyScheme.DIRECT:
        if p.force_remote_dns and p.disable_doh_bypass and p.disable_dns_prefetch:
            findings.append(
                AuditFinding(
                    id="dns_shield_full",
                    severity="pass",
                    category="dns",
                    title="三重 DNS 防泄露护盾已全开",
                    detail="强制远程 DNS 解析 + 禁用 Firefox DoH 绕过 + 禁用 DNS 预取与投机连接。",
                )
            )
        else:
            score -= 20
            findings.append(
                AuditFinding(
                    id="dns_shield_partial",
                    severity="critical",
                    category="dns",
                    title="存在 DNS 泄露风险",
                    detail="未完整开启强制远程 DNS / 禁用 DoH 绕过 / 禁用 DNS 预取，本机 DNS 服务器可能记录你访问的域名。",
                    suggestion="在“网络与 DNS 防护”中将 DNS 防泄露三项全部开启。",
                )
            )

    if p.block_localhost_probe:
        findings.append(
            AuditFinding(
                id="localhost_shield",
                severity="pass",
                category="dns",
                title="本地回环端口扫描防护已开启",
                detail="阻断网页探测本机 127.0.0.1 其他敏感端口（仅放行 VeilBox 自检页）。",
            )
        )

    # ------------------------------------------------------------------
    # 3. WebRTC Shield
    # ------------------------------------------------------------------
    if p.webrtc_policy == WebRTCPolicy.BLOCK:
        findings.append(
            AuditFinding(
                id="webrtc_blocked",
                severity="pass",
                category="webrtc",
                title="WebRTC 已彻底禁用（零 STUN/ICE 泄露）",
                detail="已关闭 media.peerconnection.enabled，网页无法通过 WebRTC 探测内网或公网真实 IP。",
            )
        )
    elif p.webrtc_policy == WebRTCPolicy.SPOOF:
        if p.webrtc_spoof_ip or lf.timezone_mode == TimezoneMode.AUTO_GEOIP:
            findings.append(
                AuditFinding(
                    id="webrtc_spoofed",
                    severity="pass",
                    category="webrtc",
                    title="WebRTC IP 伪装已配置",
                    detail="通过 Camoufox 内核级补丁伪装 WebRTC 出口候选地址。",
                )
            )
        else:
            score -= 10
            findings.append(
                AuditFinding(
                    id="webrtc_spoof_missing_ip",
                    severity="warning",
                    category="webrtc",
                    title="WebRTC 伪装模式未指定出口 IP",
                    detail="未填写 WebRTC 伪装 IP 且未启用 GeoIP 自动同步，可能与代理出口不一致。",
                    suggestion="测试代理后一键同步出口 IP，或直接将 WebRTC 设为“彻底禁用”。",
                )
            )
    else:
        findings.append(
            AuditFinding(
                id="webrtc_proxy_only",
                severity="pass",
                category="webrtc",
                title="WebRTC 仅限代理模式已开启",
                detail="已禁止非代理 UDP 与本机网卡候选地址。",
            )
        )

    # ------------------------------------------------------------------
    # 4. Timezone & Proxy IP Consistency
    # ------------------------------------------------------------------
    if box.last_proxy_check and box.last_proxy_check.get("ok"):
        exit_tz = box.last_proxy_check.get("timezone", "")
        exit_cc = box.last_proxy_check.get("country_code", "")
        if (
            lf.timezone_mode == TimezoneMode.MANUAL
            and exit_tz
            and lf.timezone
            and lf.timezone != "UTC"
            and lf.timezone != exit_tz
        ):
            # Allow same country region minor difference as warning, cross-continent as critical
            same_continent = lf.timezone.split("/")[0] == exit_tz.split("/")[0]
            if not same_continent:
                score -= 18
                findings.append(
                    AuditFinding(
                        id="tz_proxy_mismatch",
                        severity="critical",
                        category="locale",
                        title=f"时区与代理出口严重冲突 ({lf.timezone} vs {exit_tz})",
                        detail=f"上次测试的代理出口位于 {exit_cc} ({exit_tz})，但箱子手动时区为 {lf.timezone}，极易被风控识别为伪装环境。",
                        suggestion="点击“一键同步代理时区”或将时区改为与代理出口一致。",
                    )
                )
            else:
                score -= 6
                findings.append(
                    AuditFinding(
                        id="tz_proxy_minor_diff",
                        severity="warning",
                        category="locale",
                        title=f"时区与代理出口存在地区偏差 ({lf.timezone} vs {exit_tz})",
                        detail=f"代理出口时区为 {exit_tz}，当前设定为 {lf.timezone}（同大洲）。",
                        suggestion="建议与代理出口时区保持精确一致以提升自洽度。",
                    )
                )
        else:
            findings.append(
                AuditFinding(
                    id="tz_aligned",
                    severity="pass",
                    category="locale",
                    title=f"时区策略自洽 ({lf.timezone if lf.timezone_mode == TimezoneMode.MANUAL else 'GeoIP 自动对齐'})",
                    detail="内核级时区覆盖确保 Date / Intl / Web Worker 时间完全一致。",
                )
            )
    else:
        findings.append(
            AuditFinding(
                id="tz_configured",
                severity="pass",
                category="locale",
                title=f"时区已自定义 ({lf.timezone if lf.timezone_mode == TimezoneMode.MANUAL else 'GeoIP 自动对齐'})",
                detail="提示：在“网络与 DNS 防护”测试代理后，体检仪将自动校验时区与出口 IP 是否一致。",
            )
        )

    # ------------------------------------------------------------------
    # 5. System Fonts & Locale Isolation
    # ------------------------------------------------------------------
    if not lf.block_host_fonts:
        score -= 22
        findings.append(
            AuditFinding(
                id="host_fonts_exposed",
                severity="critical",
                category="fonts",
                title="未屏蔽宿主机字体（高危指纹泄露）",
                detail="网页可直接探测你电脑安装的微软雅黑/宋体/苹方等本机字体，直接暴露真实操作系统语言环境。",
                suggestion="在“语言、时区与字体”中开启“严格屏蔽宿主机字体并启用白名单”。",
            )
        )
    else:
        fonts = resolve_font_list(box)
        lower_fonts = {f.lower() for f in fonts}
        cjk_hits = sorted(lower_fonts.intersection(CJK_SUSPECT_FONTS))
        is_cjk_locale = lf.primary_locale.lower().startswith(("zh", "ja", "ko"))

        if cjk_hits and not is_cjk_locale:
            score -= 15
            findings.append(
                AuditFinding(
                    id="cjk_fonts_in_western_locale",
                    severity="critical",
                    category="fonts",
                    title=f"英文/西文环境中混入了中文字体 ({', '.join(cjk_hits[:3])})",
                    detail=f"当前语言为 {lf.primary_locale}，但字体白名单包含东亚字体，会产生明显环境矛盾。",
                    suggestion="移除白名单中的中文字体，或改用标准美式/欧洲字体预设。",
                )
            )
        else:
            findings.append(
                AuditFinding(
                    id="fonts_isolated",
                    severity="pass",
                    category="fonts",
                    title=f"宿主机字体已屏蔽（仅暴露 {len(fonts)} 个白名单字体）",
                    detail="底层内核仅向网页开放白名单字体，彻底隔离本机中文字体指纹。",
                )
            )

        preset_meta = FONT_PRESETS.get(lf.font_preset)
        if preset_meta and preset_meta["os"] not in {"any", hw.target_os.value}:
            score -= 10
            findings.append(
                AuditFinding(
                    id="font_os_mismatch",
                    severity="warning",
                    category="fonts",
                    title=f"字体预设 ({lf.font_preset}) 与目标系统 ({hw.target_os.value}) 不匹配",
                    detail="例如在 macOS 指纹下暴露 Windows 专属的 Segoe UI / Calibri 字体容易露馅。",
                    suggestion="将字体预设切换为与目标操作系统匹配的标准包。",
                )
            )

    # ------------------------------------------------------------------
    # 6. Hardware & Geolocation Consistency
    # ------------------------------------------------------------------
    if hw.viewport_width > hw.screen_width or hw.viewport_height > hw.screen_height:
        score -= 8
        findings.append(
            AuditFinding(
                id="viewport_exceeds_screen",
                severity="warning",
                category="hardware",
                title="浏览器视口尺寸大于屏幕分辨率",
                detail=f"视口 {hw.viewport_width}×{hw.viewport_height} 超出了屏幕 {hw.screen_width}×{hw.screen_height}。",
                suggestion="确保窗口视口宽高小于或等于屏幕分辨率。",
            )
        )

    if lf.geo_mode == GeoMode.BLOCK:
        findings.append(
            AuditFinding(
                id="geo_blocked",
                severity="pass",
                category="locale",
                title="浏览器地理定位权限已默认拒绝",
                detail="网站无法静默或弹窗获取宿主机 GPS / Wi-Fi 定位信息。",
            )
        )

    # ------------------------------------------------------------------
    # 7. Hardening & Telemetry
    # ------------------------------------------------------------------
    if h.kill_telemetry and h.total_cookie_protection and h.strict_tracking_protection:
        findings.append(
            AuditFinding(
                id="hardening_strong",
                severity="pass",
                category="hardening",
                title="内核隐私加固（全量 Cookie 分区 + 遥测封杀）已就绪",
                detail="已启用 dFPI 跨站状态分区、严格防追踪、关闭遥测/崩溃上报与连接探测。",
            )
        )
    else:
        score -= 8
        findings.append(
            AuditFinding(
                id="hardening_relaxed",
                severity="warning",
                category="hardening",
                title="部分隐私加固开关未开启",
                detail="建议开启 Total Cookie Protection、严格追踪保护和遥测封杀以最大化隐私防护。",
                suggestion="前往“隐私加固与底层配置”检查开关。",
            )
        )

    score = max(0, min(100, score))
    critical_count = sum(1 for f in findings if f.severity == "critical")
    warning_count = sum(1 for f in findings if f.severity == "warning")
    pass_count = sum(1 for f in findings if f.severity == "pass")

    if score >= 95 and critical_count == 0:
        grade = "A+"
    elif score >= 85 and critical_count == 0:
        grade = "A"
    elif score >= 70:
        grade = "B"
    elif score >= 50:
        grade = "C"
    else:
        grade = "D"

    return AuditReport(
        score=score,
        grade=grade,
        critical_count=critical_count,
        warning_count=warning_count,
        pass_count=pass_count,
        findings=findings,
    )
