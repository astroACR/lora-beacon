"""EventoRadio: un paquete recibido, normalizado (plan, sección 4 del prompt).

El adaptador serie Meshtastic (P8) y el simulador entregan EventoRadio a una única asyncio.Queue.
De ahí en adelante nadie sabe de dónde vino: la ingesta lo guarda en la tabla evento y el motor
lo aplica. Las horas llevan zona horaria; ts_rx es la hora local del servidor al recibirlo.

En la tabla evento (B3) los campos sin columna propia van en `extra` (JSON). `a_evento_nuevo` y
`desde_evento` hacen la ida y la vuelta, así el motor puede reconstruirse desde la BD al arrancar.
"""

from __future__ import annotations

from dataclasses import dataclass, fields
from datetime import datetime
from typing import Any

from ..db import tiempo
from ..db.modelos import Evento, EventoNuevo, TipoEvento
from .puerto_privado import EstadoLocal, Modo

UINT32_MAX = 0xFFFF_FFFF

# Campos que no tienen columna en evento y viajan en `extra`. Los de telemetría usan el nombre de
# DeviceMetrics de Meshtastic (B3: "en telemetría: channel_utilization y air_util_tx").
_EXTRA = (
    "channel_utilization",
    "air_util_tx",
    "voltage",
    "mayday_id",
    "modo",
    "estado_local",
    "contador",
    "tiene_clave_gw",
    "ts_fix",
    "n_envio",
    "seg_quieto",
    "ts_ultimo_movimiento",
    "numero_servicio",
    "temp_ambiente_c",
)
# Campos de `extra` que son horas: se guardan como texto ISO (db/tiempo.py).
_EXTRA_HORAS = ("ts_fix", "ts_ultimo_movimiento")


class ErrorEvento(ValueError):
    """Un EventoRadio mal formado: lo rechaza la fuente antes de llegar a la cola."""


