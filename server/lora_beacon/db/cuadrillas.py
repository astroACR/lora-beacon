"""Cuadrillas, pertenencias y tareas (SW-ASG-01, 02, 03 y 04).

* Un bombero está a lo más en una cuadrilla a la vez. Pasarlo a otra cierra su pertenencia
  anterior y conserva el historial (SW-ASG-03).
* El líder debe ser integrante. Si sale de la cuadrilla, la cuadrilla queda sin líder.
* Cada cambio de cuadrilla, líder o tarea queda en la bitácora con hora y perfil (SW-ASG-04).
* El mínimo de integrantes (SW-ASG-05, "nadie sale solo") es PV con el GTO: no se impone aquí.
* Orden (D57): una cuadrilla nueva queda al final de la lista de su incidente; el CI la reordena.
* Despliegue (D56, D58): "Desplegar" y "Replegar" abren y cierran un despliegue con hora y perfil.
  Cada despliegue parte de cero. El tiempo de cada bombero cuenta desde el despliegue o desde que
  entró a la cuadrilla ya desplegada, lo que ocurra después.
* Una cuadrilla desplegada no se disuelve sin confirmar: quien la disuelve recibe primero el aviso
  (CuadrillasDesplegadas) y, al confirmar, el despliegue se cierra a esa hora (D59).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime

import aiosqlite

from . import bitacora, tiempo
from ._comun import exigir_perfil, exigir_tx, insertar, modificar, texto_no_vacio, todos, uno
from .conexion import ErrorDatos
from .modelos import Cuadrilla, Despliegue, MiembroCuadrilla, Tarea, TipoBitacora, desde_fila


@dataclass(frozen=True)
class CuadrillaVigente:
    cuadrilla: Cuadrilla
    miembros: list[int]  # ids de bombero, el líder primero (SW-UI-06) y luego por orden de ingreso
    tarea: str | None
    ingreso: dict[int, datetime] = field(default_factory=dict)  # bombero → desde cuándo es integrante
    despliegue: Despliegue | None = None  # el despliegue en curso, si está desplegada (D56)


class CuadrillasDesplegadas(ErrorDatos):
    """Hay cuadrillas desplegadas que el operador no confirmó replegar (D59). La API responde con el
    aviso (hora de despliegue, integrantes, tarea y zona aproximada) y espera la confirmación."""

    def __init__(self, cuadrilla_ids: list[int], accion: str) -> None:
        self.cuadrilla_ids = cuadrilla_ids
        lista = ", ".join(str(i) for i in cuadrilla_ids)
        super().__init__(f"hay cuadrillas desplegadas ({lista}): confirma que se repliegan antes de {accion} (D59)")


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
    sin_nominar: int = 0,
) -> int:
    """Arma una cuadrilla con sus integrantes, líder y tarea en una sola transacción (SW-ASG-01)."""
    exigir_tx(tx)
    if isinstance(sin_nominar, bool) or sin_nominar < 0:
        raise ErrorDatos("sin_nominar debe ser un entero mayor o igual a 0")
    inc = await uno(tx, "SELECT fin FROM incidente WHERE id = ?", (incidente_id,))
    if inc is None:
        raise ErrorDatos(f"incidente desconocido: {incidente_id}")
    if inc["fin"] is not None:
        raise ErrorDatos(f"el incidente {incidente_id} está cerrado")
    nombre = texto_no_vacio(nombre, "nombre de la cuadrilla")
    unidad = (unidad_sci or "").strip() or None
    # D57: al final de la lista de su incidente.
    ultimo = await uno(tx, "SELECT coalesce(max(orden), 0) AS m FROM cuadrilla WHERE incidente_id = ?", (incidente_id,))
    assert ultimo is not None
    cuadrilla_id = await insertar(
        tx,
        "INSERT INTO cuadrilla (incidente_id, nombre, unidad_sci, creada, orden, sin_nominar) VALUES (?, ?, ?, ?, ?, ?)",
        (incidente_id, nombre, unidad, tiempo.a_texto(ts), ultimo["m"] + 1, sin_nominar),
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


async def sacar(tx: aiosqlite.Connection, bombero_id: int, *, ts: datetime, perfil: str, motivo: str) -> int | None:
    """Cierra la pertenencia vigente del bombero, si tiene una (al desenlazarlo, D63). Devuelve la
    cuadrilla de la que salió. Si era el líder, la cuadrilla queda sin líder."""
    exigir_tx(tx)
    m = await _pertenencia_vigente(tx, bombero_id)
    if m is None:
        return None
    cu = await obtener(tx, m.cuadrilla_id)
    assert cu is not None
    await _cerrar_pertenencia(tx, cu, m, ts=ts, perfil=perfil, motivo=motivo)
    return cu.id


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


async def renombrar(tx: aiosqlite.Connection, cuadrilla_id: int, nombre: str, *, ts: datetime, perfil: str) -> None:
    """Renombra una cuadrilla vigente (edición inline en Panel Personal)."""
    exigir_tx(tx)
    cu = await _exigir_vigente(tx, cuadrilla_id)
    nuevo = texto_no_vacio(nombre, "nombre de la cuadrilla")
    if nuevo == cu.nombre:
        return
    await modificar(tx, "UPDATE cuadrilla SET nombre = ? WHERE id = ?", (nuevo, cuadrilla_id))
    await bitacora.registrar(
        tx,
        incidente_id=cu.incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.CUADRILLA_RENOMBRADA,
        detalle={"cuadrilla_id": cuadrilla_id, "antes": cu.nombre, "despues": nuevo},
    )


async def cambiar_sin_nominar(
    tx: aiosqlite.Connection, cuadrilla_id: int, sin_nominar: int, *, ts: datetime, perfil: str
) -> None:
    """Actualiza el conteo rápido `+N` de personal sin nominar en la cuadrilla (D93)."""
    exigir_tx(tx)
    if isinstance(sin_nominar, bool) or sin_nominar < 0:
        raise ErrorDatos("sin_nominar debe ser un entero mayor o igual a 0")
    cu = await _exigir_vigente(tx, cuadrilla_id)
    if sin_nominar == cu.sin_nominar:
        return
    await modificar(tx, "UPDATE cuadrilla SET sin_nominar = ? WHERE id = ?", (sin_nominar, cuadrilla_id))
    await bitacora.registrar(
        tx,
        incidente_id=cu.incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.SIN_NOMINAR_CAMBIADO,
        detalle={"cuadrilla_id": cuadrilla_id, "antes": cu.sin_nominar, "despues": sin_nominar},
    )


async def siguiente_nombre(c: aiosqlite.Connection, incidente_id: int) -> str:
    """Genera un nombre correlativo 'Cuadrilla N' sin colisionar con cuadrillas vigentes."""
    filas = await todos(
        c, "SELECT nombre FROM cuadrilla WHERE incidente_id = ? AND disuelta IS NULL", (incidente_id,)
    )
    existentes = {f["nombre"] for f in filas}
    n = 1
    while f"Cuadrilla {n}" in existentes:
        n += 1
    return f"Cuadrilla {n}"


async def disolver(
    tx: aiosqlite.Connection, cuadrilla_id: int, *, ts: datetime, perfil: str, replegar: bool = False
) -> None:
    """Disuelve la cuadrilla. Si está desplegada, exige `replegar=True` (D59): sin la confirmación
    lanza CuadrillasDesplegadas; con ella, cierra el despliegue a esta hora antes de disolverla."""
    exigir_tx(tx)
    cu = await _exigir_vigente(tx, cuadrilla_id)
    if await despliegue_abierto(tx, cuadrilla_id) is not None:
        if not replegar:
            raise CuadrillasDesplegadas([cuadrilla_id], "disolverla")
        await _cerrar_despliegue(tx, cu, ts=ts, perfil=perfil, motivo="cuadrilla disuelta")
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


# --- Despliegue (D56, D58) y orden (D57) ----------------------------------------------------


async def despliegue_abierto(c: aiosqlite.Connection, cuadrilla_id: int) -> Despliegue | None:
    fila = await uno(c, "SELECT * FROM despliegue WHERE cuadrilla_id = ? AND hasta IS NULL", (cuadrilla_id,))
    return None if fila is None else desde_fila(Despliegue, fila)


@dataclass(frozen=True)
class BajoMinimo:
    """D80: la cuadrilla se despliega con menos de N_mín_cuadrilla integrantes (aviso, sin bloqueo)."""

    integrantes: int
    minimo: int


async def integrantes(c: aiosqlite.Connection, cuadrilla_id: int) -> int:
    fila = await uno(c, "SELECT count(*) AS n FROM miembro_cuadrilla WHERE cuadrilla_id = ? AND hasta IS NULL", (cuadrilla_id,))
    assert fila is not None
    return int(fila["n"])


async def desplegar(
    tx: aiosqlite.Connection, cuadrilla_id: int, *, ts: datetime, perfil: str, n_min: int | None = None
) -> tuple[int, BajoMinimo | None]:
    """"Desplegar" (D56): abre un despliegue nuevo, que parte de cero (D58).

    Con `n_min` (N_mín_cuadrilla, D74): si la cuadrilla tiene menos integrantes, se despliega igual y
    el aviso queda en la bitácora junto con el despliegue (D80). Devuelve el id del despliegue y el
    aviso, si lo hubo."""
    exigir_tx(tx)
    p = exigir_perfil(perfil)
    cu = await _exigir_vigente(tx, cuadrilla_id)
    if await despliegue_abierto(tx, cuadrilla_id) is not None:
        raise ErrorDatos(f"la cuadrilla {cuadrilla_id} ya está desplegada")
    despliegue_id = await insertar(
        tx,
        "INSERT INTO despliegue (cuadrilla_id, desde, perfil_desde) VALUES (?, ?, ?)",
        (cuadrilla_id, tiempo.a_texto(ts), p.value),
    )
    n = (await integrantes(tx, cuadrilla_id)) + cu.sin_nominar
    aviso = BajoMinimo(n, n_min) if n_min is not None and n < n_min else None
    detalle: dict[str, object] = {
        "cuadrilla_id": cuadrilla_id,
        "despliegue_id": despliegue_id,
        "nombre": cu.nombre,
        "integrantes": n,
    }
    if aviso is not None:
        detalle["bajo_minimo"] = {"integrantes": aviso.integrantes, "minimo": aviso.minimo}
    await bitacora.registrar(
        tx, incidente_id=cu.incidente_id, ts=ts, perfil=p, tipo=TipoBitacora.CUADRILLA_DESPLEGADA, detalle=detalle
    )
    return despliegue_id, aviso


async def _cerrar_despliegue(
    tx: aiosqlite.Connection, cu: Cuadrilla, *, ts: datetime, perfil: str, motivo: str | None = None
) -> None:
    p = exigir_perfil(perfil)
    d = await despliegue_abierto(tx, cu.id)
    if d is None:
        raise ErrorDatos(f"la cuadrilla {cu.id} no está desplegada")
    if ts < d.desde:
        raise ErrorDatos("el repliegue no puede ser anterior al despliegue")
    await modificar(
        tx, "UPDATE despliegue SET hasta = ?, perfil_hasta = ? WHERE id = ?", (tiempo.a_texto(ts), p.value, d.id)
    )
    detalle: dict[str, object] = {
        "cuadrilla_id": cu.id,
        "despliegue_id": d.id,
        "nombre": cu.nombre,
        "desde": tiempo.a_texto(d.desde),
        "duracion_s": round((ts - d.desde).total_seconds()),
    }
    if motivo:
        detalle["motivo"] = motivo
    await bitacora.registrar(
        tx, incidente_id=cu.incidente_id, ts=ts, perfil=p, tipo=TipoBitacora.CUADRILLA_REPLEGADA, detalle=detalle
    )


async def replegar(tx: aiosqlite.Connection, cuadrilla_id: int, *, ts: datetime, perfil: str, motivo: str | None = None) -> None:
    """"Replegar" (D56): cierra el despliegue en curso. Queda en el registro de despliegues (D58)."""
    exigir_tx(tx)
    cu = await _exigir_vigente(tx, cuadrilla_id)
    await _cerrar_despliegue(tx, cu, ts=ts, perfil=perfil, motivo=motivo)


async def replegar_todas(
    tx: aiosqlite.Connection,
    incidente_id: int,
    confirmadas: Iterable[int],
    *,
    ts: datetime,
    perfil: str,
    accion: str,
    motivo: str,
) -> list[int]:
    """Repliega las cuadrillas desplegadas del incidente si el operador las confirmó todas (D59).

    Si queda alguna desplegada que no está en `confirmadas`, lanza CuadrillasDesplegadas sin cambiar
    nada. Una confirmada que ya no está desplegada se ignora. Devuelve las que se replegaron."""
    exigir_tx(tx)
    confirmadas = set(confirmadas)
    desplegadas = [f["cuadrilla_id"] for f in await todos(
        tx,
        "SELECT d.cuadrilla_id FROM despliegue d JOIN cuadrilla c ON c.id = d.cuadrilla_id "
        "WHERE c.incidente_id = ? AND d.hasta IS NULL ORDER BY c.orden, c.id",
        (incidente_id,),
    )]
    faltan = [i for i in desplegadas if i not in confirmadas]
    if faltan:
        raise CuadrillasDesplegadas(desplegadas, accion)
    for cuadrilla_id in desplegadas:
        cu = await obtener(tx, cuadrilla_id)
        assert cu is not None
        await _cerrar_despliegue(tx, cu, ts=ts, perfil=perfil, motivo=motivo)
    return desplegadas


async def reordenar(tx: aiosqlite.Connection, incidente_id: int, orden: list[int], *, ts: datetime, perfil: str) -> None:
    """El CI fija el orden de la lista (D57). `orden` debe traer exactamente las cuadrillas vigentes
    del incidente, cada una una vez."""
    exigir_tx(tx)
    actuales = [f["id"] for f in await todos(
        tx, "SELECT id FROM cuadrilla WHERE incidente_id = ? AND disuelta IS NULL ORDER BY orden, id", (incidente_id,)
    )]
    if len(orden) != len(set(orden)) or set(orden) != set(actuales):
        raise ErrorDatos("el orden debe incluir cada cuadrilla vigente del incidente una sola vez")
    if orden == actuales:
        return
    for posicion, cuadrilla_id in enumerate(orden, start=1):
        await modificar(tx, "UPDATE cuadrilla SET orden = ? WHERE id = ?", (posicion, cuadrilla_id))
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.CUADRILLAS_ORDENADAS,
        detalle={"antes": actuales, "despues": orden},
    )


# --- Lecturas -----------------------------------------------------------------------------


async def vigentes(c: aiosqlite.Connection, incidente_id: int) -> list[CuadrillaVigente]:
    """Cuadrillas sin disolver del incidente en el orden que fija el CI (D57), con integrantes (líder
    primero), su hora de ingreso, la tarea vigente y el despliegue en curso."""
    filas = await todos(
        c, "SELECT * FROM cuadrilla WHERE incidente_id = ? AND disuelta IS NULL ORDER BY orden, id", (incidente_id,)
    )
    resultado = []
    for fila in filas:
        cu = desde_fila(Cuadrilla, fila)
        miembros = await todos(
            c,
            "SELECT bombero_id, desde FROM miembro_cuadrilla WHERE cuadrilla_id = ? AND hasta IS NULL ORDER BY id",
            (cu.id,),
        )
        ids = [r["bombero_id"] for r in miembros]
        if cu.lider_bombero_id in ids:
            ids.remove(cu.lider_bombero_id)
            ids.insert(0, cu.lider_bombero_id)
        t = await uno(c, "SELECT texto FROM tarea WHERE cuadrilla_id = ? ORDER BY id DESC LIMIT 1", (cu.id,))
        resultado.append(
            CuadrillaVigente(
                cu,
                ids,
                None if t is None else t["texto"],
                ingreso={r["bombero_id"]: tiempo.desde_texto(r["desde"]) for r in miembros},
                despliegue=await despliegue_abierto(c, cu.id),
            )
        )
    return resultado


@dataclass(frozen=True)
class IntegranteDespliegue:
    bombero_id: int
    nombre: str
    desde: datetime  # el más tardío entre el despliegue y su ingreso a la cuadrilla
    hasta: datetime | None  # el más temprano entre el repliegue y su salida; None: sigue desplegado


@dataclass(frozen=True)
class RegistroDespliegue:
    """Una fila del registro de despliegues (D58, SW-DAT-03)."""

    despliegue: Despliegue
    cuadrilla: Cuadrilla
    tarea: str | None  # la tarea vigente al desplegar (o la primera que tuvo después)
    integrantes: list[IntegranteDespliegue]

    @property
    def duracion_s(self) -> float | None:
        """Tiempo total (hasta − desde); None mientras siga desplegada."""
        d = self.despliegue
        return None if d.hasta is None else (d.hasta - d.desde).total_seconds()


async def registro_despliegues(c: aiosqlite.Connection, incidente_id: int) -> list[RegistroDespliegue]:
    """Todos los despliegues del incidente, del más antiguo al más reciente, con sus integrantes (D58).

    Integrantes: quienes fueron miembros de la cuadrilla en algún momento entre la salida y el
    regreso, cada uno con sus propias horas. Las horas se comparan en Python (ver tiempo.py)."""
    filas = await todos(
        c,
        "SELECT d.* FROM despliegue d JOIN cuadrilla c ON c.id = d.cuadrilla_id WHERE c.incidente_id = ? ORDER BY d.id",
        (incidente_id,),
    )
    resultado = []
    for fila in filas:
        d = desde_fila(Despliegue, fila)
        cu = await obtener(c, d.cuadrilla_id)
        assert cu is not None
        integrantes = []
        for m in await todos(
            c,
            "SELECT m.*, b.nombre FROM miembro_cuadrilla m JOIN bombero b ON b.id = m.bombero_id "
            "WHERE m.cuadrilla_id = ? ORDER BY m.id",
            (d.cuadrilla_id,),
        ):
            m_desde, m_hasta = tiempo.desde_texto(m["desde"]), tiempo.opcional(m["hasta"])
            if d.hasta is not None and m_desde >= d.hasta:
                continue  # entró después del regreso
            if m_hasta is not None and m_hasta <= d.desde:
                continue  # salió antes de la salida
            hasta = m_hasta if d.hasta is None else (d.hasta if m_hasta is None else min(m_hasta, d.hasta))
            integrantes.append(IntegranteDespliegue(m["bombero_id"], m["nombre"], max(m_desde, d.desde), hasta))
        tareas_cu = await tareas(c, d.cuadrilla_id)
        previas = [t for t in tareas_cu if t.desde <= d.desde]
        tarea = previas[-1] if previas else (tareas_cu[0] if tareas_cu else None)
        resultado.append(RegistroDespliegue(d, cu, None if tarea is None else tarea.texto, integrantes))
    return resultado


async def historial_bombero(c: aiosqlite.Connection, bombero_id: int) -> list[MiembroCuadrilla]:
    """Todas las pertenencias de un bombero, también las cerradas (SW-ASG-03)."""
    filas = await todos(c, "SELECT * FROM miembro_cuadrilla WHERE bombero_id = ? ORDER BY id", (bombero_id,))
    return [desde_fila(MiembroCuadrilla, f) for f in filas]


async def tareas(c: aiosqlite.Connection, cuadrilla_id: int) -> list[Tarea]:
    filas = await todos(c, "SELECT * FROM tarea WHERE cuadrilla_id = ? ORDER BY id", (cuadrilla_id,))
    return [desde_fila(Tarea, f) for f in filas]
