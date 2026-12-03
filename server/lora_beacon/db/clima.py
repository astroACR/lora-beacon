"""Condiciones meteorológicas en el puesto de mando (SW-UI-11, D35, A15).

Detrás del protocolo `AdaptadorClima` se puede conectar más adelante la estación meteorológica
portátil del PM; en V1 el ingreso es manual, con hora de lectura y perfil en la bitácora.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

import aiosqlite

from . import bitacora, tiempo
from ._comun import exigir_perfil, exigir_tx, insertar, uno
from .conexion import ErrorDatos
from .modelos import Clima, TipoBitacora, desde_fila


@dataclass(frozen=True)
class LecturaClima:
    temp_c: float | None = None
    humedad_pct: float | None = None
    viento_kmh: float | None = None
    viento_dir: str | None = None
    observacion: str | None = None
    fuente: str = "manual"
    ts_lectura: datetime | None = None


class AdaptadorClima(Protocol):
    """Interfaz común para ingreso manual o estación meteorológica portátil (A15)."""

    def lectura_actual(self) -> LecturaClima | None: ...


async def registrar(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int | None,
    lectura: LecturaClima,
    ts: datetime,
    perfil: str,
) -> int:
    """Guarda una lectura de clima y la registra en la bitácora con hora y perfil."""
    exigir_tx(tx)
    p = exigir_perfil(perfil)
    viento_dir = (lectura.viento_dir or "").strip() or None
    observacion = (lectura.observacion or "").strip() or None
    fuente = (lectura.fuente or "manual").strip() or "manual"
    if (
        lectura.temp_c is None
        and lectura.humedad_pct is None
        and lectura.viento_kmh is None
        and viento_dir is None
        and observacion is None
    ):
        raise ErrorDatos("indica al menos una variable meteorológica (temperatura, humedad, viento u observación)")
    if lectura.humedad_pct is not None and not 0 <= lectura.humedad_pct <= 100:
        raise ErrorDatos("la humedad relativa debe estar entre 0 y 100 %")
    if lectura.viento_kmh is not None and lectura.viento_kmh < 0:
        raise ErrorDatos("la velocidad del viento no puede ser negativa")

    ts_lectura = lectura.ts_lectura or ts
    if ts_lectura.utcoffset() is None:
        ts_lectura = ts_lectura.replace(tzinfo=ts.tzinfo)
    clima_id = await insertar(
        tx,
        "INSERT INTO clima (incidente_id, temp_c, humedad_pct, viento_kmh, viento_dir, observacion, fuente, "
        "ts_lectura, ts_registro, perfil) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            incidente_id,
            lectura.temp_c,
            lectura.humedad_pct,
            lectura.viento_kmh,
            viento_dir,
            observacion,
            fuente,
            tiempo.a_texto(ts_lectura),
            tiempo.a_texto(ts),
            p.value,
        ),
    )
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=p,
        tipo=TipoBitacora.CLIMA_ACTUALIZADO,
        detalle={
            "clima_id": clima_id,
            "temp_c": lectura.temp_c,
            "humedad_pct": lectura.humedad_pct,
            "viento_kmh": lectura.viento_kmh,
            "viento_dir": viento_dir,
            "observacion": observacion,
            "fuente": fuente,
            "ts_lectura": tiempo.a_texto(ts_lectura),
        },
    )
    return clima_id


async def actual(c: aiosqlite.Connection, incidente_id: int | None) -> Clima | None:
    """Última lectura de clima del incidente abierto (o posterior al último incidente cerrado)."""
    if incidente_id is not None:
        fila = await uno(
            c,
            "SELECT * FROM clima WHERE incidente_id = ? "
            "OR (incidente_id IS NULL AND id > coalesce((SELECT max(id) FROM clima WHERE incidente_id IS NOT NULL AND incidente_id != ?), 0)) "
            "ORDER BY id DESC LIMIT 1",
            (incidente_id, incidente_id),
        )
    else:
        fila = await uno(
            c,
            "SELECT * FROM clima WHERE incidente_id IS NULL "
            "AND id > coalesce((SELECT max(id) FROM clima WHERE incidente_id IS NOT NULL), 0) "
            "ORDER BY id DESC LIMIT 1",
        )
    return None if fila is None else desde_fila(Clima, fila)
