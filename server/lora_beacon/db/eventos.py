"""Registro de cada paquete recibido (SIS-DAT-03, SW-DAT-01).

La tabla evento es de solo inserción: un trigger impide modificar filas. Solo la política de
retención (SIS-DAT-01, P7) borra.
"""

from __future__ import annotations

from collections.abc import Sequence

import aiosqlite

from . import tiempo
from ._comun import exigir_tx, insertar, todos, uno
from .conexion import ErrorDatos
from .modelos import Evento, EventoNuevo, TipoEvento, a_json, desde_fila
from .personal import equipo_de as _equipo_de

_COLUMNAS = (
    "incidente_id, node_id, dispositivo_id, tipo, ts_rx, ts_tx, lat, lon, alt_m, presion_hpa, temp_c, "
    "bat_pct, rssi, snr, hops, extra"
)


async def guardar(tx: aiosqlite.Connection, e: EventoNuevo) -> int:
    """Guarda el evento tal como llegó y devuelve su id (orden de llegada).

    Nunca descarta un paquete: si su node_id no está registrado, lo guarda sin equipo (nodo no
    identificado, D47) hasta que el CI lo identifique (personal.identificar_nodo)."""
    exigir_tx(tx)
    try:
        tipo = TipoEvento(e.tipo)
    except ValueError:
        raise ErrorDatos(f"tipo de evento desconocido: {e.tipo!r}") from None
    return await insertar(
        tx,
        f"INSERT INTO evento ({_COLUMNAS}) VALUES ({', '.join('?' * 16)})",
        (
            e.incidente_id,
            e.node_id,
            await _equipo_de(tx, e.node_id),
            tipo.value,
            tiempo.a_texto(e.ts_rx),
            None if e.ts_tx is None else tiempo.a_texto(e.ts_tx),
            e.lat,
            e.lon,
            e.alt_m,
            e.presion_hpa,
            e.temp_c,
            e.bat_pct,
            e.rssi,
            e.snr,
            e.hops,
            a_json(e.extra),
        ),
    )


async def guardar_lote(tx: aiosqlite.Connection, lote: Sequence[EventoNuevo]) -> None:
    """Como `guardar`, para varios eventos en una sola sentencia (la ingesta los recibe en lotes).

    El equipo de cada evento se busca por su node_id dentro de la misma sentencia (D47)."""
    exigir_tx(tx)
    filas = []
    for e in lote:
        try:
            tipo = TipoEvento(e.tipo)
        except ValueError:
            raise ErrorDatos(f"tipo de evento desconocido: {e.tipo!r}") from None
        filas.append(
            (
                e.incidente_id,
                e.node_id,
                e.node_id,
                tipo.value,
                tiempo.a_texto(e.ts_rx),
                None if e.ts_tx is None else tiempo.a_texto(e.ts_tx),
                e.lat,
                e.lon,
                e.alt_m,
                e.presion_hpa,
                e.temp_c,
                e.bat_pct,
                e.rssi,
                e.snr,
                e.hops,
                a_json(e.extra),
            )
        )
    await tx.executemany(
        f"INSERT INTO evento ({_COLUMNAS}) VALUES (?, ?, (SELECT id FROM dispositivo WHERE node_id = ?), "
        f"{', '.join('?' * 13)})",
        filas,
    )


async def listar(
    c: aiosqlite.Connection,
    *,
    incidente_id: int | None = None,
    dispositivo_id: str | None = None,
    node_id: int | None = None,
    desde_id: int = 0,
) -> list[Evento]:
    """Eventos en orden de llegada, filtrados por incidente, dispositivo, node_id y desde un id."""
    condiciones, params = ["id > ?"], [desde_id]
    if incidente_id is not None:
        condiciones.append("incidente_id = ?")
        params.append(incidente_id)
    if dispositivo_id is not None:
        condiciones.append("dispositivo_id = ?")
        params.append(dispositivo_id)
    if node_id is not None:
        condiciones.append("node_id = ?")
        params.append(node_id)
    filas = await todos(c, f"SELECT * FROM evento WHERE {' AND '.join(condiciones)} ORDER BY id", params)
    return [desde_fila(Evento, f) for f in filas]


async def desde_ultimo_cierre(c: aiosqlite.Connection) -> list[Evento]:
    """Los eventos posteriores al último incidente cerrado, en orden de llegada: los que el motor
    necesita para reconstruir el estado de los nodos al arrancar (los del incidente abierto y los
    recibidos sin incidente, por ejemplo durante el enlace previo)."""
    fila = await uno(
        c,
        "SELECT coalesce(max(id), 0) AS ultimo FROM evento "
        "WHERE incidente_id IN (SELECT id FROM incidente WHERE fin IS NOT NULL)",
    )
    assert fila is not None
    return await listar(c, desde_id=fila["ultimo"])
