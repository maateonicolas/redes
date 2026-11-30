"""Una conexión nueva y una descarga íntegra por intento."""

import asyncio
import hashlib
import ssl
import time
from dataclasses import dataclass
from importlib.metadata import version

import httpx
from aioquic.asyncio import QuicConnectionProtocol, connect
from aioquic.h3.connection import H3Connection
from aioquic.h3.events import DataReceived, HeadersReceived
from aioquic.quic.configuration import QuicConfiguration
from aioquic.quic.events import ConnectionTerminated, HandshakeCompleted, StreamReset

from .schema import PAYLOAD_BYTES, PROTOCOLS

HOST = "caddy"
PATH = "/payload.bin"
URL = f"https://{HOST}{PATH}"
REQUEST_HEADERS = {"accept-encoding": "identity", "user-agent": "http23lab"}
PAYLOAD_SHA256 = hashlib.sha256(bytes(PAYLOAD_BYTES)).digest()
CLIENTS = dict(zip(PROTOCOLS, ("httpx", "aioquic"), strict=True))


@dataclass
class Transfer:
    requested: str
    start: float = 0
    negotiated: str = ""
    alpn: str = ""
    ttfb_ms: float | None = None
    duration_ms: float | None = None
    received: int = 0
    quic_error: str = ""

    def __post_init__(self) -> None:
        self.digest = hashlib.sha256()

    def headers(self, status: int, content_encoding: str) -> None:
        self.ttfb_ms = (time.perf_counter() - self.start) * 1000
        if self.negotiated != self.requested:
            raise ValueError(
                f"Negociación incorrecta: se solicitó {self.requested} "
                f"y se negoció {self.negotiated or 'ningún protocolo'}."
            )
        if status != 200:
            raise ValueError(f"Caddy devolvió HTTP {status}.")
        if content_encoding.lower() not in ("", "identity"):
            raise ValueError(f"Codificación de contenido inesperada: {content_encoding}.")

    def body(self, data: bytes) -> None:
        self.received += len(data)
        if self.received > PAYLOAD_BYTES:
            raise ValueError("El cuerpo supera el tamaño de prueba.")
        self.digest.update(data)

    def finish(self) -> None:
        self.duration_ms = (time.perf_counter() - self.start) * 1000
        if self.ttfb_ms is None:
            raise ValueError("La respuesta terminó sin cabeceras finales.")
        if self.received != PAYLOAD_BYTES or self.digest.digest() != PAYLOAD_SHA256:
            raise ValueError("El contenido recibido no coincide con el archivo de prueba.")


async def get_http2(
    transfer: Transfer, tls: ssl.SSLContext, deadline: asyncio.Timeout
) -> None:
    async with httpx.AsyncClient(http2=True, verify=tls, trust_env=False, timeout=None) as client:
        transfer.start = time.perf_counter()
        async with client.stream("GET", URL, headers=REQUEST_HEADERS) as response:
            transfer.negotiated = response.http_version
            transfer.alpn = "h2" if response.http_version == "HTTP/2" else ""
            transfer.headers(response.status_code, response.headers.get("content-encoding", ""))
            async for data in response.aiter_raw():
                transfer.body(data)
            transfer.finish()
            deadline.reschedule(None)


