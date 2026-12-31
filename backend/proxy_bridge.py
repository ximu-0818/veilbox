"""Local dual-protocol (SOCKS5 + HTTP CONNECT) proxy bridge with strict DNS-leak prevention & Kill Switch.

Why this exists:
1. Firefox speaks SOCKS5 (with remote DNS = ATYP 0x03 domain name) to this local 127.0.0.1 bridge.
2. This bridge NEVER resolves target hostnames on the host OS — raw domain names are passed straight
   into the upstream SOCKS5 (ATYP 0x03) or HTTP/HTTPS CONNECT tunnel.
3. Supports upstream SOCKS5, HTTP, and HTTPS proxies WITH username/password authentication seamlessly
   (no browser auth popups, no credential leakage).
4. Kill Switch: when upstream is unreachable or scheme is `block_all`, the bridge fails closed and
   NEVER falls back to direct host networking.
5. Localhost anti-port-scan shield: blocks websites from probing arbitrary 127.0.0.1 / ::1 ports,
   optionally allowing ONLY the VeilBox local self-test port.
"""

from __future__ import annotations

import asyncio
import base64
import ipaddress
import socket
import ssl
import struct
from dataclasses import dataclass, field
from typing import Optional

from .models import ProxyConfig, ProxyScheme


def _is_loopback_target(host: str) -> bool:
    h = host.strip().lower().strip("[]")
    if h in {"localhost", "localhost.localdomain"} or h.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_loopback or ip.is_unspecified
    except ValueError:
        return False


def _is_private_target(host: str) -> bool:
    h = host.strip().lower().strip("[]")
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_private or ip.is_link_local or ip.is_loopback
    except ValueError:
        return False


@dataclass
class BridgeStats:
    proxied_connections: int = 0
    blocked_connections: int = 0
    last_error: str = ""
    recent_events: list[str] = field(default_factory=list)

    def log(self, message: str) -> None:
        self.recent_events.append(message)
        if len(self.recent_events) > 100:
            del self.recent_events[: len(self.recent_events) - 100]


