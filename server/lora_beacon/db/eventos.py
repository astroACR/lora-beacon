"""Registro de cada paquete recibido (SIS-DAT-03, SW-DAT-01).

La tabla evento es de solo inserción: un trigger impide modificar filas. Solo la política de
retención (SIS-DAT-01, P7) borra.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import datetime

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


async def recorridos(
    c: aiosqlite.Connection,
    incidente_id: int,
    desde: datetime | None,
    hora: Callable[[Evento], datetime | None],
) -> dict[int, list[tuple[datetime, float, float]]]:
    """Recorrido de cada bombero del incidente (SIS-UBI-03): sus posiciones ordenadas por hora, desde
    `desde` (None = todo el incidente).

    `hora(evento)` da la hora de cada posición en el reloj del servidor, o None si no se sabe: la
    del paquete de posición es su recepción; la del mayday y la cancelación, la de su fix (E7, D67;
    la calcula el motor). Sin hora no entra: no se sabe dónde va en el recorrido.

    Va por bombero y no por equipo: cada posición se atribuye a quien tenía enlazado el equipo cuando
    llegó, así que un cambio de equipo (D63) no corta el recorrido y un equipo que pasa a otra
    persona no le hereda el anterior. Las horas se comparan ya leídas, no como texto, porque el
    desfase cambia con el horario de verano.
    """
    asignaciones: dict[str, list[tuple[int, datetime, datetime | None]]] = {}
    for f in await todos(c, "SELECT bombero_id, dispositivo_id, desde, hasta FROM asignacion WHERE incidente_id = ?", (incidente_id,)):
        asignaciones.setdefault(f["dispositivo_id"], []).append(
            (f["bombero_id"], tiempo.desde_texto(f["desde"]), tiempo.opcional(f["hasta"]))
        )
    tipos = (TipoEvento.POS.value, TipoEvento.MAYDAY.value, TipoEvento.CANCELACION.value)
    filas = await todos(
        c,
        "SELECT * FROM evento WHERE incidente_id = ? AND tipo IN (?, ?, ?) "
        "AND dispositivo_id IS NOT NULL AND lat IS NOT NULL ORDER BY id",
        (incidente_id, *tipos),
    )
    r: dict[int, list[tuple[datetime, float, float]]] = {}
    for f in filas:
        e = desde_fila(Evento, f)
        ts = hora(e)
        if ts is None or (desde is not None and ts < desde):
            continue
        assert e.dispositivo_id is not None and e.lat is not None and e.lon is not None
        for bombero_id, inicio, fin in asignaciones.get(e.dispositivo_id, ()):
            if inicio <= e.ts_rx and (fin is None or e.ts_rx < fin):
                r.setdefault(bombero_id, []).append((ts, e.lat, e.lon))
                break
    for puntos in r.values():
        puntos.sort(key=lambda p: p[0])  # una posición del mayday puede ser anterior a la última recibida
    return r


async def llegadas_bomberos(c: aiosqlite.Connection, incidente_id: int) -> dict[int, datetime]:
    """Primera recepción de cada bombero en el incidente (D64, SIS-CON-04, SCI 211).

    Cuenta el primer paquete de cualquiera de los equipos que tuvo enlazados mientras duró su
    asignación: un cambio de equipo (D63) no crea una segunda llegada. Si ningún equipo del bombero
    ha reportado aún, no aparece en el mapa devuelto.
    """
    asignaciones: dict[str, list[tuple[int, datetime, datetime | None]]] = {}
    for f in await todos(
        c, "SELECT bombero_id, dispositivo_id, desde, hasta FROM asignacion WHERE incidente_id = ? AND dispositivo_id IS NOT NULL ORDER BY id", (incidente_id,)
    ):
        asignaciones.setdefault(f["dispositivo_id"], []).append(
            (f["bombero_id"], tiempo.desde_texto(f["desde"]), tiempo.opcional(f["hasta"]))
        )
    if not asignaciones:
        return {}

    llegadas: dict[int, datetime] = {}
    # Fast-path O(equipos) cuando cada dispositivo tuvo una sola asignación en el incidente (A4-04).
    if all(len(lista) == 1 for lista in asignaciones.values()):
        filas = await todos(
            c,
            "SELECT dispositivo_id, MIN(ts_rx) AS primera_ts FROM evento "
            "WHERE incidente_id = ? AND dispositivo_id IS NOT NULL GROUP BY dispositivo_id",
            (incidente_id,),
        )
        # Validar que el primer evento ocurrió dentro de la ventana [desde, hasta]; si el equipo reportó
        # antes del enlace único (ej. desenlace/reenlace o pre-enlace), caer al escaneo exacto para ese equipo.
        equipos_revisar: list[str] = []
        for f in filas:
            did = f["dispositivo_id"]
            lista_did = asignaciones.get(did)
            if not lista_did:
                continue
            bombero_id, inicio, fin = lista_did[0]
            ts_rx = tiempo.desde_texto(f["primera_ts"])
            if inicio <= ts_rx and (fin is None or ts_rx < fin):
                previa = llegadas.get(bombero_id)
                if previa is None or ts_rx < previa:
                    llegadas[bombero_id] = ts_rx
            else:
                equipos_revisar.append(did)
        if not equipos_revisar:
            return llegadas
        placeholders = ", ".join("?" * len(equipos_revisar))
        filas_det = await todos(
            c,
            f"SELECT dispositivo_id, ts_rx FROM evento WHERE incidente_id = ? AND dispositivo_id IN ({placeholders}) ORDER BY id",
            (incidente_id, *equipos_revisar),
        )
    else:
        filas_det = await todos(
            c,
            "SELECT dispositivo_id, ts_rx FROM evento WHERE incidente_id = ? AND dispositivo_id IS NOT NULL ORDER BY id",
            (incidente_id,),
        )

    for f in filas_det:
        ts_rx = tiempo.desde_texto(f["ts_rx"])
        for bombero_id, inicio, fin in asignaciones.get(f["dispositivo_id"], ()):
            if inicio <= ts_rx and (fin is None or ts_rx < fin):
                previa = llegadas.get(bombero_id)
                if previa is None or ts_rx < previa:
                    llegadas[bombero_id] = ts_rx
                break
    return llegadas
