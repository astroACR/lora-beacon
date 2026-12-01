"""Utilidades internas de los repositorios."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import aiosqlite

from .conexion import ErrorDatos
from .modelos import Perfil


def exigir_tx(c: aiosqlite.Connection) -> None:
    if not c.in_transaction:
        raise ErrorDatos("escritura fuera de una transacción: usa `async with bd.escribir() as tx`")


def exigir_perfil(perfil: str) -> Perfil:
    try:
        return Perfil(perfil)
    except ValueError:
        raise ErrorDatos(f"perfil desconocido: {perfil!r}") from None


def texto_no_vacio(valor: str, campo: str) -> str:
    limpio = valor.strip()
    if not limpio:
        raise ErrorDatos(f"{campo} no puede quedar vacío")
    return limpio


async def uno(c: aiosqlite.Connection, sql: str, params: Sequence[Any] = ()) -> aiosqlite.Row | None:
    async with c.execute(sql, params) as cur:
        return await cur.fetchone()


async def todos(c: aiosqlite.Connection, sql: str, params: Sequence[Any] = ()) -> list[aiosqlite.Row]:
    async with c.execute(sql, params) as cur:
        return list(await cur.fetchall())


async def insertar(c: aiosqlite.Connection, sql: str, params: Sequence[Any] = ()) -> int:
    async with c.execute(sql, params) as cur:
        assert cur.lastrowid is not None
        return cur.lastrowid


async def modificar(c: aiosqlite.Connection, sql: str, params: Sequence[Any] = ()) -> int:
    """Ejecuta un UPDATE o DELETE y devuelve cuántas filas cambió."""
    async with c.execute(sql, params) as cur:
        return cur.rowcount
