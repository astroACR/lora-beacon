"""Exportación en CSV (UTF-8 con BOM y coordenadas UTM WGS-84; A12, A13, D36, D58, D64).

Los formularios SCI 211 y SCI 204 llevan marca explícita de FORMATO PROVISORIO (referencia
CONAFOR) hasta acordar el formato oficial de Bomberos de Chile en T0.7 (A13).
"""

from __future__ import annotations

import csv
import io
from collections.abc import Sequence
from datetime import datetime
from typing import Any

import aiosqlite

from ..config import Parametros
from ..db import incidentes, tiempo
from ..db._comun import todos, uno
from ..db.modelos import Incidente, desde_fila
from ..geo.utm import Utm, a_utm

BOM_UTF8 = "\ufeff"
MARCA_PROVISORIA_SCI = (
    "FORMATO PROVISORIO (referencia CONAFOR; pendiente formato oficial Bomberos de Chile - T0.7)"
)


_PREFIJOS_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def _sanitizar_celda_csv(v: Any) -> Any:
    """Neutraliza CSV injection (A10-06) preservando números negativos válidos."""
    if v is None:
        return ""
    if not isinstance(v, str):
        return v
    if v and v[0] in _PREFIJOS_FORMULA:
        try:
            float(v.strip())
            return v
        except ValueError:
            return "'" + v
    return v


def a_csv(filas: Sequence[Sequence[Any]]) -> bytes:
    """Serializa filas a CSV en UTF-8 con BOM (para que Excel y LibreOffice abran acentos)."""
    buf = io.StringIO()
    buf.write(BOM_UTF8)
    writer = csv.writer(buf, lineterminator="\r\n")
    for fila in filas:
        writer.writerow([_sanitizar_celda_csv(v) for v in fila])
    return buf.getvalue().encode("utf-8")


def texto_utm(lat: float | None, lon: float | None, p: Parametros) -> tuple[str, str, str, str]:
    """Devuelve (zona_banda, este_m, norte_m, utm_completo) en WGS-84 (D36)."""
    if lat is None or lon is None:
        return "", "", "", ""
    u: Utm = a_utm(lat, lon, p.geo.zona_utm, p.geo.hemisferio)
    zb = f"{u.zona}{u.letra}"
    return zb, str(u.este), str(u.norte), f"{zb} {u.este} E {u.norte} N"


def duracion_texto(segundos: float | None) -> str:
    if segundos is None:
        return ""
    total = max(0, round(segundos))
    h, resto = divmod(total, 3600)
    m, s = divmod(resto, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def hora_local(ts: datetime | None) -> str:
    return "" if ts is None else tiempo.a_texto(ts)


async def resolver_incidente(c: aiosqlite.Connection, incidente_id: int | None) -> Incidente | None:
    """Si se indica id, lo busca; si no, entrega el incidente abierto o el último cerrado."""
    if incidente_id is not None:
        return await incidentes.obtener(c, incidente_id)
    abierto = await incidentes.abierto(c)
    if abierto is not None:
        return abierto
    fila = await uno(c, "SELECT * FROM incidente ORDER BY id DESC LIMIT 1")
    return None if fila is None else desde_fila(Incidente, fila)


async def ultimo_estado_equipos(
    c: aiosqlite.Connection, incidente_id: int
) -> dict[str, dict[str, Any]]:
    """Último evento con posición/batería por dispositivo en el incidente (para resúmenes SCI)."""
    filas = await todos(
        c,
        "SELECT * FROM evento WHERE incidente_id = ? AND dispositivo_id IS NOT NULL ORDER BY id",
        (incidente_id,),
    )
    resumen: dict[str, dict[str, Any]] = {}
    for f in filas:
        d = resumen.setdefault(
            f["dispositivo_id"],
            {"lat": None, "lon": None, "ts_pos": None, "bat_pct": None, "ultimo_ts": None},
        )
        d["ultimo_ts"] = f["ts_rx"]
        if f["lat"] is not None and f["lon"] is not None:
            d["lat"] = f["lat"]
            d["lon"] = f["lon"]
            d["ts_pos"] = f["ts_rx"]
        if f["bat_pct"] is not None:
            d["bat_pct"] = f["bat_pct"]
    return resumen
