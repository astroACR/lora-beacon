"""Migraciones del esquema con PRAGMA user_version (SW-DAT-02, D39).

Cada archivo migrations/NNNN_nombre.sql lleva el esquema de la versión NNNN a partir de la
anterior. Se aplican en orden, cada uno en su propia transacción junto con el cambio de
user_version: si una falla, la BD queda entera en la versión previa.

Reglas para escribir una migración nueva:
* Nunca edites una migración ya publicada: agrega la siguiente (0002_..., 0003_...).
* Sin BEGIN, COMMIT ni PRAGMA user_version en el archivo: los pone este módulo.
* Sin pérdida de filas (SW-DAT-02). Si hay que reconstruir una tabla (SQLite no cambia
  restricciones con ALTER), copia las filas a la tabla nueva dentro de la misma migración y
  comprueba con PRAGMA foreign_key_check. La prueba de migración de tests/test_db_migraciones.py
  cubre cada archivo nuevo sin cambios.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import aiosqlite

CARPETA_MIGRACIONES = Path(__file__).parent / "migrations"
_PATRON = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


class ErrorMigracion(RuntimeError):
    """Las migraciones no se pueden aplicar con seguridad."""


@dataclass(frozen=True)
class Migracion:
    version: int
    ruta: Path


def listar(carpeta: Path = CARPETA_MIGRACIONES) -> list[Migracion]:
    """Migraciones de la carpeta, en orden. Exige números consecutivos desde 0001."""
    migraciones = []
    for ruta in sorted(carpeta.glob("*.sql")):
        m = _PATRON.match(ruta.name)
        if not m:
            raise ErrorMigracion(f"nombre de migración inválido: {ruta.name} (usa NNNN_nombre.sql)")
        migraciones.append(Migracion(int(m.group(1)), ruta))
    for esperada, mig in enumerate(migraciones, start=1):
        if mig.version != esperada:
            raise ErrorMigracion(
                f"las migraciones deben ser consecutivas desde 0001: se esperaba {esperada:04d} "
                f"y está {mig.ruta.name}"
            )
    return migraciones


async def version_actual(conn: aiosqlite.Connection) -> int:
    async with conn.execute("PRAGMA user_version") as cur:
        fila = await cur.fetchone()
    assert fila is not None
    return int(fila[0])


async def migrar(
    conn: aiosqlite.Connection,
    carpeta: Path = CARPETA_MIGRACIONES,
    hasta: int | None = None,
) -> int:
    """Lleva la BD a la versión `hasta` (por defecto, la última). Devuelve la versión final.

    La conexión debe estar en modo autocommit (isolation_level=None) y fuera de una transacción.
    Nunca baja de versión: una BD más nueva que el código es un error, no algo que se arregle solo.
    """
    if conn.in_transaction:
        raise ErrorMigracion("migrar() necesita una conexión sin transacción abierta")
    migraciones = listar(carpeta)
    ultima = len(migraciones)
    objetivo = ultima if hasta is None else hasta
    if not 0 <= objetivo <= ultima:
        raise ErrorMigracion(f"versión objetivo {objetivo} fuera de rango (0–{ultima})")

    actual = await version_actual(conn)
    if actual > ultima:
        raise ErrorMigracion(
            f"la BD está en la versión {actual} y este servidor solo conoce hasta la {ultima}: "
            "actualiza el servidor; no se baja de versión"
        )
    if actual > objetivo:
        raise ErrorMigracion(f"la BD ya está en la versión {actual}; no se baja a la {objetivo}")

    for mig in migraciones[actual:objetivo]:
        sql = mig.ruta.read_text(encoding="utf-8")
        requiere_fk_off = sql.lstrip().startswith("-- migration: foreign-keys-off")
        if requiere_fk_off:
            await conn.execute("PRAGMA foreign_keys = OFF")
        script = f"BEGIN IMMEDIATE;\n{sql}\n;PRAGMA user_version = {mig.version};\n"
        if not requiere_fk_off:
            script += "COMMIT;\n"
        try:
            await conn.executescript(script)
            if requiere_fk_off:
                async with conn.execute("PRAGMA foreign_key_check") as cur:
                    problemas = await cur.fetchall()
                if problemas:
                    raise ErrorMigracion(f"foreign_key_check falló en {mig.ruta.name}: {problemas[0]}")
                await conn.execute("COMMIT")
        except Exception as e:
            if conn.in_transaction:
                await conn.execute("ROLLBACK")
            raise ErrorMigracion(f"falló {mig.ruta.name}; la BD sigue en la versión {actual}: {e}") from e
        finally:
            if requiere_fk_off:
                await conn.execute("PRAGMA foreign_keys = ON")
        actual = mig.version
    return actual
