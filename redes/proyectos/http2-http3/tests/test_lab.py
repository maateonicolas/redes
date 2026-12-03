import asyncio
from pathlib import Path
from unittest.mock import Mock

import certifi
import httpx
import pytest
from aioquic.quic.configuration import QuicConfiguration
from aioquic.quic.connection import QuicConnection
from aioquic.quic.events import HandshakeCompleted

from http23lab import clients, netem
from http23lab.analysis import plot, summarize, tree_report
from http23lab.schema import METRICS, Condition


def test_http2_rejects_http11_fallback(monkeypatch):
    def respond(request):
        return httpx.Response(200, extensions={"http_version": b"HTTP/1.1"})

    client_factory = httpx.AsyncClient

    def mocked_client(**kwargs):
        return client_factory(transport=httpx.MockTransport(respond), **kwargs)

    monkeypatch.setattr(clients.httpx, "AsyncClient", mocked_client)
    ca = Path(certifi.where()).read_text(encoding="ascii")
    row = asyncio.run(clients.attempt("HTTP/2", ca, 1))
    assert row["protocolo_negociado"] == "HTTP/1.1"
    assert row["resultado"] == "error"
    assert row["caudal_mbps"] is None


def test_http3_uses_handshake_alpn():
    async def check():
        connection = QuicConnection(configuration=QuicConfiguration(is_client=True))
        transfer = clients.Transfer("HTTP/3")
        protocol = clients.Http3Protocol(connection, transfer=transfer)
        protocol.quic_event_received(
            HandshakeCompleted(alpn_protocol=None, early_data_accepted=False, session_resumed=False)
        )
        with pytest.raises(ValueError, match="Negociación incorrecta"):
            await protocol.get()
        assert not transfer.negotiated

    asyncio.run(check())


def test_netem_restores_noqueue_on_exception(monkeypatch):
    installed = {
        "kind": "netem",
        "handle": netem.HANDLE,
        "options": {
            "delay": {"delay": 0.04},
            "loss-random": {"loss": 0.01},
        },
        "packets": 0,
        "drops": 0,
    }
    noqueue = {"kind": "noqueue"}
    monkeypatch.setattr(
        netem.Egress, "root", Mock(side_effect=[noqueue, installed, installed, noqueue])
    )
    command = Mock()
    monkeypatch.setattr(netem, "command", command)
    with pytest.raises(OSError, match="fallo de prueba"):
        with netem.Egress("cliente", "eth0", "192.0.2.2").shaped(Condition(40, 1)):
            raise OSError("fallo de prueba")
    assert command.call_args.args == (
        "cliente", "tc", "qdisc", "del", "dev", "eth0", "root", "handle", netem.HANDLE
    )


@pytest.mark.parametrize("fail", [False, True])
def test_two_egresses_restore_even_if_return_setup_fails(monkeypatch, fail):
    queues = {"cliente": {"kind": "noqueue"}, "caddy": {"kind": "noqueue"}}
    installed = {
        "kind": "netem", "handle": netem.HANDLE, "packets": 0, "drops": 0,
        "options": {"delay": {"delay": 0.04}, "loss-random": {"loss": 0.01}},
    }

    def command(container, *args):
        if args[2] == "replace":
            queues[container] = installed
            if fail and container == "caddy":
                raise RuntimeError("fallo tras instalar la cola")
        elif args[2] == "del":
            queues[container] = {"kind": "noqueue"}

    monkeypatch.setattr(netem, "command", command)
    monkeypatch.setattr(netem.Egress, "root", lambda self: queues[self.container])
    ida = netem.Egress("cliente", "eth0", "192.0.2.2")
    vuelta = netem.Egress("caddy", "eth0", "192.0.2.3")
    with pytest.raises(RuntimeError, match="fallo"):
        with ida.shaped(Condition(40, 1)), vuelta.shaped(Condition(40, 1)):
            assert queues == {"cliente": installed, "caddy": installed}
            raise RuntimeError("fallo durante la medición")
    assert queues == {"cliente": {"kind": "noqueue"}, "caddy": {"kind": "noqueue"}}


def test_analysis_handles_conditions_without_valid_data(tmp_path):
    groups = {(40, 1, 100): []}
    summary, comparisons, series = summarize(groups)
    assert all(row["validas"] == 0 and row["mediana"] is None for row in summary)
    assert comparisons[0]["pares_validos"] == 0
    assert "datos insuficientes" in tree_report(comparisons)
    plot(tmp_path, "origen.csv", groups, series)
    assert {path.stem for path in tmp_path.glob("*.png")} == set(METRICS)


def test_paired_summary_uses_only_shared_repetitions():
    def sample(value):
        return dict.fromkeys(METRICS, value) | {"valida_analisis": "si"}

    groups = {
        (0, 0, 100): [
            ("HTTP/2", 1, sample(2)),
            ("HTTP/2", 2, sample(6)),
            ("HTTP/3", 2, sample(4)),
        ]
    }
    summary, comparisons, _ = summarize(groups)
    assert summary[0]["validas"] == 2
    assert summary[0]["mediana"] == 4
    assert summary[0]["iqr"] == 2
    assert comparisons[0]["pares_validos"] == 1
    assert comparisons[0]["dif_mediana_duracion_ms"] == -2
    assert comparisons[0]["menor_mediana_duracion"] == "HTTP/3"
