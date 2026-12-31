from backend.hardening import compile_camoufox_config, compile_firefox_prefs
from backend.models import ProxyScheme, WebRTCPolicy
from backend.presets import build_box_from_preset


def test_firefox_prefs_enforce_remote_dns_and_webrtc_block():
    box = build_box_from_preset("test_1", "Test Box", "us_west_clean")
    prefs = compile_firefox_prefs(box, bridge_port=45678)

    assert prefs["network.proxy.type"] == 1
    assert prefs["network.proxy.socks"] == "127.0.0.1"
    assert prefs["network.proxy.socks_port"] == 45678
    assert prefs["network.proxy.socks_remote_dns"] is True
    assert prefs["network.trr.mode"] == 5
    assert prefs["network.dns.disablePrefetch"] is True
    assert prefs["network.proxy.failover_direct"] is False
    assert prefs["media.peerconnection.enabled"] is False
    assert prefs["network.cookie.cookieBehavior"] == 5


def test_custom_overrides_take_precedence():
    box = build_box_from_preset("test_2", "Custom Box", "us_west_clean")
    box.hardening.custom_firefox_prefs = {"network.dns.disableIPv6": False, "custom.flag": "yes"}
    box.hardening.custom_camoufox_config = {"timezone": "Europe/Zurich"}

    prefs = compile_firefox_prefs(box, bridge_port=45678)
    cfg = compile_camoufox_config(box)

    assert prefs["network.dns.disableIPv6"] is False
    assert prefs["custom.flag"] == "yes"
    assert cfg["timezone"] == "Europe/Zurich"
    assert cfg["locale:language"] == "en"
    assert cfg["locale:region"] == "US"


def test_direct_mode_sets_proxy_type_zero():
    box = build_box_from_preset("test_3", "Direct Box", "us_west_clean")
    box.proxy.scheme = ProxyScheme.DIRECT
    box.proxy.webrtc_policy = WebRTCPolicy.PROXY_ONLY
    prefs = compile_firefox_prefs(box, bridge_port=None)
    assert prefs["network.proxy.type"] == 0
    assert prefs["media.peerconnection.ice.proxy_only"] is True
