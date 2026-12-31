import asyncio
import struct

from backend.models import ProxyConfig, ProxyScheme
from backend.proxy_bridge import LocalProxyBridge


def test_kill_switch_blocks_when_upstream_unreachable():
    asyncio.run(_run_kill_switch_test())


async def _run_kill_switch_test():
    # Point to an unreachable high port so upstream fails
    cfg = ProxyConfig(
        scheme=ProxyScheme.SOCKS5,
        host="127.0.0.1",
        port=19999,
        kill_switch=True,
        force_remote_dns=True,
    )
    bridge = LocalProxyBridge(cfg)
    port = await bridge.start()
    try:
        reader, writer = await asyncio.open_connection("127.0.0.1", port)
        # SOCKS5 greeting (no auth)
        writer.write(b"\x05\x01\x00")
        await writer.drain()
        assert await reader.readexactly(2) == b"\x05\x00"

        # Request CONNECT to example.com:443 via ATYP=0x03 (domain)
        host = b"example.com"
        writer.write(b"\x05\x01\x00\x03" + bytes([len(host)]) + host + struct.pack("!H", 443))
        await writer.drain()
        resp = await reader.readexactly(10)
        assert resp[0] == 5
        assert resp[1] != 0  # MUST fail closed, never connect directly!
        assert bridge.stats.blocked_connections >= 1
        assert bridge.stats.proxied_connections == 0
        writer.close()
        await writer.wait_closed()
    finally:
        await bridge.stop()


def test_localhost_probe_shield_allows_only_selftest_port():
    asyncio.run(_run_localhost_probe_test())


async def _run_localhost_probe_test():
    # Spin up a tiny dummy echo server to simulate VeilBox /self-test port
    async def echo_handler(r: asyncio.StreamReader, w: asyncio.StreamWriter):
        data = await r.read(16)
        w.write(b"OK:" + data)
        await w.drain()
        w.close()
        await w.wait_closed()

    echo_srv = await asyncio.start_server(echo_handler, "127.0.0.1", 0)
    allowed_port = echo_srv.sockets[0].getsockname()[1]

    cfg = ProxyConfig(
        scheme=ProxyScheme.BLOCK_ALL,
        block_localhost_probe=True,
    )
    bridge = LocalProxyBridge(cfg, allowed_local_port=allowed_port)
    bridge_port = await bridge.start()
    try:
        # 1) Allowed localhost self-test port succeeds
        r, w = await asyncio.open_connection("127.0.0.1", bridge_port)
        w.write(b"\x05\x01\x00")
        await w.drain()
        assert await r.readexactly(2) == b"\x05\x00"
        w.write(b"\x05\x01\x00\x01" + bytes([127, 0, 0, 1]) + struct.pack("!H", allowed_port))
        await w.drain()
        rep = await r.readexactly(10)
        assert rep[1] == 0
        w.write(b"hi")
        await w.drain()
        assert await r.read(16) == b"OK:hi"
        w.close()
        await w.wait_closed()

        # 2) Arbitrary localhost port is BLOCKED (anti-port-scan shield)
        r2, w2 = await asyncio.open_connection("127.0.0.1", bridge_port)
        w2.write(b"\x05\x01\x00")
        await w2.drain()
        assert await r2.readexactly(2) == b"\x05\x00"
        w2.write(b"\x05\x01\x00\x01" + bytes([127, 0, 0, 1]) + struct.pack("!H", 22))
        await w2.drain()
        rep2 = await r2.readexactly(10)
        assert rep2[1] == 2  # Connection not allowed by ruleset
        w2.close()
        await w2.wait_closed()
    finally:
        await bridge.stop()
        echo_srv.close()
        await echo_srv.wait_closed()
