"""Conexión a SQLite: modo WAL, un solo escritor y un lector (D39; plan, sección 4).

* Escritor: una sola conexión. Toda escritura pasa por `async with bd.escribir() as tx:`, que
  toma un candado de asyncio y abre BEGIN IMMEDIATE. Así dos corrutinas nunca mezclan sus
  sentencias en la misma transacción, y la ingesta, el motor y la API escriben en orden.
* Lector: otra conexión, de solo lectura (`bd.lector`). Con WAL ve solo lo ya confirmado y no
  bloquea al escritor ni queda bloqueada por él. `async with bd.leer() as c:` agrupa varias
  lecturas en una sola instantánea (la foto del procesador, C-007).

Los repositorios reciben la conexión como argumento: las funciones que escriben exigen una
transacción abierta (la de `escribir()`), las que leen aceptan cualquiera de las dos.
"""

from __future__ import annotations

import asyncio
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite

from . import migraciones


class ErrorDatos(RuntimeError):
    """Una operación viola una regla del modelo de datos (B3, D31, D41)."""


async def _conectar(ruta: Path, *, solo_lectura: bool) -> aiosqlite.Connection:
    # isolation_level=None: autocommit; las transacciones se abren a mano con BEGIN IMMEDIATE.
    conn = await aiosqlite.connect(ruta, isolation_level=None)
    conn.row_factory = aiosqlite.Row
    await conn.execute("PRAGMA foreign_keys = ON")
    await conn.execute("PRAGMA busy_timeout = 5000")
    if solo_lectura:
        await conn.execute("PRAGMA query_only = ON")
    return conn


class BaseDatos:
    def __init__(self, ruta: Path, escritor: aiosqlite.Connection, lector: aiosqlite.Connection):
        self.ruta = ruta
        self._escritor = escritor
        self.lector = lector
        self._candado = asyncio.Lock()
        self._candado_lectura = asyncio.Lock()

    @asynccontextmanager
    async def escribir(self) -> AsyncIterator[aiosqlite.Connection]:
        """Transacción de escritura: confirma al salir o deshace todo si hay una excepción."""
        async with self._candado:
            await self._escritor.execute("BEGIN IMMEDIATE")
            try:
                yield self._escritor
            except sqlite3.IntegrityError as e:
                # Una restricción del esquema (CHECK, UNIQUE, FK o trigger) rechazó el cambio.
                await self._escritor.execute("ROLLBACK")
                raise ErrorDatos(f"la BD rechazó el cambio: {e}") from e
            except BaseException:
                await self._escritor.execute("ROLLBACK")
                raise
            else:
                await self._escritor.execute("COMMIT")

    @asynccontextmanager
    async def leer(self) -> AsyncIterator[aiosqlite.Connection]:
        """Transacción de lectura sobre `lector`: todas las consultas de adentro ven la misma
        instantánea de WAL, aunque el escritor confirme algo entremedio (C-007). Las lecturas sueltas
        de otras corrutinas en `lector` siguen funcionando; solo ven esa misma instantánea mientras dura."""
        async with self._candado_lectura:
            await self.lector.execute("BEGIN")
            try:
                yield self.lector
            finally:
                await self.lector.execute("COMMIT")

    async def cerrar(self) -> None:
        await self.lector.close()
        await self._escritor.close()


async def abrir(
    ruta: Path,
    *,
    migrar_hasta: int | None = None,
    carpeta_migraciones: Path = migraciones.CARPETA_MIGRACIONES,
) -> BaseDatos:
    """Abre (o crea) la BD en `ruta`, activa WAL y aplica las migraciones pendientes."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    escritor = await _conectar(ruta, solo_lectura=False)
    try:
        async with escritor.execute("PRAGMA journal_mode = WAL") as cur:
            modo = await cur.fetchone()
        if modo is None or str(modo[0]).lower() != "wal":
            raise ErrorDatos(f"no se pudo activar el modo WAL (quedó en {modo and modo[0]!r})")
        # synchronous queda en FULL (el valor por defecto): con WAL y NORMAL, un corte de luz puede
        # perder las últimas transacciones confirmadas, y este es un registro de seguridad.
        await migraciones.migrar(escritor, carpeta_migraciones, hasta=migrar_hasta)
        lector = await _conectar(ruta, solo_lectura=True)
    except BaseException:
        await escritor.close()
        raise
    return BaseDatos(ruta, escritor, lector)
