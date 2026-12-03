"""Posiciones manuales del Puesto de Mando (D76, D86) y de los repetidores (D46, A17)."""

from __future__ import annotations

from datetime import datetime

import aiosqlite

from . import bitacora, personal, tiempo
from ._comun import exigir_perfil, exigir_tx, insertar, todos, uno
from .conexion import ErrorDatos
from .modelos import InfraPosicion, PmPosicion, TipoBitacora, TipoDispositivo, desde_fila


async def fijar_pm(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int | None,
    modo: str,
    ts: datetime,
    perfil: str,
    lat: float | None = None,
    lon: float | None = None,
    alt_m: float | None = None,
) -> int:
    """Fija la posición manual del PM o vuelve a seguir el GNSS del gateway (D86)."""
    exigir_tx(tx)
    p = exigir_perfil(perfil)
    if modo not in ("manual", "gateway"):
        raise ErrorDatos(f"modo de PM desconocido: {modo!r}")
    if modo == "manual":
        if lat is None or lon is None:
            raise ErrorDatos("el modo manual exige latitud y longitud")
    else:
        lat = lon = alt_m = None

    pm_id = await insertar(
        tx,
        "INSERT INTO pm_posicion (incidente_id, modo, lat, lon, alt_m, ts, perfil) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (incidente_id, modo, lat, lon, alt_m, tiempo.a_texto(ts), p.value),
    )
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=p,
        tipo=TipoBitacora.PM_POSICION_CAMBIADA,
        detalle={"pm_id": pm_id, "modo": modo, "lat": lat, "lon": lon, "alt_m": alt_m},
    )
    return pm_id


async def pm_actual(c: aiosqlite.Connection, incidente_id: int | None) -> PmPosicion | None:
    """Última preferencia de posición del PM para el incidente abierto (o previa sin incidente)."""
    if incidente_id is not None:
        fila = await uno(
            c,
            "SELECT * FROM pm_posicion WHERE incidente_id = ? "
            "OR (incidente_id IS NULL AND id > coalesce((SELECT max(id) FROM pm_posicion WHERE incidente_id IS NOT NULL AND incidente_id != ?), 0)) "
            "ORDER BY id DESC LIMIT 1",
            (incidente_id, incidente_id),
        )
    else:
        fila = await uno(
            c,
            "SELECT * FROM pm_posicion WHERE incidente_id IS NULL "
            "AND id > coalesce((SELECT max(id) FROM pm_posicion WHERE incidente_id IS NOT NULL), 0) "
            "ORDER BY id DESC LIMIT 1",
        )
    return None if fila is None else desde_fila(PmPosicion, fila)


async def fijar_infra(
    tx: aiosqlite.Connection,
    dispositivo_id: str,
    *,
    incidente_id: int | None,
    modo: str,
    ts: datetime,
    perfil: str,
    lat: float | None = None,
    lon: float | None = None,
    alt_m: float | None = None,
) -> int:
    """Fija la posición manual de un equipo de infraestructura o vuelve a su GNSS (D46)."""
    exigir_tx(tx)
    p = exigir_perfil(perfil)
    d = await personal.obtener_dispositivo(tx, dispositivo_id)
    if d is None:
        raise ErrorDatos(f"equipo desconocido: {dispositivo_id!r}")
    if d.tipo not in (TipoDispositivo.REPETIDOR, TipoDispositivo.GATEWAY):
        raise ErrorDatos(f"{dispositivo_id} es {d.tipo}: solo los equipos de infraestructura admiten posición manual")
    if modo not in ("manual", "gnss"):
        raise ErrorDatos(f"modo de infraestructura desconocido: {modo!r}")
    if modo == "manual":
        if lat is None or lon is None:
            raise ErrorDatos("el modo manual exige latitud y longitud")
    else:
        lat = lon = alt_m = None

    pos_id = await insertar(
        tx,
        "INSERT INTO infra_posicion (dispositivo_id, modo, lat, lon, alt_m, ts, perfil) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (dispositivo_id, modo, lat, lon, alt_m, tiempo.a_texto(ts), p.value),
    )
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=p,
        tipo=TipoBitacora.INFRA_POSICION_CAMBIADA,
        detalle={"infra_posicion_id": pos_id, "dispositivo_id": dispositivo_id, "modo": modo, "lat": lat, "lon": lon, "alt_m": alt_m},
    )
    return pos_id


async def infra_actuales(c: aiosqlite.Connection) -> dict[str, InfraPosicion]:
    """Último registro de posición de cada equipo de infraestructura."""
    filas = await todos(
        c,
        "SELECT i.* FROM infra_posicion i "
        "JOIN (SELECT dispositivo_id, max(id) AS max_id FROM infra_posicion GROUP BY dispositivo_id) ult "
        "ON i.id = ult.max_id ORDER BY i.dispositivo_id",
    )
    return {f["dispositivo_id"]: desde_fila(InfraPosicion, f) for f in filas}
