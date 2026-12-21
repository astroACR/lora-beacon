"""Alarmas de mayday y su ciclo de cierre (D31; SIS-CON-09, 10 y 11).

* Reconocer (operador) registra hora y perfil y NO cierra la alarma.
* La cancelación del bombero (radio) la deja "cancelada por bombero", todavía abierta.
* Solo `cerrar` la cierra, y exige "Confirmado por" (texto obligatorio si es "otro").
* Un mayday se acepta aunque no haya incidente abierto (D48) o venga de un nodo no
  identificado (D47): la alarma guarda el node_id de origen y deja vacíos el incidente o el equipo.
* Cada mayday se identifica por (node_id, mayday_id), con un id aleatorio de 32 bits por
  activación (D50). Lo que llega por radio entra por `registrar_mayday` y `registrar_cancelacion`,
  que aplican las cuatro reglas de D50:
  1. Mayday con clave nueva: alarma nueva.
  2. Mayday con clave conocida: es una copia (reintento, repetición o difusión de respaldo). No
     crea otra alarma y no reabre una cerrada.
  3. Cancelación con clave conocida: cancela esa alarma y ninguna otra; si ya está cerrada, no
     cambia nada.
  4. Cancelación de un mayday que nunca llegó: crea la alarma ya "cancelada por bombero", que el
     CI cierra igual con "Confirmado por" (D31).
  Todo paquete queda además en la tabla evento, también las copias.

Estas funciones guardan datos; qué estado ve cada bombero lo calcula el motor (P2).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

import aiosqlite

from . import bitacora, tiempo
from ._comun import exigir_perfil, exigir_tx, insertar, modificar, todos, uno
from .conexion import ErrorDatos
from .modelos import TIPO_ALARMA_MAYDAY, Alarma, ConfirmadoPor, TipoBitacora, desde_fila
from .personal import equipo_de


@dataclass(frozen=True)
class ResultadoMayday:
    alarma_id: int
    nueva: bool  # False: era una copia de un mayday ya registrado (regla 2)
    abierta: bool = True  # False: copia de un mayday ya cerrado con "Emergencia superada" (D31)


class ResultadoCancelacion(StrEnum):
    CANCELADA = "cancelada"  # regla 3: la alarma pasa a "cancelada por bombero"
    YA_CANCELADA = "ya_cancelada"  # regla 3: copia de una cancelación ya registrada
    YA_CERRADA = "ya_cerrada"  # regla 3: la alarma ya estaba cerrada; no cambia nada
    SIN_MAYDAY = "sin_mayday"  # regla 4: se creó la alarma ya cancelada


async def _por_clave(c: aiosqlite.Connection, node_id: int, mayday_id: int) -> Alarma | None:
    fila = await uno(c, "SELECT * FROM alarma WHERE node_id = ? AND mayday_id = ?", (node_id, mayday_id))
    return None if fila is None else desde_fila(Alarma, fila)


async def _insertar(
    tx: aiosqlite.Connection, *, node_id: int, mayday_id: int, ts: datetime, incidente_id: int | None, cancelada: bool
) -> int:
    t = tiempo.a_texto(ts)
    return await insertar(
        tx,
        "INSERT INTO alarma (incidente_id, node_id, mayday_id, dispositivo_id, tipo, ts_inicio, ts_cancelacion, cancelado_por) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (
            incidente_id,
            node_id,
            mayday_id,
            await equipo_de(tx, node_id),
            TIPO_ALARMA_MAYDAY,
            t,
            t if cancelada else None,
            node_id if cancelada else None,
        ),
    )


async def registrar_mayday(
    tx: aiosqlite.Connection,
    *,
    node_id: int,
    mayday_id: int,
    ts: datetime,
    incidente_id: int | None = None,
) -> ResultadoMayday:
    """Un mayday recibido por radio (reglas 1 y 2 de D50). No es una acción de un operador.

    El equipo se busca por node_id; si no está registrado, queda vacío hasta que el CI lo
    identifique (D47). incidente_id vacío si no hay incidente abierto (D48)."""
    exigir_tx(tx)
    existente = await _por_clave(tx, node_id, mayday_id)
    if existente is not None:
        return ResultadoMayday(existente.id, nueva=False, abierta=existente.ts_cierre is None)
    alarma_id = await _insertar(tx, node_id=node_id, mayday_id=mayday_id, ts=ts, incidente_id=incidente_id, cancelada=False)
    return ResultadoMayday(alarma_id, nueva=True)


async def registrar_cancelacion(
    tx: aiosqlite.Connection,
    *,
    node_id: int,
    mayday_id: int,
    ts: datetime,
    incidente_id: int | None = None,
) -> tuple[int, ResultadoCancelacion]:
    """Una cancelación recibida por radio (SIS-CON-10; reglas 3 y 4 de D50).

    La alarma sigue abierta: solo se cierra con "Emergencia superada" (D31). Devuelve el id de la
    alarma y qué pasó con ella. Si la cancelación llega antes que el mayday (regla 4), su hora de
    inicio es la de la cancelación, porque la de la activación nunca llegó."""
    exigir_tx(tx)
    a = await _por_clave(tx, node_id, mayday_id)
    if a is None:
        alarma_id = await _insertar(tx, node_id=node_id, mayday_id=mayday_id, ts=ts, incidente_id=incidente_id, cancelada=True)
        return alarma_id, ResultadoCancelacion.SIN_MAYDAY
    if a.ts_cierre is not None:
        return a.id, ResultadoCancelacion.YA_CERRADA
    if a.ts_cancelacion is not None:
        return a.id, ResultadoCancelacion.YA_CANCELADA
    await modificar(
        tx, "UPDATE alarma SET ts_cancelacion = ?, cancelado_por = ? WHERE id = ?", (tiempo.a_texto(ts), node_id, a.id)
    )
    return a.id, ResultadoCancelacion.CANCELADA


async def obtener(c: aiosqlite.Connection, alarma_id: int) -> Alarma | None:
    fila = await uno(c, "SELECT * FROM alarma WHERE id = ?", (alarma_id,))
    return None if fila is None else desde_fila(Alarma, fila)


async def abiertas(c: aiosqlite.Connection) -> list[Alarma]:
    """Todas las alarmas sin cerrar, en orden de llegada: las del incidente abierto y las que
    llegaron sin incidente (D48). Como no se cierra un incidente con maydays abiertos (D49), no hay
    otras. El orden de los banners (D44) lo da la interfaz."""
    filas = await todos(c, "SELECT * FROM alarma WHERE ts_cierre IS NULL ORDER BY id")
    return [desde_fila(Alarma, f) for f in filas]


async def _exigir_abierta(tx: aiosqlite.Connection, alarma_id: int) -> Alarma:
    a = await obtener(tx, alarma_id)
    if a is None:
        raise ErrorDatos(f"alarma desconocida: {alarma_id}")
    if a.ts_cierre is not None:
        raise ErrorDatos(f"la alarma {alarma_id} ya está cerrada")
    return a


async def reconocer(tx: aiosqlite.Connection, alarma_id: int, *, ts: datetime, perfil: str) -> bool:
    """SIS-CON-09: registra hora y perfil. No cierra la alarma (SIS-CON-11).

    Devuelve False si ya estaba reconocida: se conserva el primer reconocimiento."""
    exigir_tx(tx)
    p = exigir_perfil(perfil)
    a = await _exigir_abierta(tx, alarma_id)
    if a.ts_ack is not None:
        return False
    await modificar(tx, "UPDATE alarma SET ts_ack = ?, ack_por = ? WHERE id = ?", (tiempo.a_texto(ts), p.value, alarma_id))
    await bitacora.registrar(
        tx,
        incidente_id=a.incidente_id,
        ts=ts,
        perfil=p,
        tipo=TipoBitacora.ALARMA_RECONOCIDA,
        detalle={"alarma_id": alarma_id, "node_id": a.node_id, "mayday_id": a.mayday_id, "dispositivo_id": a.dispositivo_id},
    )
    return True


async def cerrar(
    tx: aiosqlite.Connection,
    alarma_id: int,
    *,
    confirmado_por: ConfirmadoPor | str,
    confirmado_texto: str | None = None,
    ts: datetime,
    perfil: str,
) -> None:
    """SIS-CON-11: "Emergencia superada", la única forma de cerrar un mayday.

    Vale desde activa, reconocida o cancelada por bombero. Exige la vía de confirmación y, si es
    "otro", el texto."""
    exigir_tx(tx)
    p = exigir_perfil(perfil)
    try:
        via = ConfirmadoPor(confirmado_por)
    except ValueError:
        raise ErrorDatos(f"'Confirmado por' desconocido: {confirmado_por!r}") from None
    texto = (confirmado_texto or "").strip() or None
    if via is ConfirmadoPor.OTRO and texto is None:
        raise ErrorDatos("'Confirmado por: otro' exige un texto")
    a = await _exigir_abierta(tx, alarma_id)
    await modificar(
        tx,
        "UPDATE alarma SET ts_cierre = ?, cierre_por = ?, confirmado_por = ?, confirmado_texto = ? WHERE id = ?",
        (tiempo.a_texto(ts), p.value, via.value, texto, alarma_id),
    )
    await bitacora.registrar(
        tx,
        incidente_id=a.incidente_id,
        ts=ts,
        perfil=p,
        tipo=TipoBitacora.ALARMA_CERRADA,
        detalle={
            "alarma_id": alarma_id,
            "node_id": a.node_id,
            "mayday_id": a.mayday_id,
            "dispositivo_id": a.dispositivo_id,
            "confirmado_por": via.value,
            "confirmado_texto": texto,
            "reconocida": a.ts_ack is not None,
            "cancelada_por_bombero": a.ts_cancelacion is not None,
        },
    )