@dataclass(frozen=True)
class EventoRadio:
    node_id: int  # número de nodo de origen (uint32 de Meshtastic), tal como llegó
    tipo: TipoEvento
    ts_rx: datetime  # hora local del servidor al recibirlo
    ts_tx: datetime | None = None  # hora de envío que informa el nodo; None = sin hora válida (D51)
    # Posición (WGS-84). En el mayday y la cancelación es la "última posición conocida" (B2, D51).
    lat: float | None = None
    lon: float | None = None
    alt_m: float | None = None
    ts_fix: datetime | None = None  # hora del fix de esa posición, reloj del nodo; None = sin hora (D62)
    # Telemetría y sensores
    temp_c: float | None = None
    temp_ambiente_c: float | None = None
    bat_pct: int | None = None  # 101 = alimentación externa en Meshtastic (PV)
    voltage: float | None = None
    presion_hpa: float | None = None
    channel_utilization: float | None = None  # % (DeviceMetrics)
    air_util_tx: float | None = None  # % (DeviceMetrics)
    # Recepción en el gateway (SIS-DAT-03)
    rssi: int | None = None
    snr: float | None = None
    hops: int | None = None  # hop_start - hop_limit
    # Puerto privado (PROVISORIO, ver puerto_privado.py)
    mayday_id: int | None = None  # D50: en el mayday, la cancelación y el latido con mayday activo (D51)
    modo: Modo | None = None
    estado_local: EstadoLocal | None = None
    contador: int | None = None  # parte en 0 al arrancar; si baja, el equipo se reinició (D62)
    tiene_clave_gw: bool | None = None  # ¿tiene el node_id y la clave pública del gateway? (SW-INT-03)
    n_envio: int | None = None  # mayday y cancelación: 0 = primer envío, +1 por repetición (D62)
    seg_quieto: int | None = None  # inmovilidad: segundos sin movimiento al enviar (D62)
    ts_ultimo_movimiento: datetime | None = None  # inmovilidad: reloj del nodo; None = sin hora (D62)
    numero_servicio: int | None = None  # latido: número único del voluntario (0/None = sin asignar)

    def __post_init__(self) -> None:
        if not 0 <= self.node_id <= UINT32_MAX:
            raise ErrorEvento(f"node_id fuera de rango: {self.node_id}")
        try:
            object.__setattr__(self, "tipo", TipoEvento(self.tipo))
            if self.modo is not None:
                object.__setattr__(self, "modo", Modo(self.modo))
            if self.estado_local is not None:
                object.__setattr__(self, "estado_local", EstadoLocal(self.estado_local))
        except ValueError as e:
            raise ErrorEvento(str(e)) from None
        for nombre in ("ts_rx", "ts_tx", "ts_fix", "ts_ultimo_movimiento"):
            ts = getattr(self, nombre)
            if ts is not None and ts.utcoffset() is None:
                raise ErrorEvento(f"{nombre} debe traer zona horaria")
        if (self.lat is None) != (self.lon is None):
            raise ErrorEvento("lat y lon van juntas")
        if self.ts_fix is not None and self.lat is None:
            raise ErrorEvento("la hora del fix acompaña a una posición")
        for nombre in ("n_envio", "seg_quieto", "contador", "numero_servicio"):
            v = getattr(self, nombre)
            if v is not None and v < 0:
                raise ErrorEvento(f"{nombre} negativo: {v}")
        if self.mayday_id is not None and not 0 <= self.mayday_id <= UINT32_MAX:
            raise ErrorEvento(f"mayday_id fuera de rango: {self.mayday_id}")
        if self.tipo in (TipoEvento.MAYDAY, TipoEvento.CANCELACION, TipoEvento.CONFIRMACION) and self.mayday_id is None:
            raise ErrorEvento(f"un evento '{self.tipo}' exige mayday_id (D50)")
        if self.tipo is TipoEvento.TERMICA and self.temp_c is None:
            raise ErrorEvento("la alerta térmica trae la temperatura (B2)")
        if self.bat_pct is not None and self.bat_pct < 0:
            raise ErrorEvento(f"bat_pct negativo: {self.bat_pct}")
        if self.hops is not None and self.hops < 0:
            raise ErrorEvento(f"hops negativo: {self.hops}")

    @property
    def tiene_posicion(self) -> bool:
        return self.lat is not None

    def a_evento_nuevo(self, incidente_id: int | None) -> EventoNuevo:
        extra: dict[str, Any] = {}
        for nombre in _EXTRA:
            v = getattr(self, nombre)
            if v is None:
                continue
            if nombre in ("modo", "estado_local"):
                v = str(v)
            elif nombre in _EXTRA_HORAS:
                v = tiempo.a_texto(v)
            extra[nombre] = v
        return EventoNuevo(
            node_id=self.node_id,
            tipo=self.tipo,
            ts_rx=self.ts_rx,
            incidente_id=incidente_id,
            ts_tx=self.ts_tx,
            lat=self.lat,
            lon=self.lon,
            alt_m=self.alt_m,
            presion_hpa=self.presion_hpa,
            temp_c=self.temp_c,
            bat_pct=self.bat_pct,
            rssi=self.rssi,
            snr=self.snr,
            hops=self.hops,
            extra=extra or None,
        )

    @classmethod
    def desde_evento(cls, e: Evento) -> EventoRadio:
        """El EventoRadio que se guardó como `e` (para reconstruir el motor al arrancar)."""
        extra = e.extra or {}
        desconocidos = extra.keys() - set(_EXTRA)
        if desconocidos:
            raise ErrorEvento(f"evento {e.id}: campos desconocidos en extra: {sorted(desconocidos)}")
        directos = {f.name for f in fields(cls)} - set(_EXTRA)
        valores = {n: getattr(e, n) for n in directos}
        extra = {k: tiempo.desde_texto(v) if k in _EXTRA_HORAS else v for k, v in extra.items()}
        return cls(**valores, **extra)