class LocalProxyBridge:
    """Per-box local SOCKS5/HTTP proxy bridge enforcing remote DNS and Kill Switch."""

    def __init__(
        self,
        proxy_config: ProxyConfig,
        allowed_local_port: Optional[int] = None,
        connect_timeout: float = 15.0,
    ) -> None:
        self.config = proxy_config
        self.allowed_local_port = allowed_local_port
        self.connect_timeout = connect_timeout
        self.stats = BridgeStats()
        self._server: Optional[asyncio.AbstractServer] = None
        self.listen_port: Optional[int] = None

    async def start(self) -> int:
        self._server = await asyncio.start_server(
            self._handle_client,
            host="127.0.0.1",
            port=0,
        )
        sock = self._server.sockets[0]
        self.listen_port = int(sock.getsockname()[1])
        self.stats.log(
            f"Bridge listening on 127.0.0.1:{self.listen_port} -> "
            f"{self.config.scheme.value}://{self.config.host}:{self.config.port}"
        )
        return self.listen_port

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            try:
                await self._server.wait_closed()
            except Exception:
                pass
            self._server = None
            self.listen_port = None

    async def _handle_client(
        self,
        client_reader: asyncio.StreamReader,
        client_writer: asyncio.StreamWriter,
    ) -> None:
        try:
            first = await asyncio.wait_for(client_reader.read(1), timeout=10.0)
            if not first:
                return
            if first == b"\x05":
                await self._handle_socks5(client_reader, client_writer)
            else:
                await self._handle_http_proxy(first, client_reader, client_writer)
        except Exception as exc:
            self.stats.last_error = str(exc)
        finally:
            try:
                client_writer.close()
                await client_writer.wait_closed()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # Local SOCKS5 Server (RFC 1928)
    # ------------------------------------------------------------------
    async def _handle_socks5(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        nmethods_b = await reader.readexactly(1)
        nmethods = nmethods_b[0]
        await reader.readexactly(nmethods)
        # No auth required on localhost bridge
        writer.write(b"\x05\x00")
        await writer.drain()

        header = await reader.readexactly(4)
        ver, cmd, _rsv, atyp = header
        if ver != 5 or cmd != 1:
            # Only TCP CONNECT (0x01) is permitted; UDP ASSOCIATE blocked to prevent UDP/DNS leaks
            self.stats.blocked_connections += 1
            self.stats.log(f"BLOCKED non-TCP SOCKS5 command cmd={cmd}")
            writer.write(b"\x05\x07\x00\x01\x00\x00\x00\x00\x00\x00")
            await writer.drain()
            return

        if atyp == 1:  # IPv4
            raw = await reader.readexactly(4)
            target_host = socket.inet_ntoa(raw)
        elif atyp == 3:  # Domain name (remote DNS!)
            length = (await reader.readexactly(1))[0]
            target_host = (await reader.readexactly(length)).decode("utf-8", errors="replace")
        elif atyp == 4:  # IPv6
            raw = await reader.readexactly(16)
            target_host = socket.inet_ntop(socket.AF_INET6, raw)
            if self.config.disable_ipv6 and not _is_loopback_target(target_host):
                self.stats.blocked_connections += 1
                self.stats.log(f"BLOCKED IPv6 target [{target_host}]")
                writer.write(b"\x05\x02\x00\x01\x00\x00\x00\x00\x00\x00")
                await writer.drain()
                return
        else:
            writer.write(b"\x05\x08\x00\x01\x00\x00\x00\x00\x00\x00")
            await writer.drain()
            return

        port_bytes = await reader.readexactly(2)
        target_port = struct.unpack("!H", port_bytes)[0]

        try:
            up_reader, up_writer = await self._open_upstream_tunnel(target_host, target_port)
        except PermissionError as exc:
            self.stats.blocked_connections += 1
            self.stats.last_error = str(exc)
            self.stats.log(f"BLOCKED {target_host}:{target_port} ({exc})")
            writer.write(b"\x05\x02\x00\x01\x00\x00\x00\x00\x00\x00")
            await writer.drain()
            return
        except Exception as exc:
            self.stats.blocked_connections += 1
            self.stats.last_error = f"Upstream tunnel failed for {target_host}:{target_port}: {exc}"
            self.stats.log(self.stats.last_error)
            writer.write(b"\x05\x04\x00\x01\x00\x00\x00\x00\x00\x00")
            await writer.drain()
            return

        self.stats.proxied_connections += 1
        writer.write(b"\x05\x00\x00\x01\x00\x00\x00\x00\x00\x00")
        await writer.drain()
        await self._relay_bidirectional(reader, writer, up_reader, up_writer)

    # ------------------------------------------------------------------
    # Local HTTP CONNECT Server (fallback if HTTP proxy mode is used)
    # ------------------------------------------------------------------
    async def _handle_http_proxy(
        self,
        first_byte: bytes,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
    ) -> None:
        rest = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=10.0)
        raw_req = first_byte + rest
        head_line = raw_req.split(b"\r\n", 1)[0].decode("latin-1", errors="replace")
        parts = head_line.split(" ")
        if len(parts) < 3:
            return
        method, target, _proto = parts[0], parts[1], parts[2]

        if method.upper() == "CONNECT":
            if ":" in target:
                host, port_str = target.rsplit(":", 1)
                port = int(port_str)
            else:
                host, port = target, 443
            try:
                up_reader, up_writer = await self._open_upstream_tunnel(host, port)
            except Exception as exc:
                self.stats.blocked_connections += 1
                self.stats.last_error = str(exc)
                writer.write(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n")
                await writer.drain()
                return
            self.stats.proxied_connections += 1
            writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
            await writer.drain()
            await self._relay_bidirectional(reader, writer, up_reader, up_writer)
        else:
            # Plain HTTP request: extract Host header or URL host
            host = ""
            port = 80
            if target.startswith("http://"):
                without_scheme = target[len("http://") :]
                authority = without_scheme.split("/", 1)[0]
                if ":" in authority:
                    host, p = authority.rsplit(":", 1)
                    port = int(p)
                else:
                    host = authority
                path_part = "/" + without_scheme.split("/", 1)[1] if "/" in without_scheme else "/"
            else:
                path_part = target
                for line in raw_req.split(b"\r\n")[1:]:
                    if line.lower().startswith(b"host:"):
                        val = line.split(b":", 1)[1].strip().decode("latin-1")
                        if ":" in val:
                            host, p = val.rsplit(":", 1)
                            port = int(p)
                        else:
                            host = val
                        break
            if not host:
                writer.write(b"HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n")
                await writer.drain()
                return
            try:
                up_reader, up_writer = await self._open_upstream_tunnel(host, port)
            except Exception as exc:
                self.stats.blocked_connections += 1
                self.stats.last_error = str(exc)
                writer.write(b"HTTP/1.1 502 Bad Gateway\r\nConnection: close\r\n\r\n")
                await writer.drain()
                return

            self.stats.proxied_connections += 1
            rebuilt_first = f"{method} {path_part} HTTP/1.1\r\n".encode("latin-1")
            remaining_headers = raw_req.split(b"\r\n", 1)[1]
            up_writer.write(rebuilt_first + remaining_headers)
            await up_writer.drain()
            await self._relay_bidirectional(reader, writer, up_reader, up_writer)

    # ------------------------------------------------------------------
    # Upstream Tunnel Connectors (Zero Local DNS Resolution)
    # ------------------------------------------------------------------
    async def _open_upstream_tunnel(
        self,
        target_host: str,
        target_port: int,
    ) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        # Localhost self-test carve-out vs anti-port-scan shield
        if _is_loopback_target(target_host):
            if self.allowed_local_port and target_port == self.allowed_local_port:
                return await asyncio.wait_for(
                    asyncio.open_connection("127.0.0.1", target_port),
                    timeout=5.0,
                )
            if self.config.block_localhost_probe:
                raise PermissionError(
                    f"Blocked localhost probe to {target_host}:{target_port}"
                )

        if self.config.scheme == ProxyScheme.BLOCK_ALL:
            raise PermissionError("Sandbox is in offline BLOCK_ALL mode")

        if self.config.scheme == ProxyScheme.DIRECT:
            return await asyncio.wait_for(
                asyncio.open_connection(target_host, target_port),
                timeout=self.connect_timeout,
            )

        if self.config.scheme == ProxyScheme.SOCKS5:
            return await self._connect_via_upstream_socks5(target_host, target_port)

        if self.config.scheme in {ProxyScheme.HTTP, ProxyScheme.HTTPS}:
            return await self._connect_via_upstream_http(
                target_host,
                target_port,
                use_tls=(self.config.scheme == ProxyScheme.HTTPS),
            )

        raise PermissionError(f"Unsupported proxy scheme: {self.config.scheme}")

    async def _connect_via_upstream_socks5(
        self,
        target_host: str,
        target_port: int,
    ) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(self.config.host, self.config.port),
            timeout=self.connect_timeout,
        )
        try:
            has_auth = bool(self.config.username)
            if has_auth:
                writer.write(b"\x05\x02\x00\x02")
            else:
                writer.write(b"\x05\x01\x00")
            await writer.drain()

            resp = await asyncio.wait_for(reader.readexactly(2), timeout=self.connect_timeout)
            if resp[0] != 5 or resp[1] == 0xFF:
                raise ConnectionError("Upstream SOCKS5 rejected auth methods")

            if resp[1] == 2:
                u = self.config.username.encode("utf-8")
                p = self.config.password.encode("utf-8")
                writer.write(b"\x01" + bytes([len(u)]) + u + bytes([len(p)]) + p)
                await writer.drain()
                auth_resp = await asyncio.wait_for(reader.readexactly(2), timeout=self.connect_timeout)
                if auth_resp[1] != 0:
                    raise ConnectionError("Upstream SOCKS5 authentication failed")

            # Always send DOMAINNAME (ATYP=0x03) for hostnames so DNS resolves remotely!
            addr_packet = self._encode_socks5_address(target_host)
            writer.write(b"\x05\x01\x00" + addr_packet + struct.pack("!H", target_port))
            await writer.drain()

            reply = await asyncio.wait_for(reader.readexactly(4), timeout=self.connect_timeout)
            if reply[0] != 5 or reply[1] != 0:
                raise ConnectionError(f"Upstream SOCKS5 connect error code={reply[1]}")

            atyp = reply[3]
            if atyp == 1:
                await reader.readexactly(4 + 2)
            elif atyp == 3:
                ln = (await reader.readexactly(1))[0]
                await reader.readexactly(ln + 2)
            elif atyp == 4:
                await reader.readexactly(16 + 2)

            return reader, writer
        except Exception:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            raise

    @staticmethod
    def _encode_socks5_address(host: str) -> bytes:
        clean = host.strip("[]")
        try:
            ip = ipaddress.ip_address(clean)
            if ip.version == 4:
                return b"\x01" + ip.packed
            return b"\x04" + ip.packed
        except ValueError:
            encoded = clean.encode("idna")
            if len(encoded) > 255:
                raise ValueError("Hostname too long for SOCKS5")
            return b"\x03" + bytes([len(encoded)]) + encoded

    async def _connect_via_upstream_http(
        self,
        target_host: str,
        target_port: int,
        use_tls: bool = False,
    ) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
        ssl_ctx = ssl.create_default_context() if use_tls else None
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(self.config.host, self.config.port, ssl=ssl_ctx),
            timeout=self.connect_timeout,
        )
        try:
            host_fmt = f"[{target_host}]" if ":" in target_host else target_host
            headers = [
                f"CONNECT {host_fmt}:{target_port} HTTP/1.1",
                f"Host: {host_fmt}:{target_port}",
                "Proxy-Connection: keep-alive",
            ]
            if self.config.username:
                token = base64.b64encode(
                    f"{self.config.username}:{self.config.password}".encode("utf-8")
                ).decode("ascii")
                headers.append(f"Proxy-Authorization: Basic {token}")
            payload = ("\r\n".join(headers) + "\r\n\r\n").encode("latin-1")
            writer.write(payload)
            await writer.drain()

            response = await asyncio.wait_for(
                reader.readuntil(b"\r\n\r\n"),
                timeout=self.connect_timeout,
            )
            status_line = response.split(b"\r\n", 1)[0].decode("latin-1", errors="replace")
            if " 200 " not in status_line:
                raise ConnectionError(f"Upstream HTTP CONNECT failed: {status_line}")
            return reader, writer
        except Exception:
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
            raise

    @staticmethod
    async def _relay_bidirectional(
        r1: asyncio.StreamReader,
        w1: asyncio.StreamWriter,
        r2: asyncio.StreamReader,
        w2: asyncio.StreamWriter,
    ) -> None:
        async def pipe(src: asyncio.StreamReader, dst: asyncio.StreamWriter) -> None:
            try:
                while True:
                    chunk = await src.read(65536)
                    if not chunk:
                        break
                    dst.write(chunk)
                    await dst.drain()
            except Exception:
                pass
            finally:
                try:
                    if dst.can_write_eof():
                        dst.write_eof()
                except Exception:
                    pass

        t1 = asyncio.create_task(pipe(r1, w2))
        t2 = asyncio.create_task(pipe(r2, w1))
        await asyncio.wait([t1, t2], return_when=asyncio.ALL_COMPLETED)
        for w in (w1, w2):
            try:
                w.close()
            except Exception:
                pass
