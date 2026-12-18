"""Small local Blynk receiver for stock PLAATO Keg scales (no cloud)."""

from __future__ import annotations

import asyncio
import logging
import secrets
from collections.abc import Callable
from contextlib import suppress
from ipaddress import IPv4Address, IPv4Network
from struct import Struct
from typing import Protocol

_LOGGER = logging.getLogger(__name__)
HEADER = Struct("!BHH")
MAX_BODY = 2048
IDLE_TIMEOUT = 75
LOGIN_TIMEOUT = 10
LOCAL = tuple(
    IPv4Network(s)
    for s in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")
)
LOGIN = (2, 29)
OK, DENIED = 200, 9


class Receiver(Protocol):
    def connection(self, online: bool) -> None: ...
    def receive(self, pin: int, value: str) -> None: ...


def command(pin: int, value: int) -> bytes:
    """Encode a server-side virtual write."""
    body = b"\0".join((b"vw", str(pin).encode(), str(value).encode()))
    return HEADER.pack(20, secrets.randbelow(65535) + 1, len(body)) + body


async def read_frame(reader: asyncio.StreamReader) -> tuple[int, int, bytes]:
    kind, seq, size = HEADER.unpack(await reader.readexactly(HEADER.size))
    if kind == 0:  # Response: the size field is the status and there is no body.
        return kind, seq, b""
    if size > MAX_BODY:
        raise ValueError("Oversized packet")
    return kind, seq, await reader.readexactly(size)


def virtual_write(body: bytes) -> tuple[int, str] | None:
    fields = body.rstrip(b"\0").split(b"\0")
    if (
        len(fields) != 3
        or fields[0] != b"vw"
        or len(fields[1]) > 3
        or not fields[1].isdigit()
    ):
        return None
    if len(fields[2]) > 64:
        return None
    return int(fields[1]), fields[2].decode("utf-8", "replace").strip()


class Listener:
    """One bounded IPv4 server per port. Each token owns only its own session."""

    def __init__(self) -> None:
        self.targets: dict[bytes, Receiver] = {}
        self.clients: dict[bytes, asyncio.StreamWriter] = {}
        self.tasks: set[asyncio.Task] = set()
        self.server: asyncio.Server | None = None

    async def start(self, port: int, host: str = "0.0.0.0") -> None:
        self.server = await asyncio.start_server(
            self._accept, host, port, limit=8192, backlog=16
        )

    def add(self, token: str, receiver: Receiver) -> Callable[[], None]:
        key = token.encode("ascii")
        if len(key) != 32 or key in self.targets:
            raise ValueError("Invalid or duplicate token")
        self.targets[key] = receiver

        def remove() -> None:
            if self.targets.get(key) is receiver:
                del self.targets[key]
                if previous := self.clients.pop(key, None):
                    previous.close()
                    receiver.connection(False)

        return remove

    async def close(self) -> None:
        server, self.server = self.server, None
        if server:
            server.close()
        for writer in self.clients.values():
            writer.close()
        for task in self.tasks:
            task.cancel()
        if self.tasks:
            await asyncio.gather(*self.tasks, return_exceptions=True)
        if server:
            await server.wait_closed()

    def _accept(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        peer = writer.get_extra_info("peername")
        if (
            not self.server
            or not peer
            or len(self.tasks) >= 24
            or not any(IPv4Address(peer[0]) in net for net in LOCAL)
        ):
            writer.close()
            return
        task = asyncio.create_task(self._serve(reader, writer), name="PLAATO Keg TCP")
        self.tasks.add(task)
        task.add_done_callback(self.tasks.discard)

    async def _serve(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        key = None
        target = None
        try:
            loop = asyncio.get_running_loop()
            deadline = loop.time() + LOGIN_TIMEOUT
            while self.server is not None:
                async with asyncio.timeout(
                    IDLE_TIMEOUT if target else deadline - loop.time()
                ):
                    kind, seq, body = await read_frame(reader)
                if key is not None and self.clients.get(key) is not writer:
                    break
                if kind == 0:
                    continue
                if kind in LOGIN:
                    candidate = body.removesuffix(b"\0")
                    if (
                        len(candidate) != 32
                        or candidate not in self.targets
                        or key is not None
                    ):
                        writer.write(HEADER.pack(0, seq, DENIED))
                        async with asyncio.timeout(2):
                            await writer.drain()
                        break
                    key = candidate
                    target = self.targets[key]
                    if previous := self.clients.get(key):
                        previous.close()
                    self.clients[key] = writer
                    target.connection(True)
                elif not target and kind not in (6, 17):
                    break
                writer.write(HEADER.pack(0, seq, OK))
                async with asyncio.timeout(3):
                    await writer.drain()
                if (
                    target
                    and self.clients.get(key) is writer
                    and kind == 20
                    and (parsed := virtual_write(body))
                ):
                    target.receive(*parsed)
        except (asyncio.IncompleteReadError, OSError, TimeoutError, ValueError):
            pass
        except Exception:
            _LOGGER.exception("PLAATO Keg receiver error")
        finally:
            if target and self.clients.get(key) is writer:
                del self.clients[key]
                target.connection(False)
            writer.close()
            with suppress(OSError, TimeoutError):
                async with asyncio.timeout(2):
                    await writer.wait_closed()

    async def set_metric_weight(self, token: str) -> None:
        """Explicit user request only. Never write hardware calibration or tare."""
        key = token.encode("ascii")
        writer = self.clients.get(key)
        if not writer or writer.is_closing():
            raise ConnectionError
        async with asyncio.timeout(5):
            for pin in (71, 75):
                if self.clients.get(key) is not writer:
                    raise ConnectionError
                writer.write(command(pin, 1))
                await writer.drain()
                await asyncio.sleep(0.35)
            # Some firmwares do not echo settings. Reconnect for a fresh unit report.
            if self.clients.get(key) is writer:
                writer.close()
