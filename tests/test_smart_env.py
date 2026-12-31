from backend.auditor import audit_box
from backend.models import ProxyScheme, ProxyTestRequest, ProxyTestResult, TargetOS
from backend.smart_env import synthesize_coherent_box


def test_auto_generated_us_box_scores_a_plus():
    proxy_req = ProxyTestRequest(scheme=ProxyScheme.SOCKS5, host="127.0.0.1", port=7890)
    probe = ProxyTestResult(
        ok=True,
        exit_ip="38.12.44.91",
        country="United States",
        country_code="US",
        region="California",
        city="San Jose",
        isp="Cloudflare Warp",
        timezone="America/Los_Angeles",
        latitude=37.3382,
        longitude=-121.8863,
        latency_ms=118,
    )
    box = synthesize_coherent_box(
        box_id="box_auto_us",
        proxy_req=proxy_req,
        proxy_result=probe,
        target_os=TargetOS.WINDOWS,
        prefer_english=True,
    )
    report = audit_box(box)
    assert report.grade == "A+"
    assert report.critical_count == 0
    assert box.locale_font.timezone == "America/Los_Angeles"
    assert box.locale_font.primary_locale == "en-US"
    assert box.locale_font.block_host_fonts is True
    assert "/search?box_id=box_auto_us" in box.startup_urls[0]


def test_auto_generated_jp_native_and_macos_align_fonts():
    proxy_req = ProxyTestRequest(scheme=ProxyScheme.HTTP, host="127.0.0.1", port=10809)
    probe = ProxyTestResult(
        ok=True,
        exit_ip="103.5.140.22",
        country="Japan",
        country_code="JP",
        city="Tokyo",
        timezone="Asia/Tokyo",
        latitude=35.6762,
        longitude=139.6503,
        latency_ms=52,
    )
    box_win = synthesize_coherent_box(
        box_id="box_auto_jp",
        proxy_req=proxy_req,
        proxy_result=probe,
        target_os=TargetOS.WINDOWS,
        prefer_english=False,
    )
    assert box_win.locale_font.primary_locale == "ja-JP"
    assert box_win.locale_font.font_preset == "win11_jp"
    assert audit_box(box_win).grade == "A+"

    box_mac = synthesize_coherent_box(
        box_id="box_auto_mac",
        proxy_req=proxy_req,
        proxy_result=probe,
        target_os=TargetOS.MACOS,
        prefer_english=True,
    )
    assert box_mac.locale_font.font_preset == "macos_us"
    assert box_mac.hardware.device_pixel_ratio == 2.0
    assert audit_box(box_mac).grade == "A+"
