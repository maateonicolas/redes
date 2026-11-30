"""Contrato compartido entre el recolector y el análisis."""

from dataclasses import dataclass

PROTOCOLS = ("HTTP/2", "HTTP/3")
RATE_MBIT = 100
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


@dataclass(frozen=True)
class Condition:
    delay_ms: int
    loss_pct: float
