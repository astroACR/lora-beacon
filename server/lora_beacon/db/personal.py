"""Bomberos, dispositivos, historial de node_id (B3; D27) y nodos no identificados (D47)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime

import aiosqlite

from . import bitacora, tiempo
from ._comun import exigir_tx, insertar, modificar, texto_no_vacio, todos, uno
from .conexion import ErrorDatos
from .modelos import Bombero, Dispositivo, NodoHistorial, TipoBitacora, TipoDispositivo, desde_fila

# --- Bomberos -----------------------------------------------------------------------------


async def crear_bombero(tx: aiosqlite.Connection, nombre: str, rol: str | None = None) -> int:
    """Nombre en texto libre, escrito en el momento del enlace (SW-ASG-02)."""
    exigir_tx(tx)
    return await insertar(
        tx, "INSERT INTO bombero (nombre, rol) VALUES (?, ?)", (texto_no_vacio(nombre, "nombre"), rol)
    )


async def obtener_bombero(c: aiosqlite.Connection, bombero_id: int) -> Bombero | None:
    fila = await uno(c, "SELECT * FROM bombero WHERE id = ?", (bombero_id,))
    return None if fila is None else desde_fila(Bombero, fila)


async def bomberos(c: aiosqlite.Connection) -> list[Bombero]:
    return [desde_fila(Bombero, f) for f in await todos(c, "SELECT * FROM bombero ORDER BY id")]


# --- Dispositivos -------------------------------------------------------------------------


async def registrar_dispositivo(
    tx: aiosqlite.Connection,
    dispositivo_id: str,
    tipo: TipoDispositivo | str,
    ts: datetime,
    *,
    node_id: int | None = None,
    hw_version: str | None = None,
) -> None:
    """Da de alta un equipo por su etiqueta impresa (D27). Si ya se conoce su node_id, abre
    también su historial."""
    exigir_tx(tx)
    try:
        tipo = TipoDispositivo(tipo)
    except ValueError:
        raise ErrorDatos(f"tipo de dispositivo desconocido: {tipo!r}") from None
    etiqueta = texto_no_vacio(dispositivo_id, "id del dispositivo")
    await insertar(
        tx,
        "INSERT INTO dispositivo (id, tipo, hw_version) VALUES (?, ?, ?)",
        (etiqueta, tipo.value, hw_version),
    )
    if node_id is not None:
        await cambiar_node_id(tx, etiqueta, node_id, ts)


async def obtener_dispositivo(c: aiosqlite.Connection, dispositivo_id: str) -> Dispositivo | None:
    fila = await uno(c, "SELECT * FROM dispositivo WHERE id = ?", (dispositivo_id,))
    return None if fila is None else desde_fila(Dispositivo, fila)


async def dispositivos(c: aiosqlite.Connection) -> list[Dispositivo]:
    return [desde_fila(Dispositivo, f) for f in await todos(c, "SELECT * FROM dispositivo ORDER BY id")]


async def node_ids_registrados(c: aiosqlite.Connection) -> set[int]:
    """Todos los node_id que tuvo algún equipo, vigentes o no (D27). Un node_id antiguo de un equipo
    registrado no es un nodo no identificado (D47)."""
    return {f["node_id"] for f in await todos(c, "SELECT DISTINCT node_id FROM nodo_historial")}


async def dispositivo_por_node_id(c: aiosqlite.Connection, node_id: int) -> Dispositivo | None:
    """El equipo que hoy usa ese node_id (lo usa la ingesta para identificar cada paquete)."""
    fila = await uno(c, "SELECT * FROM dispositivo WHERE node_id = ?", (node_id,))
    return None if fila is None else desde_fila(Dispositivo, fila)


async def equipo_de(c: aiosqlite.Connection, node_id: int) -> str | None:
    """Etiqueta del equipo que hoy tiene ese node_id, o None si no está registrado (D47)."""
    fila = await uno(c, "SELECT id FROM dispositivo WHERE node_id = ?", (node_id,))
    return None if fila is None else fila["id"]


async def cambiar_node_id(tx: aiosqlite.Connection, dispositivo_id: str, node_id: int, ts: datetime) -> None:
    """Registra el node_id vigente de un equipo y conserva el anterior en nodo_historial (D27).

    Si el node_id ya lo usa otro equipo, falla: dos equipos no comparten número de nodo, y
    decidir cuál de los dos quedó mal configurado no le corresponde a esta capa."""
    exigir_tx(tx)
    actual = await obtener_dispositivo(tx, dispositivo_id)
    if actual is None:
        raise ErrorDatos(f"dispositivo desconocido: {dispositivo_id!r}")
    if actual.node_id == node_id:
        return
    otro = await dispositivo_por_node_id(tx, node_id)
    if otro is not None:
        raise ErrorDatos(f"el node_id {node_id} ya lo usa el dispositivo {otro.id!r}")
    t = tiempo.a_texto(ts)
    await modificar(
        tx, "UPDATE nodo_historial SET hasta = ? WHERE dispositivo_id = ? AND hasta IS NULL", (t, dispositivo_id)
    )
    await insertar(
        tx, "INSERT INTO nodo_historial (dispositivo_id, node_id, desde) VALUES (?, ?, ?)", (dispositivo_id, node_id, t)
    )
    await modificar(tx, "UPDATE dispositivo SET node_id = ? WHERE id = ?", (node_id, dispositivo_id))


async def historial_node_id(c: aiosqlite.Connection, dispositivo_id: str) -> list[NodoHistorial]:
    filas = await todos(c, "SELECT * FROM nodo_historial WHERE dispositivo_id = ? ORDER BY id", (dispositivo_id,))
    return [desde_fila(NodoHistorial, f) for f in filas]


# --- Nodos no identificados (D47) --------------------------------------------------------


@dataclass(frozen=True)
class NodoNoIdentificado:
    node_id: int
    primer_paquete: datetime
    ultimo_paquete: datetime
    paquetes: int
    alarmas_abiertas: int


async def nodos_no_identificados(c: aiosqlite.Connection) -> list[NodoNoIdentificado]:
    """node_id que enviaron paquetes y no corresponden a ningún equipo registrado.

    El orden es el de su primer paquete. Las horas se comparan en Python, no como texto (ver tiempo.py)."""
    filas = await todos(
        c,
        "SELECT e.node_id, min(e.id) AS primero, max(e.id) AS ultimo, count(*) AS paquetes, "
        "  (SELECT count(*) FROM alarma a WHERE a.node_id = e.node_id "
        "     AND a.dispositivo_id IS NULL AND a.ts_cierre IS NULL) AS alarmas_abiertas "
        "FROM evento e WHERE e.dispositivo_id IS NULL GROUP BY e.node_id ORDER BY primero",
    )
    resultado = []
    for f in filas:
        primero = await uno(c, "SELECT ts_rx FROM evento WHERE id = ?", (f["primero"],))
        ultimo = await uno(c, "SELECT ts_rx FROM evento WHERE id = ?", (f["ultimo"],))
        assert primero is not None and ultimo is not None
        resultado.append(
            NodoNoIdentificado(
                node_id=f["node_id"],
                primer_paquete=tiempo.desde_texto(primero["ts_rx"]),
                ultimo_paquete=tiempo.desde_texto(ultimo["ts_rx"]),
                paquetes=f["paquetes"],
                alarmas_abiertas=f["alarmas_abiertas"],
            )
        )
    return resultado


async def identificar_nodo(
    tx: aiosqlite.Connection,
    node_id: int,
    dispositivo_id: str,
    *,
    ts: datetime,
    perfil: str,
    tipo: TipoDispositivo | str | None = None,
    hw_version: str | None = None,
) -> None:
    """El CI identifica un nodo no identificado (D47), en uno de dos casos:

    * Equipo registrado cuyo node_id cambió (por ejemplo, al actualizar el firmware, D27): se
      da solo `dispositivo_id`. Su node_id anterior queda en el historial.
    * Equipo nuevo: se dan la etiqueta impresa y el `tipo`, y se registra.

    Los eventos y las alarmas que llegaron sin equipo quedan asociados a él (los datos recibidos no
    cambian; solo se completa el equipo). El historial de node_id empieza con el primer paquete
    recibido de ese nodo. Queda en la bitácora con hora y perfil."""
    exigir_tx(tx)
    if await equipo_de(tx, node_id) is not None:
        raise ErrorDatos(f"el node_id {node_id} ya corresponde a un equipo registrado")
    etiqueta = texto_no_vacio(dispositivo_id, "id del dispositivo")
    nuevo = await obtener_dispositivo(tx, etiqueta) is None
    if nuevo:
        if tipo is None:
            raise ErrorDatos(f"{etiqueta!r} no está registrado: para darlo de alta indica su tipo")
        await registrar_dispositivo(tx, etiqueta, tipo, ts, hw_version=hw_version)
    elif tipo is not None or hw_version is not None:
        raise ErrorDatos(f"{etiqueta!r} ya está registrado: no se cambian su tipo ni su versión al identificarlo")

    primero = await uno(
        tx, "SELECT ts_rx FROM evento WHERE node_id = ? AND dispositivo_id IS NULL ORDER BY id LIMIT 1", (node_id,)
    )
    desde = ts if primero is None else min(ts, tiempo.desde_texto(primero["ts_rx"]))
    await cambiar_node_id(tx, etiqueta, node_id, desde)
    eventos = await modificar(
        tx, "UPDATE evento SET dispositivo_id = ? WHERE node_id = ? AND dispositivo_id IS NULL", (etiqueta, node_id)
    )
    alarmas = await modificar(
        tx, "UPDATE alarma SET dispositivo_id = ? WHERE node_id = ? AND dispositivo_id IS NULL", (etiqueta, node_id)
    )
    abierto = await uno(tx, "SELECT id FROM incidente WHERE fin IS NULL")
    await bitacora.registrar(
        tx,
        incidente_id=None if abierto is None else abierto["id"],
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.NODO_IDENTIFICADO,
        detalle={
            "node_id": node_id,
            "dispositivo_id": etiqueta,
            "equipo_nuevo": nuevo,
            "eventos": eventos,
            "alarmas": alarmas,
        },
    )


# --- Nodos ajenos (D77) -------------------------------------------------------------------
#
# Un nodo no identificado se puede marcar como "ajeno" (de otra compañía): pasa a una sección plegada
# de la interfaz, pero sus maydays nunca se ocultan. La marca vale hasta que alguien la deshaga,
# también en incidentes siguientes (decisión del autor, P5). Se guarda solo en la bitácora, que es
# de solo inserción: cada entrada `nodo_ajeno` marca o desmarca, y manda la última de cada node_id.
# Así no cambia el esquema (B3) y la historia de la marca queda completa.


async def nodos_ajenos(c: aiosqlite.Connection) -> set[int]:
    """node_id marcados hoy como ajenos (la última entrada de cada uno manda)."""
    marcados: set[int] = set()
    for f in await todos(c, "SELECT detalle FROM bitacora WHERE tipo = ? ORDER BY id", (TipoBitacora.NODO_AJENO.value,)):
        d = json.loads(f["detalle"])
        if d["ajeno"]:
            marcados.add(int(d["node_id"]))
        else:
            marcados.discard(int(d["node_id"]))
    return marcados


async def marcar_ajeno(tx: aiosqlite.Connection, node_id: int, ajeno: bool, *, ts: datetime, perfil: str) -> bool:
    """Marca (o desmarca) un nodo no identificado como ajeno, con hora y perfil (D77). Solo un nodo
    que no es de ningún equipo registrado. Devuelve False si la marca ya estaba así (no registra)."""
    exigir_tx(tx)
    if await equipo_de(tx, node_id) is not None or node_id in await node_ids_registrados(tx):
        raise ErrorDatos(f"el node_id {node_id} corresponde a un equipo registrado: no es un nodo no identificado")
    if (node_id in await nodos_ajenos(tx)) == ajeno:
        return False
    abierto = await uno(tx, "SELECT id FROM incidente WHERE fin IS NULL")
    await bitacora.registrar(
        tx,
        incidente_id=None if abierto is None else abierto["id"],
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.NODO_AJENO,
        detalle={"node_id": node_id, "ajeno": ajeno},
    )
    return True
