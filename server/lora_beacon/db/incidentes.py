"""Incidentes y asignaciones equipo–bombero (B3, D41). Cada acción queda en la bitácora."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

import aiosqlite

from . import bitacora, cuadrillas, tiempo
from ._comun import exigir_tx, insertar, modificar, texto_no_vacio, todos, uno
from .conexion import ErrorDatos
from .modelos import Asignacion, Incidente, TipoBitacora, TipoIncidente, desde_fila

# --- Incidente ----------------------------------------------------------------------------


async def abrir(
    tx: aiosqlite.Connection,
    *,
    nombre: str,
    tipo: TipoIncidente | str,
    modo_sombra: bool,
    t_zona_min: int,
    t_rastro: str,
    ts: datetime,
    perfil: str,
) -> int:
    """Abre un incidente. modo_sombra se fija aquí y no cambia después (A3).

    t_rastro debe ser una de las opciones de config/parametros.toml: lo valida la API."""
    exigir_tx(tx)
    try:
        tipo = TipoIncidente(tipo)
    except ValueError:
        raise ErrorDatos(f"tipo de incidente desconocido: {tipo!r}") from None
    if isinstance(t_zona_min, bool) or t_zona_min <= 0:
        raise ErrorDatos("t_zona_min debe ser un número de minutos mayor que 0")
    abierto_ya = await abierto(tx)
    if abierto_ya is not None:
        raise ErrorDatos(f"ya hay un incidente abierto (id {abierto_ya.id}); ciérralo antes de abrir otro")
    nombre = texto_no_vacio(nombre, "nombre del incidente")
    t_rastro = texto_no_vacio(t_rastro, "t_rastro")
    incidente_id = await insertar(
        tx,
        "INSERT INTO incidente (nombre, tipo, inicio, modo_sombra, t_zona_min, t_rastro) VALUES (?, ?, ?, ?, ?, ?)",
        (nombre, tipo.value, tiempo.a_texto(ts), int(modo_sombra), t_zona_min, t_rastro),
    )
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.INCIDENTE_ABIERTO,
        detalle={
            "nombre": nombre,
            "tipo": tipo.value,
            "modo_sombra": modo_sombra,
            "t_zona_min": t_zona_min,
            "t_rastro": t_rastro,
        },
    )
    return incidente_id


async def obtener(c: aiosqlite.Connection, incidente_id: int) -> Incidente | None:
    fila = await uno(c, "SELECT * FROM incidente WHERE id = ?", (incidente_id,))
    return None if fila is None else desde_fila(Incidente, fila)


async def abierto(c: aiosqlite.Connection) -> Incidente | None:
    """El incidente abierto, si hay uno (A4: el servidor decide si se va al enlace o a la operativa)."""
    fila = await uno(c, "SELECT * FROM incidente WHERE fin IS NULL")
    return None if fila is None else desde_fila(Incidente, fila)


async def _exigir_abierto(tx: aiosqlite.Connection, incidente_id: int) -> Incidente:
    inc = await obtener(tx, incidente_id)
    if inc is None:
        raise ErrorDatos(f"incidente desconocido: {incidente_id}")
    if inc.fin is not None:
        raise ErrorDatos(f"el incidente {incidente_id} está cerrado")
    return inc


async def cambiar_parametros(
    tx: aiosqlite.Connection,
    incidente_id: int,
    *,
    ts: datetime,
    perfil: str,
    t_zona_min: int | None = None,
    t_rastro: str | None = None,
) -> None:
    """Cambia T_zona o T_rastro durante el incidente (P5). modo_sombra no se puede cambiar."""
    exigir_tx(tx)
    inc = await _exigir_abierto(tx, incidente_id)
    cambios: dict[str, object] = {}
    if t_zona_min is not None:
        if isinstance(t_zona_min, bool) or t_zona_min <= 0:
            raise ErrorDatos("t_zona_min debe ser un número de minutos mayor que 0")
        cambios["t_zona_min"] = t_zona_min
    if t_rastro is not None:
        cambios["t_rastro"] = texto_no_vacio(t_rastro, "t_rastro")
    if not cambios:
        return
    columnas = ", ".join(f"{k} = ?" for k in cambios)
    await modificar(tx, f"UPDATE incidente SET {columnas} WHERE id = ?", (*cambios.values(), incidente_id))
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.INCIDENTE_PARAMETROS,
        detalle={"antes": {k: getattr(inc, k) for k in cambios}, "despues": cambios},
    )


async def cerrar(
    tx: aiosqlite.Connection, incidente_id: int, *, ts: datetime, perfil: str, replegar: Iterable[int] = ()
) -> None:
    """Cierra el incidente y, con él, las asignaciones, pertenencias y cuadrillas abiertas.

    No se permite con maydays sin cerrar (D49), incluidos los reconocidos, los cancelados por el
    bombero y los que llegaron sin incidente (D48): cada uno se cierra antes con "Emergencia
    superada" (D31).

    Cuadrillas desplegadas (D59): si queda alguna que no esté en `replegar`, lanza
    cuadrillas.CuadrillasDesplegadas sin cambiar nada; la API avisa al operador y espera su
    confirmación. Con ella, cada despliegue se cierra a la hora del cierre y queda en la bitácora y
    en el registro de despliegues (D58). La exportación y la retención (SIS-DAT-01) llegan en P7."""
    exigir_tx(tx)
    await _exigir_abierto(tx, incidente_id)
    pendientes = await todos(
        tx,
        "SELECT id FROM alarma WHERE ts_cierre IS NULL AND (incidente_id = ? OR incidente_id IS NULL) ORDER BY id",
        (incidente_id,),
    )
    if pendientes:
        ids = ", ".join(str(f["id"]) for f in pendientes)
        raise ErrorDatos(f"no se puede cerrar el incidente con maydays sin cerrar (alarmas {ids}); ciérralos con 'Emergencia superada' (D49)")
    replegadas = await cuadrillas.replegar_todas(
        tx, incidente_id, replegar, ts=ts, perfil=perfil, accion="cerrar el incidente", motivo="cierre del incidente"
    )
    t = tiempo.a_texto(ts)
    asignaciones = await modificar(
        tx, "UPDATE asignacion SET hasta = ? WHERE incidente_id = ? AND hasta IS NULL", (t, incidente_id)
    )
    miembros = await modificar(
        tx,
        "UPDATE miembro_cuadrilla SET hasta = ? WHERE hasta IS NULL "
        "AND cuadrilla_id IN (SELECT id FROM cuadrilla WHERE incidente_id = ?)",
        (t, incidente_id),
    )
    disueltas = await modificar(
        tx, "UPDATE cuadrilla SET disuelta = ? WHERE incidente_id = ? AND disuelta IS NULL", (t, incidente_id)
    )
    await modificar(tx, "UPDATE incidente SET fin = ? WHERE id = ?", (t, incidente_id))
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.INCIDENTE_CERRADO,
        detalle={
            "asignaciones_cerradas": asignaciones,
            "miembros_cerrados": miembros,
            "cuadrillas_disueltas": disueltas,
            "cuadrillas_replegadas": replegadas,
        },
    )


# --- Asignaciones -------------------------------------------------------------------------


async def asignar(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int,
    bombero_id: int,
    dispositivo_id: str,
    ts: datetime,
    perfil: str,
) -> int:
    """Enlaza un equipo con un bombero en el incidente abierto.

    Si el equipo ya estaba asignado a otro bombero en este incidente, cierra esa asignación y
    conserva el historial (D41: una sola asignación abierta por dispositivo)."""
    exigir_tx(tx)
    await _exigir_abierto(tx, incidente_id)
    previa = await asignacion_abierta(tx, incidente_id, dispositivo_id)
    if previa is not None:
        if previa.bombero_id == bombero_id:
            return previa.id
        await cerrar_asignacion(tx, previa.id, ts=ts, perfil=perfil)
    nombre = await uno(tx, "SELECT nombre FROM bombero WHERE id = ?", (bombero_id,))
    asignacion_id = await insertar(
        tx,
        "INSERT INTO asignacion (incidente_id, bombero_id, dispositivo_id, desde) VALUES (?, ?, ?, ?)",
        (incidente_id, bombero_id, dispositivo_id, tiempo.a_texto(ts)),
    )
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.ASIGNACION_ABIERTA,
        detalle={
            "asignacion_id": asignacion_id,
            "bombero_id": bombero_id,
            "nombre": None if nombre is None else nombre["nombre"],
            "dispositivo_id": dispositivo_id,
        },
    )
    return asignacion_id


async def cerrar_asignacion(tx: aiosqlite.Connection, asignacion_id: int, *, ts: datetime, perfil: str) -> None:
    exigir_tx(tx)
    fila = await uno(tx, "SELECT * FROM asignacion WHERE id = ?", (asignacion_id,))
    if fila is None:
        raise ErrorDatos(f"asignación desconocida: {asignacion_id}")
    a = desde_fila(Asignacion, fila)
    if a.hasta is not None:
        raise ErrorDatos(f"la asignación {asignacion_id} ya está cerrada")
    await modificar(tx, "UPDATE asignacion SET hasta = ? WHERE id = ?", (tiempo.a_texto(ts), asignacion_id))
    await bitacora.registrar(
        tx,
        incidente_id=a.incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.ASIGNACION_CERRADA,
        detalle={"asignacion_id": asignacion_id, "bombero_id": a.bombero_id, "dispositivo_id": a.dispositivo_id},
    )


async def asignacion_abierta(c: aiosqlite.Connection, incidente_id: int, dispositivo_id: str) -> Asignacion | None:
    fila = await uno(
        c,
        "SELECT * FROM asignacion WHERE incidente_id = ? AND dispositivo_id = ? AND hasta IS NULL",
        (incidente_id, dispositivo_id),
    )
    return None if fila is None else desde_fila(Asignacion, fila)


async def asignaciones(c: aiosqlite.Connection, incidente_id: int, *, solo_abiertas: bool = False) -> list[Asignacion]:
    sql = "SELECT * FROM asignacion WHERE incidente_id = ?"
    if solo_abiertas:
        sql += " AND hasta IS NULL"
    filas = await todos(c, sql + " ORDER BY id", (incidente_id,))
    return [desde_fila(Asignacion, f) for f in filas]
