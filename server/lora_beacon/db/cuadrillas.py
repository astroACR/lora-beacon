"""Cuadrillas, pertenencias y tareas (SW-ASG-01, 02, 03 y 04).

* Un bombero está a lo más en una cuadrilla a la vez. Pasarlo a otra cierra su pertenencia
  anterior y conserva el historial (SW-ASG-03).
* El líder debe ser integrante. Si sale de la cuadrilla, la cuadrilla queda sin líder.
* Cada cambio de cuadrilla, líder o tarea queda en la bitácora con hora y perfil (SW-ASG-04).
* El mínimo de integrantes (SW-ASG-05, "nadie sale solo") es PV con el GTO: no se impone aquí.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

import aiosqlite

from . import bitacora, tiempo
from ._comun import exigir_perfil, exigir_tx, insertar, modificar, texto_no_vacio, todos, uno
from .conexion import ErrorDatos
from .modelos import Cuadrilla, MiembroCuadrilla, Tarea, TipoBitacora, desde_fila


@dataclass(frozen=True)
class CuadrillaVigente:
    cuadrilla: Cuadrilla
    miembros: list[int]  # ids de bombero, el líder primero (SW-UI-06) y luego por orden de ingreso
    tarea: str | None


async def crear(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int,
    nombre: str,
    ts: datetime,
    perfil: str,
    miembros: Iterable[int] = (),
    lider_bombero_id: int | None = None,
    tarea: str | None = None,
    unidad_sci: str | None = None,
) -> int:
    """Arma una cuadrilla con sus integrantes, líder y tarea en una sola transacción (SW-ASG-01)."""
    exigir_tx(tx)
    inc = await uno(tx, "SELECT fin FROM incidente WHERE id = ?", (incidente_id,))
    if inc is None:
        raise ErrorDatos(f"incidente desconocido: {incidente_id}")
    if inc["fin"] is not None:
        raise ErrorDatos(f"el incidente {incidente_id} está cerrado")
    nombre = texto_no_vacio(nombre, "nombre de la cuadrilla")
    unidad = (unidad_sci or "").strip() or None
    cuadrilla_id = await insertar(
        tx,
        "INSERT INTO cuadrilla (incidente_id, nombre, unidad_sci, creada) VALUES (?, ?, ?, ?)",
        (incidente_id, nombre, unidad, tiempo.a_texto(ts)),
    )
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.CUADRILLA_CREADA,
        detalle={"cuadrilla_id": cuadrilla_id, "nombre": nombre, "unidad_sci": unidad},
    )
    for bombero_id in dict.fromkeys(miembros):  # sin repetidos, en el orden dado
        await agregar_miembro(tx, cuadrilla_id, bombero_id, ts=ts, perfil=perfil)
    if lider_bombero_id is not None:
        await cambiar_lider(tx, cuadrilla_id, lider_bombero_id, ts=ts, perfil=perfil)
    if tarea is not None:
        await cambiar_tarea(tx, cuadrilla_id, tarea, ts=ts, perfil=perfil)
    return cuadrilla_id


async def obtener(c: aiosqlite.Connection, cuadrilla_id: int) -> Cuadrilla | None:
    fila = await uno(c, "SELECT * FROM cuadrilla WHERE id = ?", (cuadrilla_id,))
    return None if fila is None else desde_fila(Cuadrilla, fila)


async def _exigir_vigente(tx: aiosqlite.Connection, cuadrilla_id: int) -> Cuadrilla:
    cu = await obtener(tx, cuadrilla_id)
    if cu is None:
        raise ErrorDatos(f"cuadrilla desconocida: {cuadrilla_id}")
    if cu.disuelta is not None:
        raise ErrorDatos(f"la cuadrilla {cuadrilla_id} está disuelta")
    return cu


async def _pertenencia_vigente(c: aiosqlite.Connection, bombero_id: int) -> MiembroCuadrilla | None:
    fila = await uno(c, "SELECT * FROM miembro_cuadrilla WHERE bombero_id = ? AND hasta IS NULL", (bombero_id,))
    return None if fila is None else desde_fila(MiembroCuadrilla, fila)


async def _cerrar_pertenencia(
    tx: aiosqlite.Connection, cu: Cuadrilla, m: MiembroCuadrilla, *, ts: datetime, perfil: str, motivo: str
) -> None:
    await modificar(tx, "UPDATE miembro_cuadrilla SET hasta = ? WHERE id = ?", (tiempo.a_texto(ts), m.id))
    await bitacora.registrar(
        tx,
        incidente_id=cu.incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.MIEMBRO_RETIRADO,
        detalle={"cuadrilla_id": cu.id, "bombero_id": m.bombero_id, "motivo": motivo},
    )
    if cu.lider_bombero_id == m.bombero_id:
        await _fijar_lider(tx, cu, None, ts=ts, perfil=perfil, motivo="el líder salió de la cuadrilla")


async def agregar_miembro(tx: aiosqlite.Connection, cuadrilla_id: int, bombero_id: int, *, ts: datetime, perfil: str) -> None:
    """Suma un bombero a la cuadrilla. Si estaba en otra, cierra esa pertenencia (SW-ASG-03)."""
    exigir_tx(tx)
    cu = await _exigir_vigente(tx, cuadrilla_id)
    previa = await _pertenencia_vigente(tx, bombero_id)
    if previa is not None:
        if previa.cuadrilla_id == cuadrilla_id:
            return
        anterior = await obtener(tx, previa.cuadrilla_id)
        assert anterior is not None
        await _cerrar_pertenencia(tx, anterior, previa, ts=ts, perfil=perfil, motivo=f"pasó a la cuadrilla {cuadrilla_id}")
    await insertar(
        tx,
        "INSERT INTO miembro_cuadrilla (cuadrilla_id, bombero_id, desde) VALUES (?, ?, ?)",
        (cuadrilla_id, bombero_id, tiempo.a_texto(ts)),
    )
    await bitacora.registrar(
        tx,
        incidente_id=cu.incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.MIEMBRO_AGREGADO,
        detalle={
            "cuadrilla_id": cuadrilla_id,
            "bombero_id": bombero_id,
            "desde_cuadrilla_id": None if previa is None else previa.cuadrilla_id,
        },
    )


async def retirar_miembro(tx: aiosqlite.Connection, cuadrilla_id: int, bombero_id: int, *, ts: datetime, perfil: str) -> None:
    exigir_tx(tx)
    cu = await _exigir_vigente(tx, cuadrilla_id)
    m = await _pertenencia_vigente(tx, bombero_id)
    if m is None or m.cuadrilla_id != cuadrilla_id:
        raise ErrorDatos(f"el bombero {bombero_id} no está en la cuadrilla {cuadrilla_id}")
    await _cerrar_pertenencia(tx, cu, m, ts=ts, perfil=perfil, motivo="retirado")


async def _fijar_lider(
    tx: aiosqlite.Connection, cu: Cuadrilla, bombero_id: int | None, *, ts: datetime, perfil: str, motivo: str | None = None
) -> None:
    await modificar(tx, "UPDATE cuadrilla SET lider_bombero_id = ? WHERE id = ?", (bombero_id, cu.id))
    detalle: dict[str, object] = {"cuadrilla_id": cu.id, "antes": cu.lider_bombero_id, "despues": bombero_id}
    if motivo:
        detalle["motivo"] = motivo
    await bitacora.registrar(
        tx, incidente_id=cu.incidente_id, ts=ts, perfil=perfil, tipo=TipoBitacora.LIDER_CAMBIADO, detalle=detalle
    )


async def cambiar_lider(
    tx: aiosqlite.Connection, cuadrilla_id: int, bombero_id: int | None, *, ts: datetime, perfil: str
) -> None:
    """Designa el líder entre los integrantes (SW-ASG-01), o lo quita con None."""
    exigir_tx(tx)
    cu = await _exigir_vigente(tx, cuadrilla_id)
    if bombero_id == cu.lider_bombero_id:
        return
    if bombero_id is not None:
        m = await _pertenencia_vigente(tx, bombero_id)
        if m is None or m.cuadrilla_id != cuadrilla_id:
            raise ErrorDatos(f"el líder debe ser integrante: el bombero {bombero_id} no está en la cuadrilla {cuadrilla_id}")
    await _fijar_lider(tx, cu, bombero_id, ts=ts, perfil=perfil)


async def cambiar_tarea(tx: aiosqlite.Connection, cuadrilla_id: int, texto: str, *, ts: datetime, perfil: str) -> None:
    """Tarea en texto libre (SW-ASG-02). Cada cambio es una fila nueva en tarea."""
    exigir_tx(tx)
    cu = await _exigir_vigente(tx, cuadrilla_id)
    texto = texto.strip()
    await insertar(
        tx,
        "INSERT INTO tarea (cuadrilla_id, texto, desde, perfil) VALUES (?, ?, ?, ?)",
        (cuadrilla_id, texto, tiempo.a_texto(ts), exigir_perfil(perfil).value),
    )
    await bitacora.registrar(
        tx,
        incidente_id=cu.incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.TAREA_CAMBIADA,
        detalle={"cuadrilla_id": cuadrilla_id, "texto": texto},
    )


async def disolver(tx: aiosqlite.Connection, cuadrilla_id: int, *, ts: datetime, perfil: str) -> None:
    exigir_tx(tx)
    cu = await _exigir_vigente(tx, cuadrilla_id)
    t = tiempo.a_texto(ts)
    cerrados = await modificar(
        tx, "UPDATE miembro_cuadrilla SET hasta = ? WHERE cuadrilla_id = ? AND hasta IS NULL", (t, cuadrilla_id)
    )
    await modificar(tx, "UPDATE cuadrilla SET disuelta = ? WHERE id = ?", (t, cuadrilla_id))
    await bitacora.registrar(
        tx,
        incidente_id=cu.incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.CUADRILLA_DISUELTA,
        detalle={"cuadrilla_id": cuadrilla_id, "miembros_cerrados": cerrados},
    )


# --- Lecturas -----------------------------------------------------------------------------


async def vigentes(c: aiosqlite.Connection, incidente_id: int) -> list[CuadrillaVigente]:
    """Cuadrillas sin disolver del incidente, con integrantes (líder primero) y tarea vigente."""
    filas = await todos(
        c, "SELECT * FROM cuadrilla WHERE incidente_id = ? AND disuelta IS NULL ORDER BY id", (incidente_id,)
    )
    resultado = []
    for fila in filas:
        cu = desde_fila(Cuadrilla, fila)
        ids = [
            r["bombero_id"]
            for r in await todos(
                c,
                "SELECT bombero_id FROM miembro_cuadrilla WHERE cuadrilla_id = ? AND hasta IS NULL ORDER BY id",
                (cu.id,),
            )
        ]
        if cu.lider_bombero_id in ids:
            ids.remove(cu.lider_bombero_id)
            ids.insert(0, cu.lider_bombero_id)
        t = await uno(c, "SELECT texto FROM tarea WHERE cuadrilla_id = ? ORDER BY id DESC LIMIT 1", (cu.id,))
        resultado.append(CuadrillaVigente(cu, ids, None if t is None else t["texto"]))
    return resultado


async def historial_bombero(c: aiosqlite.Connection, bombero_id: int) -> list[MiembroCuadrilla]:
    """Todas las pertenencias de un bombero, también las cerradas (SW-ASG-03)."""
    filas = await todos(c, "SELECT * FROM miembro_cuadrilla WHERE bombero_id = ? ORDER BY id", (bombero_id,))
    return [desde_fila(MiembroCuadrilla, f) for f in filas]


async def tareas(c: aiosqlite.Connection, cuadrilla_id: int) -> list[Tarea]:
    filas = await todos(c, "SELECT * FROM tarea WHERE cuadrilla_id = ? ORDER BY id", (cuadrilla_id,))
    return [desde_fila(Tarea, f) for f in filas]
