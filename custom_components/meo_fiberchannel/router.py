"""Async telnet client and DHCP table parser for the MEO fiber gateway.

This module deliberately has no Home Assistant imports so it can be tested
on its own. Python 3.13 removed ``telnetlib``, so a tiny telnet layer (just
enough IAC negotiation to talk to the router CLI) is implemented here.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass

from .const import DEFAULT_PORT, DHCP_COMMAND

_LOGGER = logging.getLogger(__name__)

# Telnet protocol bytes
IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240

ANSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
LOGIN_RE = re.compile(r"(?i)(?:login|user\s?name)\s*:\s*$")
PASSWORD_RE = re.compile(r"(?i)password\s*:\s*$")
FAILURE_RE = re.compile(r"(?i)(?:incorrect|invalid|failed|denied)")
# A shell prompt: a short line (no table characters) ending in > # or $
PROMPT_RE = re.compile(r"(?:^|\n)[^\n|+]{0,40}[>#$]\s*$")

_MAC_RE = re.compile(r"^[0-9a-f]{2}([:_-])[0-9a-f]{2}(?:\1[0-9a-f]{2}){4}$", re.I)


class RouterError(Exception):
    """Base error for router communication."""


class RouterConnectionError(RouterError):
    """Router unreachable, closed the connection, or timed out."""


class RouterTimeout(RouterConnectionError):
    """A read timed out (the connection may still be open)."""


class RouterAuthError(RouterError):
    """Login rejected by the router."""


def normalize_mac(value: str | None) -> str | None:
    """Return a lowercase colon-separated MAC, or None if not a MAC."""
    if not value:
        return None
    value = value.strip()
    match = _MAC_RE.match(value)
    if not match:
        return None
    digits = value.lower().replace(match.group(1), "")
    return ":".join(digits[i : i + 2] for i in range(0, 12, 2))


@dataclass(frozen=True, slots=True)
class RouterDevice:
    """A row of the router's DHCP lease table."""

    mac: str
    ip: str
    hostname: str
    expires: str
    port: str
    active: bool
    lease_type: str


def parse_dhcp_leases(output: str) -> list[RouterDevice]:
    """Parse the ASCII table printed by ``lan/dhcp/show``."""
    devices: dict[str, RouterDevice] = {}
    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 7:
            continue
        hostname, mac_raw, ip, expires, port, active, lease_type = cells[:7]
        mac = normalize_mac(mac_raw)
        if mac is None:  # title row, column header row
            continue
        device = RouterDevice(
            mac=mac,
            ip=ip,
            hostname=hostname,
            expires=expires,
            port=port,
            active=active.lower() == "true",
            lease_type=lease_type,
        )
        existing = devices.get(mac)
        if existing is None or (device.active and not existing.active):
            devices[mac] = device
    return list(devices.values())


