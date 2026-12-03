"""Contrato compartido entre el recolector y el análisis."""

from dataclasses import dataclass

PROTOCOLS = ("HTTP/2", "HTTP/3")
MODE = "bidireccional"
TOPOLOGY = "bridge_ipv4_dos_egresos"
PAYLOAD_BYTES = 1024 * 1024
MEASUREMENT = "medicion"
WARMUP = "calentamiento"

METRICS = {
    "ttfb_ms": ("Tiempo hasta el primer byte (TTFB)", "ms"),
    "duracion_ms": ("Duración total", "ms"),
    "caudal_mbps": ("Caudal útil", "Mbit/s"),
}

FIELDS = (
    "ejecucion_id", "fecha_utc", "fase", "protocolo_solicitado", "protocolo_negociado",
    "alpn", "ip_servidor", "interfaz_cliente", "retardo_ms", "perdida_pct", "tasa_mbit",
    "netem_verificado", "netem_antes", "netem_despues", "repeticion", "orden",
    "ttfb_ms", "duracion_ms", "bytes_recibidos", "caudal_mbps", "resultado", "error",
    "cliente", "cliente_config", "semilla_orden",
)

PATH_FIELDS = (
    "modo_degradacion", "topologia", "escenario", "ip_cliente", "interfaz_servidor",
    "retardo_ida_ms", "perdida_ida_pct", "retardo_vuelta_ms", "perdida_vuelta_pct",
    "netem_vuelta_antes", "netem_vuelta_despues",
)


@dataclass(frozen=True)
class Condition:
    delay_ms: int
    loss_pct: float

    @property
    def baseline(self) -> bool:
        return self.delay_ms == 0 and self.loss_pct == 0
