from backend.auditor import audit_box
from backend.models import ProxyScheme
from backend.presets import build_box_from_preset


def test_clean_preset_scores_a_plus():
    box = build_box_from_preset("a1", "Clean US", "us_west_clean")
    report = audit_box(box)
    assert report.grade == "A+"
    assert report.critical_count == 0
    assert report.score >= 95


def test_auditor_catches_cjk_font_and_tz_mismatch():
    box = build_box_from_preset("a2", "Leaky Box", "us_west_clean")
    box.locale_font.allowed_fonts.append("Microsoft YaHei")
    box.last_proxy_check = {
        "ok": True,
        "country_code": "US",
        "timezone": "America/New_York",
    }
    box.locale_font.timezone = "Asia/Shanghai"
    report = audit_box(box)

    ids = {f.id for f in report.findings if f.severity == "critical"}
    assert "cjk_fonts_in_western_locale" in ids
    assert "tz_proxy_mismatch" in ids
    assert report.score < 70


def test_auditor_flags_direct_proxy_and_unblocked_fonts():
    box = build_box_from_preset("a3", "Direct Leaky", "us_west_clean")
    box.proxy.scheme = ProxyScheme.DIRECT
    box.locale_font.block_host_fonts = False
    report = audit_box(box)

    ids = {f.id for f in report.findings if f.severity == "critical"}
    assert "proxy_direct" in ids
    assert "host_fonts_exposed" in ids
    assert report.grade in {"C", "D"}
