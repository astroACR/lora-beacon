"""Incidentes y asignaciones equipo–bombero (B3, D41). Cada acción queda en la bitácora."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime

import aiosqlite

from . import bitacora, cuadrillas, tiempo
from ._comun import exigir_tx, insertar, modificar, texto_no_vacio, todos, uno
from .conexion import ErrorDatos
from .modelos import Asignacion, Incidente, MotivoDesenlace, TipoBitacora, TipoDispositivo, TipoIncidente, desde_fila


class MaydayAbierto(ErrorDatos):
    """El equipo tiene un mayday sin cerrar: no se desenlaza ni se cambia hasta cerrarlo con
    "Emergencia superada" (D63, D31). Una persona en emergencia no sale de la lista."""

    def __init__(self, dispositivo_id: str, alarma_ids: list[int]) -> None:
        self.alarma_ids = alarma_ids
        lista = ", ".join(str(i) for i in alarma_ids)
        super().__init__(
            f"{dispositivo_id} tiene un mayday sin cerrar (alarmas {lista}): ciérralo con 'Emergencia superada' antes (D63)"
        )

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
    nombre = nombre.strip()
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
    nombre: str | None = None,
    t_zona_min: int | None = None,
    t_rastro: str | None = None,
) -> None:
    """Asigna una vez el nombre y cambia T_zona o T_rastro. modo_sombra no se puede cambiar."""
    exigir_tx(tx)
    inc = await _exigir_abierto(tx, incidente_id)
    cambios: dict[str, object] = {}
    if t_zona_min is not None:
        if isinstance(t_zona_min, bool) or t_zona_min <= 0:
            raise ErrorDatos("t_zona_min debe ser un número de minutos mayor que 0")
        cambios["t_zona_min"] = t_zona_min
    if t_rastro is not None:
        cambios["t_rastro"] = texto_no_vacio(t_rastro, "t_rastro")
    if nombre is not None:
        if inc.nombre.strip():
            raise ErrorDatos("el nombre del incidente ya fue asignado y no se puede cambiar")
        cambios["nombre"] = texto_no_vacio(nombre, "nombre del incidente")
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
    dispositivo_id: str | None,
    ts: datetime,
    perfil: str,
) -> int:
    """Enlaza un equipo (o `None` para personal nominal sin wearable, D93) con un bombero en el incidente abierto.

    Un equipo tiene a lo más un bombero y un bombero a lo más un equipo (D41, D63). Si el equipo ya
    es de otro bombero, falla: antes hay que desenlazarlo (`desenlazar`, con su motivo y sus
    reglas). Si el bombero ya tiene otro equipo, falla: eso es `cambiar_equipo`."""
    exigir_tx(tx)
    await _exigir_abierto(tx, incidente_id)
    if dispositivo_id is not None:
        previa = await asignacion_abierta(tx, incidente_id, dispositivo_id)
        if previa is not None:
            if previa.bombero_id == bombero_id:
                return previa.id
            raise ErrorDatos(f"{dispositivo_id} está enlazado con otro bombero: desenlázalo antes (D63)")
    otro = await uno(
        tx,
        "SELECT id, dispositivo_id FROM asignacion WHERE incidente_id = ? AND bombero_id = ? AND hasta IS NULL",
        (incidente_id, bombero_id),
    )
    if otro is not None:
        if otro["dispositivo_id"] is None and dispositivo_id is None:
            return int(otro["id"])
        raise ErrorDatos(f"el bombero {bombero_id} ya tiene el equipo {otro['dispositivo_id']}: usa cambiar_equipo (D63)")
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


async def cerrar_asignacion(
    tx: aiosqlite.Connection, asignacion_id: int, *, ts: datetime, perfil: str, detalle: dict[str, object] | None = None
) -> None:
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
        detalle={
            "asignacion_id": asignacion_id,
            "bombero_id": a.bombero_id,
            "dispositivo_id": a.dispositivo_id,
            **(detalle or {}),
        },
    )


async def maydays_del_equipo(c: aiosqlite.Connection, dispositivo_id: str) -> list[int]:
    """Alarmas sin cerrar del equipo: las que ya tienen su etiqueta o vienen de su node_id actual."""
    filas = await todos(
        c,
        "SELECT a.id FROM alarma a WHERE a.ts_cierre IS NULL AND (a.dispositivo_id = ? OR "
        "(a.dispositivo_id IS NULL AND a.node_id = (SELECT node_id FROM dispositivo WHERE id = ?))) ORDER BY a.id",
        (dispositivo_id, dispositivo_id),
    )
    return [f["id"] for f in filas]


async def _exigir_enlace_sin_mayday(tx: aiosqlite.Connection, incidente_id: int, dispositivo_id: str) -> Asignacion:
    await _exigir_abierto(tx, incidente_id)
    a = await asignacion_abierta(tx, incidente_id, dispositivo_id)
    if a is None:
        raise ErrorDatos(f"{dispositivo_id} no está enlazado en el incidente {incidente_id}")
    abiertas = await maydays_del_equipo(tx, dispositivo_id)
    if abiertas:
        raise MaydayAbierto(dispositivo_id, abiertas)
    return a


async def desenlazar(
    tx: aiosqlite.Connection,
    incidente_id: int,
    dispositivo_id: str,
    *,
    motivo: MotivoDesenlace | str,
    ts: datetime,
    perfil: str,
    detalle: str | None = None,
) -> tuple[int, int | None]:
    """Termina el enlace del equipo con su bombero (D63): el bombero sale de la lista y de su
    cuadrilla a esta hora. Motivo obligatorio. Con un mayday sin cerrar de ese equipo, lanza
    MaydayAbierto y no cambia nada. El aviso previo (cuadrilla desplegada, sin reporte) y su
    confirmación los maneja la API, que conoce el estado del motor.

    Devuelve el bombero y la cuadrilla de la que salió (None si no estaba en una)."""
    exigir_tx(tx)
    try:
        motivo = MotivoDesenlace(motivo)
    except ValueError:
        raise ErrorDatos(f"motivo de desenlace desconocido: {motivo!r}") from None
    a = await _exigir_enlace_sin_mayday(tx, incidente_id, dispositivo_id)
    texto = (detalle or "").strip() or None
    cuadrilla_id = await cuadrillas.sacar(tx, a.bombero_id, ts=ts, perfil=perfil, motivo=f"desenlazado: {motivo.value}")
    await cerrar_asignacion(
        tx, a.id, ts=ts, perfil=perfil, detalle={"motivo": motivo.value, "detalle": texto, "cuadrilla_id": cuadrilla_id}
    )
    return a.bombero_id, cuadrilla_id


async def desenlazar_bombero(
    tx: aiosqlite.Connection,
    incidente_id: int,
    bombero_id: int,
    *,
    motivo: MotivoDesenlace | str,
    ts: datetime,
    perfil: str,
    detalle: str | None = None,
) -> tuple[int, int | None]:
    """Retira un bombero (con o sin wearable, D93) del incidente."""
    exigir_tx(tx)
    await _exigir_abierto(tx, incidente_id)
    fila = await uno(
        tx,
        "SELECT * FROM asignacion WHERE incidente_id = ? AND bombero_id = ? AND hasta IS NULL",
        (incidente_id, bombero_id),
    )
    if fila is None:
        raise ErrorDatos(f"el bombero {bombero_id} no está activo en el incidente {incidente_id}")
    a = desde_fila(Asignacion, fila)
    if a.dispositivo_id is not None:
        return await desenlazar(tx, incidente_id, a.dispositivo_id, motivo=motivo, ts=ts, perfil=perfil, detalle=detalle)
    try:
        motivo_enum = MotivoDesenlace(motivo)
    except ValueError:
        raise ErrorDatos(f"motivo de desenlace desconocido: {motivo!r}") from None
    texto = (detalle or "").strip() or None
    cuadrilla_id = await cuadrillas.sacar(tx, bombero_id, ts=ts, perfil=perfil, motivo=f"retirado: {motivo_enum.value}")
    await cerrar_asignacion(
        tx, a.id, ts=ts, perfil=perfil, detalle={"motivo": motivo_enum.value, "detalle": texto, "cuadrilla_id": cuadrilla_id}
    )
    return bombero_id, cuadrilla_id


async def cambiar_equipo(
    tx: aiosqlite.Connection,
    incidente_id: int,
    dispositivo_actual: str,
    dispositivo_nuevo: str,
    *,
    ts: datetime,
    perfil: str,
    detalle: str | None = None,
) -> int:
    """El mismo bombero sigue con otro wearable (D63): en el mismo instante se cierra el enlace del
    equipo actual y se abre el del nuevo. No cambian su cuadrilla, su rol de líder ni su tiempo
    desplegado. El equipo anterior queda libre. Con un mayday sin cerrar del equipo actual, lanza
    MaydayAbierto. Devuelve la asignación nueva."""
    exigir_tx(tx)
    a = await _exigir_enlace_sin_mayday(tx, incidente_id, dispositivo_actual)
    fila = await uno(tx, "SELECT tipo FROM dispositivo WHERE id = ?", (dispositivo_nuevo,))
    if fila is None:
        raise ErrorDatos(f"equipo desconocido: {dispositivo_nuevo!r}")
    if fila["tipo"] != TipoDispositivo.WEARABLE:
        raise ErrorDatos(f"{dispositivo_nuevo} es un {fila['tipo']}: solo se enlazan wearables a un bombero")
    if await asignacion_abierta(tx, incidente_id, dispositivo_nuevo) is not None:
        raise ErrorDatos(f"{dispositivo_nuevo} ya está enlazado: desenlázalo antes (D63)")
    t = tiempo.a_texto(ts)
    await modificar(tx, "UPDATE asignacion SET hasta = ? WHERE id = ?", (t, a.id))
    nueva = await insertar(
        tx,
        "INSERT INTO asignacion (incidente_id, bombero_id, dispositivo_id, desde) VALUES (?, ?, ?, ?)",
        (incidente_id, a.bombero_id, dispositivo_nuevo, t),
    )
    nombre = await uno(tx, "SELECT nombre FROM bombero WHERE id = ?", (a.bombero_id,))
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.EQUIPO_CAMBIADO,
        detalle={
            "bombero_id": a.bombero_id,
            "nombre": None if nombre is None else nombre["nombre"],
            "antes": dispositivo_actual,
            "despues": dispositivo_nuevo,
            "asignacion_cerrada": a.id,
            "asignacion_nueva": nueva,
            "detalle": (detalle or "").strip() or None,
        },
    )
    return nueva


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
