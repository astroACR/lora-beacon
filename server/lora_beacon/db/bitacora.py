"""Bitácora de acciones de los operadores, con hora y perfil (D41, SIS-CON-09, SW-ASG-04).

Los repositorios que registran una acción de un operador escriben su entrada en la misma
transacción que el cambio: o quedan los dos o ninguno.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import aiosqlite

from . import tiempo
from ._comun import exigir_perfil, exigir_tx, insertar, todos
from .modelos import EntradaBitacora, TipoBitacora, a_json, desde_fila


async def registrar(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int | None,
    ts: datetime,
    perfil: str,
    tipo: TipoBitacora | str,
    detalle: dict[str, Any] | None = None,
) -> int:
    exigir_tx(tx)
    return await insertar(
        tx,
        "INSERT INTO bitacora (incidente_id, ts, perfil, tipo, detalle) VALUES (?, ?, ?, ?, ?)",
        (incidente_id, tiempo.a_texto(ts), exigir_perfil(perfil).value, str(tipo), a_json(detalle)),
    )


async def listar(c: aiosqlite.Connection, incidente_id: int) -> list[EntradaBitacora]:
    filas = await todos(c, "SELECT * FROM bitacora WHERE incidente_id = ? ORDER BY id", (incidente_id,))
    return [desde_fila(EntradaBitacora, f) for f in filas]