class _TelnetSession:
    """One telnet connection to the router CLI."""

    def __init__(self, host: str, port: int, timeout: float) -> None:
        self._host = host
        self._port = port
        self._timeout = timeout
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._buf = ""
        self._pending = b""

    async def open(self) -> None:
        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self._host, self._port), self._timeout
            )
        except (OSError, TimeoutError) as err:
            raise RouterConnectionError(
                f"Cannot connect to {self._host}:{self._port}: {err}"
            ) from err

    async def close(self) -> None:
        if self._writer is None:
            return
        try:
            self._writer.close()
            await asyncio.wait_for(self._writer.wait_closed(), 2)
        except (OSError, TimeoutError):
            pass
        self._writer = None

    def _write(self, data: bytes) -> None:
        assert self._writer is not None
        self._writer.write(data)

    def _process(self, data: bytes) -> str:
        """Strip telnet negotiation (refusing every option) and decode."""
        data = self._pending + data
        self._pending = b""
        out = bytearray()
        i, n = 0, len(data)
        while i < n:
            byte = data[i]
            if byte != IAC:
                out.append(byte)
                i += 1
                continue
            if i + 1 >= n:
                self._pending = data[i:]
                break
            cmd = data[i + 1]
            if cmd == IAC:
                out.append(IAC)
                i += 2
            elif cmd in (DO, DONT, WILL, WONT):
                if i + 2 >= n:
                    self._pending = data[i:]
                    break
                opt = data[i + 2]
                if cmd == DO:
                    self._write(bytes([IAC, WONT, opt]))
                elif cmd == WILL:
                    self._write(bytes([IAC, DONT, opt]))
                i += 3
            elif cmd == SB:
                end = data.find(bytes([IAC, SE]), i + 2)
                if end == -1:
                    self._pending = data[i:]
                    break
                i = end + 2
            else:
                i += 2
        return bytes(out).decode("utf-8", errors="ignore").replace("\r", "")

    async def _read_until(
        self, patterns: list[re.Pattern[str]], timeout: float
    ) -> tuple[int, str]:
        """Read until one pattern matches the buffer; return (index, text)."""
        assert self._reader is not None
        loop = asyncio.get_running_loop()
        deadline = loop.time() + timeout
        while True:
            for idx, pattern in enumerate(patterns):
                if pattern.search(self._buf):
                    text, self._buf = self._buf, ""
                    return idx, text
            remaining = deadline - loop.time()
            if remaining <= 0:
                raise RouterTimeout("Timed out waiting for the router")
            try:
                data = await asyncio.wait_for(self._reader.read(4096), remaining)
            except TimeoutError:
                continue
            except OSError as err:
                raise RouterConnectionError(f"Connection error: {err}") from err
            if not data:
                raise RouterConnectionError("Connection closed by the router")
            self._buf = ANSI_RE.sub("", self._buf + self._process(data))

    async def login(self, username: str, password: str) -> None:
        try:
            await self._read_until([LOGIN_RE], 5)
        except RouterTimeout:
            # Some CLIs only show the prompt after a keypress.
            self._write(b"\r\n")
            await self._read_until([LOGIN_RE], self._timeout)
        self._write(username.encode() + b"\r\n")
        await self._read_until([PASSWORD_RE], self._timeout)
        self._write(password.encode() + b"\r\n")
        idx, _ = await self._read_until([FAILURE_RE, LOGIN_RE, PROMPT_RE], self._timeout)
        if idx != 2:
            raise RouterAuthError("Router rejected the login or password")

    async def run(self, command: str) -> str:
        self._write(command.encode() + b"\r\n")
        try:
            _, text = await self._read_until([PROMPT_RE], self._timeout)
        except RouterTimeout:
            # Prompt style unknown: accept the output if the table arrived.
            text, self._buf = self._buf, ""
            if "DHCP Leases" not in text:
                raise
        return text

    async def logout(self) -> None:
        try:
            self._write(b"exit\r\n")
            await self._writer.drain()  # type: ignore[union-attr]
        except (OSError, AssertionError):
            pass


class MeoRouterClient:
    """Fetch the DHCP lease table from the router over telnet."""

    def __init__(
        self,
        host: str,
        username: str,
        password: str,
        port: int = DEFAULT_PORT,
        timeout: float = 10.0,
    ) -> None:
        self._host = host
        self._username = username
        self._password = password
        self._port = port
        self._timeout = timeout

    async def async_get_dhcp_leases(self) -> list[RouterDevice]:
        session = _TelnetSession(self._host, self._port, self._timeout)
        try:
            await session.open()
            await session.login(self._username, self._password)
            output = await session.run(DHCP_COMMAND)
            await session.logout()
        finally:
            await session.close()

        leases = parse_dhcp_leases(output)
        if not leases and "DHCP Leases" not in output:
            _LOGGER.debug("Unexpected output from %s: %r", DHCP_COMMAND, output)
            raise RouterError(f"Unexpected output from '{DHCP_COMMAND}'")
        return leases
