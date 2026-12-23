"""Exportación del registro completo desde `evento` (SIS-DAT-03, A13, D36)."""

from __future__ import annotations

import json
from typing import Any

import aiosqlite

from ..config import Parametros
from ..db import eventos, incidentes, personal, tiempo
from ..db.modelos import Incidente
from . import a_csv, hora_local, texto_utm


async def exportar_registro(c: aiosqlite.Connection, inc: Incidente, p: Parametros) -> bytes:
    """Exporta todos los paquetes `evento` del incidente con coordenadas UTM WGS-84."""
    asigs = await incidentes.asignaciones(c, inc.id)
    bomberos = {b.id: b.nombre for b in await personal.bomberos(c)}
    asig_por_eq: dict[str, list[tuple[str, Any, Any]]] = {}
    for a in asigs:
        asig_por_eq.setdefault(a.dispositivo_id, []).append(
            (bomberos.get(a.bombero_id, str(a.bombero_id)), a.desde, a.hasta)
        )

    evs = await eventos.listar(c, incidente_id=inc.id)
    filas: list[list[Any]] = [
        [
            "Registro completo de eventos LoRa Beacon",
            "Incidente",
            inc.nombre,
            "Tipo",
            inc.tipo,
            "Inicio",
            hora_local(inc.inicio),
            "Fin",
            hora_local(inc.fin),
            "Modo sombra",  # D107: la marca va en las cuatro exportaciones
            "Sí" if inc.modo_sombra else "No",
        ],
        [
            "ID evento",
            "Hora recepción (ts_rx)",
            "Hora envío (ts_tx)",
            "Node ID",
            "Equipo",
            "Bombero",
            "Tipo paquete",
            "UTM Zona",
            "UTM Este (m)",
            "UTM Norte (m)",
            "Posición UTM (WGS-84)",
            "Altitud (m)",
            "Presión (hPa)",
            "Temp (°C)",
            "Batería (%)",
            "RSSI (dBm)",
            "SNR (dB)",
            "Saltos",
            "Uso canal (%)",
            "Aire TX (%)",
            "Extra JSON",
        ],
    ]
    for e in evs:
        bombero = ""
        if e.dispositivo_id:
            for nombre, desde, hasta in asig_por_eq.get(e.dispositivo_id, ()):
                if desde <= e.ts_rx and (hasta is None or e.ts_rx < hasta):
                    bombero = nombre
                    break
        zb, este, norte, utm_txt = texto_utm(e.lat, e.lon, p)
        extra = e.extra or {}
        ch_util = extra.get("channel_utilization", "")
        air_tx = extra.get("air_util_tx", "")
        filas.append(
            [
                e.id,
                tiempo.a_texto(e.ts_rx),
                "" if e.ts_tx is None else tiempo.a_texto(e.ts_tx),
                f"!{e.node_id:08x}",
                e.dispositivo_id or "",
                bombero,
                e.tipo,
                zb,
                este,
                norte,
                utm_txt,
                e.alt_m,
                e.presion_hpa,
                e.temp_c,
                e.bat_pct,
                e.rssi,
                e.snr,
                e.hops,
                ch_util,
                air_tx,
                json.dumps(extra, ensure_ascii=False) if extra else "",
            ]
        )
    return a_csv(filas)