class Http3Protocol(QuicConnectionProtocol):
    def __init__(self, *args, transfer: Transfer, **kwargs):
        super().__init__(*args, **kwargs)
        self.transfer = transfer
        self.http = None
        self.request_stream = None
        self.done = asyncio.get_running_loop().create_future()

    async def get(self) -> None:
        if self.http is None:
            raise ValueError(f"Negociación incorrecta: ALPN QUIC {self.transfer.alpn!r}.")
        self.request_stream = self._quic.get_next_available_stream_id()
        self.http.send_headers(
            self.request_stream,
            [
                (b":method", b"GET"),
                (b":scheme", b"https"),
                (b":authority", HOST.encode()),
                (b":path", PATH.encode()),
                *((name.encode(), value.encode()) for name, value in REQUEST_HEADERS.items()),
            ],
            end_stream=True,
        )
        self.transmit()
        await self.done

    def quic_event_received(self, event) -> None:
        if isinstance(event, HandshakeCompleted):
            self.transfer.alpn = event.alpn_protocol or ""
            self.transfer.negotiated = {"h3": "HTTP/3"}.get(
                self.transfer.alpn, self.transfer.alpn
            )
            if self.transfer.negotiated == "HTTP/3":
                self.http = H3Connection(self._quic)
        if isinstance(event, ConnectionTerminated):
            reason = event.reason_phrase or "sin detalle"
            self.transfer.quic_error = f"Cierre QUIC ({event.error_code}): {reason}."
            if self.request_stream is not None and not self.done.done():
                self.done.set_exception(ConnectionError(self.transfer.quic_error))
            return
        if self.http is None:
            return
        try:
            if isinstance(event, StreamReset) and event.stream_id == self.request_stream:
                raise ConnectionError(f"Flujo QUIC reiniciado ({event.error_code}).")
            for message in self.http.handle_event(event):
                self.receive(message)
        except (ValueError, ConnectionError) as exc:
            if not self.done.done():
                self.done.set_exception(exc)

    def receive(self, message) -> None:
        if (
            not isinstance(message, (HeadersReceived, DataReceived))
            or message.stream_id != self.request_stream
            or self.done.done()
        ):
            return
        if isinstance(message, HeadersReceived):
            headers = dict(message.headers)
            if b":status" in headers:
                status = int(headers[b":status"])
                if status >= 200:
                    self.transfer.headers(status, headers.get(b"content-encoding", b"").decode())
        else:
            self.transfer.body(message.data)
        if message.stream_ended:
            self.transfer.finish()
            self.done.set_result(None)


async def get_http3(transfer: Transfer, ca: str, deadline: asyncio.Timeout) -> None:
    config = QuicConfiguration(
        is_client=True,
        alpn_protocols=["h3"],
        verify_mode=ssl.CERT_REQUIRED,
        cadata=ca.encode("ascii"),
        congestion_control_algorithm="reno",
    )
    transfer.start = time.perf_counter()
    async with connect(
        HOST, 443, configuration=config,
        create_protocol=lambda *args, **kwargs: Http3Protocol(
            *args, **kwargs, transfer=transfer
        ),
    ) as protocol:
        await protocol.get()
        deadline.reschedule(None)


async def attempt(requested: str, ca: str, timeout: float) -> dict:
    transfer = Transfer(requested)
    tls = ssl.create_default_context(cadata=ca) if requested == "HTTP/2" else None
    if tls:
        tls.minimum_version = ssl.TLSVersion.TLSv1_3
    error = ""
    try:
        async with asyncio.timeout(timeout) as deadline:
            if tls:
                await get_http2(transfer, tls, deadline)
            else:
                await get_http3(transfer, ca, deadline)
    except TimeoutError:
        error = f"Tiempo límite de {timeout:g} s agotado al negociar o descargar."
    except (httpx.HTTPError, OSError, ValueError) as exc:
        error = f"{type(exc).__name__}: {exc or transfer.quic_error or 'conexión fallida'}"

    client = CLIENTS[requested]
    config = f"url={URL}, TLS=1.3 con CA de Caddy, conexión nueva, timeout={timeout:g}s"
    config += ", HTTP/2 habilitado, sin proxy" if tls else ", ALPN=h3, Reno en cliente"
    if error and not transfer.negotiated:
        error = f"Sin negociación {requested} confirmada. {error}"
    return {
        "protocolo_negociado": transfer.negotiated,
        "alpn": transfer.alpn,
        "ttfb_ms": transfer.ttfb_ms,
        "duracion_ms": transfer.duration_ms,
        "bytes_recibidos": transfer.received,
        "caudal_mbps": (
            transfer.received * 8 / (1000 * transfer.duration_ms)
            if not error and transfer.duration_ms else None
        ),
        "resultado": "error" if error else "ok",
        "error": error,
        "cliente": f"{client} {version(client)}",
        "cliente_config": config,
    }
