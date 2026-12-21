"""API REST + SSE entre el servidor local y la interfaz (contrato B4; plan, sección 7).

* Toda acción que cambia datos exige la cabecera `X-Perfil` (ci, ayudante_general u operador_rf;
  sin contraseña, D14, SW-UI-02) y queda en la bitácora con hora y perfil, en la misma transacción
  que el cambio (los repositorios de db/ lo garantizan).
* Después de cada acción, el procesador vuelve a leer la BD y compone la foto: el cambio sale por
  SSE con su seq antes de que la respuesta llegue al cliente, y la respuesta trae ese `seq`.
* Errores: `{"detail": {"codigo": ..., "mensaje": ...}}`. 400 sin perfil válido, 404 si no existe,
  409 si viola una regla (D31, D49, D59, D63…), 422 si el cuerpo no es válido.
* La hora de cada acción es la del reloj del servidor (inyectado: las pruebas usan uno falso).
"""

from __future__ import annotations

import contextlib
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Annotated, Any, Literal

import aiosqlite
import utm as _utm
from fastapi import APIRouter, Body, FastAPI, Header, Request
from fastapi.exceptions import HTTPException
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, Field, StrictBool

from .. import config
from ..auth_lan import token_desde_request
from ..db import BaseDatos, ErrorDatos, alarmas, bitacora, clima, cuadrillas, cuerpo_xlsx, incidentes, padron, personal, posiciones
from ..db import eventos as repo_eventos  # `eventos` es la ruta del SSE
from ..db.clima import LecturaClima
from ..db.cuadrillas import BajoMinimo, CuadrillasDesplegadas
from ..db.modelos import ConfirmadoPor, Evento, MotivoDesenlace, Perfil, TipoDispositivo, TipoEvento, TipoIncidente
from ..engine.motor import Estado, hora_del_fix
from ..engine.reproduccion import construir_reproduccion
from ..export.despliegues_csv import exportar_despliegues
from ..export.registro_csv import exportar_registro
from ..export.sci204 import datos_sci204, exportar_sci204
from ..export.sci211 import datos_sci211, exportar_sci211
from ..export import resolver_incidente
from ..geo.utm import a_utm, centroide
from ..ingest.modelo import EventoRadio
from ..ingest.procesador import Procesador
from . import entidades
from .difusion import Difusor, MonitorEnlace
from .entidades import Entidad, Serializador, hora, parametros_interfaz

router = APIRouter(prefix="/api")


# --- Contexto y errores ---------------------------------------------------------------------


@dataclass
class Contexto:
    parametros: config.Parametros
    bd: BaseDatos
    procesador: Procesador
    difusor: Difusor
    monitor: MonitorEnlace
    reloj: Callable[[], datetime]
    demo: bool
    datos_simulados: bool = False
    # La fuente de eventos (simulador o adaptador Meshtastic), para los paquetes descartados (D112).
    fuente: Any = None


def error(status: int, codigo: str, mensaje: str, **extra: Any) -> HTTPException:
    return HTTPException(status, detail={"codigo": codigo, "mensaje": mensaje, **extra})


def contexto(request: Request) -> Contexto:
    ctx: Contexto | None = getattr(request.app.state, "api", None)
    if ctx is None:
        raise error(503, "sin_servidor", "el servidor no tiene base de datos abierta")
    return ctx


def exigir_perfil(x_perfil: str | None) -> Perfil:
    """Cabecera X-Perfil: obligatoria en toda acción que cambia datos (SIS-CON-09, SW-ASG-04)."""
    if not x_perfil:
        raise error(400, "sin_perfil", "falta la cabecera X-Perfil (ci, ayudante_general u operador_rf)")
    try:
        return Perfil(x_perfil.strip())
    except ValueError:
        raise error(400, "perfil_desconocido", f"perfil desconocido: {x_perfil!r}") from None


XPerfil = Annotated[str | None, Header(alias="X-Perfil")]


async def accion[T](ctx: Contexto, fn: Callable[[aiosqlite.Connection, datetime], Awaitable[T]]) -> T:
    """Ejecuta una acción en una transacción con la hora del servidor y publica el cambio."""
    ts = ctx.reloj()
    async with ctx.bd.escribir() as tx:
        r = await fn(tx, ts)
    await ctx.procesador.refrescar()
    return r


async def _incidente_abierto(c: aiosqlite.Connection) -> int:
    inc = await incidentes.abierto(c)
    if inc is None:
        raise error(409, "sin_incidente", "no hay un incidente abierto")
    return inc.id


async def _cuadrilla_del_incidente(c: aiosqlite.Connection, cuadrilla_id: int) -> int:
    """La cuadrilla debe ser vigente y del incidente abierto. Devuelve el id del incidente."""
    inc = await _incidente_abierto(c)
    cu = await cuadrillas.obtener(c, cuadrilla_id)
    if cu is None or cu.incidente_id != inc or cu.disuelta is not None:
        raise error(404, "cuadrilla_desconocida", f"no hay una cuadrilla vigente {cuadrilla_id} en el incidente abierto")
    return inc


async def _exigir_asignados(c: aiosqlite.Connection, incidente_id: int, bomberos: list[int]) -> None:
    """Solo se arman cuadrillas con bomberos enlazados en el incidente abierto."""
    if not bomberos:
        return
    filas = await c.execute_fetchall(
        "SELECT DISTINCT bombero_id FROM asignacion WHERE incidente_id = ? AND hasta IS NULL", (incidente_id,)
    )
    enlazados = {f[0] for f in filas}
    faltan = [b for b in bomberos if b not in enlazados]
    if faltan:
        raise error(409, "bombero_sin_enlace", f"bomberos sin enlace en el incidente abierto: {faltan}")


def instalar_errores(app: FastAPI) -> None:
    @app.exception_handler(incidentes.MaydayAbierto)
    async def _mayday_abierto(request: Request, e: incidentes.MaydayAbierto) -> JSONResponse:
        detalle = {"codigo": "mayday_abierto", "mensaje": str(e), "alarmas": e.alarma_ids}
        return JSONResponse(status_code=409, content={"detail": detalle})

    @app.exception_handler(ErrorDatos)
    async def _error_datos(request: Request, e: ErrorDatos) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": {"codigo": "conflicto", "mensaje": str(e)}})


# --- Lectura y tiempo real ------------------------------------------------------------------


@router.get("/estado")
def estado(request: Request) -> dict[str, Any]:
    """Foto completa (entidades) con su seq (B4)."""
    ctx = contexto(request)
    foto = ctx.procesador.foto
    cu = foto.cuerpo
    return {
        **ctx.difusor.foto(),
        "demo": ctx.demo,
        "datos_simulados": ctx.demo or ctx.datos_simulados,
        "parametros": parametros_interfaz(ctx.parametros),
        "pantallas_secundarias": ctx.difusor.pantallas_secundarias,
        "cuerpo": (
            None
            if cu is None
            else {
                "nombre": cu.nombre,
                "sigla": cu.sigla,
                "comuna": cu.comuna,
                "region": cu.region,
                "color_institucional": cu.color_institucional,
                "zona_utm": cu.zona_utm,
            }
        ),
        "companias": [
            {
                "id": c.id,
                "codigo": c.codigo_efectivo,
                "nombre": c.nombre,
                "nombre_corto": c.nombre_corto,
                "color_hex": c.color_hex,
                "rango_inicio": c.rango_inicio if c.tiene_rango else None,
                "rango_fin": c.rango_fin if c.tiene_rango else None,
            }
            for c in foto.companias
        ],
        "oficialidad": [
            {
                "id": o.id,
                "cargo": o.cargo,
                "ambito": o.ambito,
                "tipo": o.tipo,
                "orden_mando": o.orden_mando,
                "patron_clave_radial": o.patron_clave_radial,
            }
            for o in foto.oficialidad
        ],
        "especialidades": [
            {
                "id": e.id,
                "nombre": e.nombre,
                "abreviatura": e.abreviatura,
                "mostrar_en_filtro": e.mostrar_en_filtro,
            }
            for e in foto.especialidades
        ],
    }


def _salud(ctx: Contexto) -> dict[str, Any]:
    ahora = ctx.reloj()
    m = ctx.monitor
    m.actualizar(ahora)

    def edad(desde: datetime | None) -> float | None:
        return None if desde is None else round(max(0.0, (ahora - desde).total_seconds()), 1)

    ultimo = ctx.procesador.ultimo_paquete
    return {
        "ahora": hora(ahora),
        "fuente": m.fuente,
        "conectado": bool(m.conectado),
        "desde": hora(m.desde),
        "segundos_sin_enlace": None if m.conectado else edad(m.desde),
        "ultimo_paquete": hora(ultimo),
        "segundos_desde_ultimo_paquete": edad(ultimo),
        # D104: si el procesador no da vueltas limpias, la interfaz muestra "contabilidad detenida".
        "procesador": ctx.procesador.estado_salud(),
        # D112: paquetes del puerto 300 que no se pudieron decodificar (incluye maydays dañados).
        "paquetes_descartados": getattr(ctx.fuente, "paquetes_descartados", 0),
    }


@router.get("/salud")
def salud(request: Request) -> dict[str, Any]:
    """Enlace gateway–servidor (SIS-INT-03), estado del procesador (D104) y paquetes descartados (D112)."""
    ctx = contexto(request)
    return {
        **_salud(ctx),
        "seq": ctx.difusor.seq,
        "clientes_sse": ctx.difusor.clientes,
        "pantallas_secundarias": ctx.difusor.pantallas_secundarias,
    }


@router.get("/eventos")
def eventos(
    request: Request,
    desde: str | None = None,
    pantalla: str = "principal",
    last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
) -> StreamingResponse:
    """SSE: cambios con `id: <instancia>:<seq>`; con Last-Event-ID (o `?desde=`) reenvía lo pendiente."""
    ctx = contexto(request)

    def pulso() -> dict[str, Any]:
        return {
            "seq": ctx.difusor.seq,
            "instancia": ctx.difusor.instancia,
            "salud": _salud(ctx),
            "pantallas_secundarias": ctx.difusor.pantallas_secundarias,
        }

    flujo = ctx.difusor.flujo(
        last_event_id or desde,
        pulso_s=ctx.parametros.servidor.pulso_sse_s,
        pulso=pulso,
        pantalla=pantalla,
    )
    gestor = getattr(request.app.state, "token_pm", None)
    if gestor is not None:
        flujo = _mientras_token_vigente(flujo, gestor, token_desde_request(request))
    return StreamingResponse(
        flujo,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


async def _mientras_token_vigente(flujo: AsyncIterator[str], gestor: Any, token: str | None) -> AsyncIterator[str]:
    """Corta el SSE cuando se rota el token con que se abrió (C-051): el pulso llega cada pocos
    segundos, así que el dispositivo desemparejado queda fuera en ese plazo."""
    async with contextlib.aclosing(flujo):  # type: ignore[type-var]
        async for texto in flujo:
            if not gestor.validar(token):
                return
            yield texto


@router.get("/bitacora")
async def ver_bitacora(request: Request, incidente_id: int | None = None) -> list[dict[str, Any]]:
    """Acciones con hora y perfil (D41). Por defecto, las del incidente abierto."""
    ctx = contexto(request)
    if incidente_id is None:
        incidente_id = await _incidente_abierto(ctx.bd.lector)
    elif await incidentes.obtener(ctx.bd.lector, incidente_id) is None:
        raise error(404, "incidente_desconocido", f"incidente desconocido: {incidente_id}")
    return [
        {"id": e.id, "incidente_id": e.incidente_id, "ts": hora(e.ts), "perfil": e.perfil, "tipo": e.tipo, "detalle": e.detalle}
        for e in await bitacora.listar(ctx.bd.lector, incidente_id)
    ]


def _hora_posicion(e: Evento) -> datetime | None:
    """Hora de una posición del recorrido, como la usa el motor: la recepción del paquete de posición
    o, en el mayday y la cancelación, la hora de su fix (E7, D67)."""
    if e.tipo == TipoEvento.POS.value:
        return e.ts_rx
    return hora_del_fix(EventoRadio.desde_evento(e))


@router.get("/rastros")
async def ver_rastros(request: Request) -> dict[str, Any]:
    """Recorrido de cada bombero durante T_rastro del incidente abierto (SIS-UBI-03).

    La ventana se cuenta hacia atrás desde la hora del servidor (`ahora`); con "todo", desde la
    apertura. Solo limita lo dibujado: el registro guarda todo el incidente (SIS-DAT-03). Después de
    esta foto, la interfaz agrega las posiciones nuevas que llegan por SSE en cada bombero. Cada
    punto: [hora, lat, lon], en orden de hora; la interfaz los proyecta (UTM al mostrar, D36)."""
    ctx = contexto(request)
    c = ctx.bd.lector
    incidente_id = await _incidente_abierto(c)
    inc = await incidentes.obtener(c, incidente_id)
    assert inc is not None
    ahora_ = ctx.reloj()
    ventana = config.segundos_t_rastro(inc.t_rastro)
    desde = None if ventana is None else ahora_ - timedelta(seconds=ventana)
    recorridos = await repo_eventos.recorridos(c, incidente_id, desde, _hora_posicion)
    return {
        "ahora": hora(ahora_),
        "t_rastro": inc.t_rastro,
        "desde": None if desde is None else hora(desde),
        "rastros": {str(b): [[hora(ts), lat, lon] for ts, lat, lon in puntos] for b, puntos in recorridos.items()},
    }


# --- Incidente ------------------------------------------------------------------------------


class AbrirIncidente(BaseModel):
    nombre: str
    tipo: TipoIncidente = TipoIncidente.FORESTAL
    modo_sombra: StrictBool  # A3: se fija al abrir y no cambia
    t_zona_min: int = Field(gt=0)  # tabla 4.1: lo fija el CI por incidente
    t_rastro: str | None = None  # por defecto, [incidente].t_rastro_defecto


class CambioIncidente(BaseModel):
    t_zona_min: int | None = Field(default=None, gt=0)
    t_rastro: str | None = None


def _validar_t_rastro(ctx: Contexto, t_rastro: str | None) -> None:
    opciones = ctx.parametros.incidente.t_rastro_opciones
    if t_rastro is not None and t_rastro not in opciones:
        raise error(422, "t_rastro_invalido", f"T_rastro debe ser una de {opciones}")


@router.post("/incidentes", status_code=201)
async def abrir_incidente(request: Request, cuerpo: AbrirIncidente, x_perfil: XPerfil = None) -> dict[str, Any]:
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    _validar_t_rastro(ctx, cuerpo.t_rastro)
    if await incidentes.abierto(ctx.bd.lector) is not None:
        raise error(409, "incidente_abierto", "ya hay un incidente abierto; ciérralo antes de abrir otro")
    inc = await accion(
        ctx,
        lambda tx, ts: incidentes.abrir(
            tx,
            nombre=cuerpo.nombre,
            tipo=cuerpo.tipo,
            modo_sombra=cuerpo.modo_sombra,
            t_zona_min=cuerpo.t_zona_min,
            t_rastro=cuerpo.t_rastro or ctx.parametros.incidente.t_rastro_defecto,
            ts=ts,
            perfil=perfil,
        ),
    )
    fuente = getattr(request.app.state, "fuente", None)
    anunciar = getattr(fuente, "anunciar_gateway", None)
    if callable(anunciar):
        anunciar()
    return {"id": inc, "seq": ctx.difusor.seq}


async def _exigir_incidente_abierto(c: aiosqlite.Connection, incidente_id: int) -> None:
    inc = await incidentes.obtener(c, incidente_id)
    if inc is None:
        raise error(404, "incidente_desconocido", f"incidente desconocido: {incidente_id}")
    if inc.fin is not None:
        raise error(409, "incidente_cerrado", f"el incidente {incidente_id} está cerrado")


@router.patch("/incidentes/{incidente_id}")
async def cambiar_incidente(
    request: Request, incidente_id: int, cuerpo: CambioIncidente, x_perfil: XPerfil = None
) -> dict[str, Any]:
    """Cambia T_zona o T_rastro durante el incidente (P5). El modo sombra no se cambia (A3)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    _validar_t_rastro(ctx, cuerpo.t_rastro)
    await _exigir_incidente_abierto(ctx.bd.lector, incidente_id)
    await accion(
        ctx,
        lambda tx, ts: incidentes.cambiar_parametros(
            tx, incidente_id, ts=ts, perfil=perfil, t_zona_min=cuerpo.t_zona_min, t_rastro=cuerpo.t_rastro
        ),
    )
    return {"seq": ctx.difusor.seq}


class CerrarIncidente(BaseModel):
    replegar: list[int] = []  # cuadrillas desplegadas que el operador confirmó replegar (D59)


def aviso_cuadrillas(ctx: Contexto, ids: list[int]) -> list[Entidad]:
    """Lo que el operador ve antes de confirmar (D59): hora de despliegue, integrantes, tarea y
    zona aproximada (centro de las últimas posiciones de sus integrantes, en UTM)."""
    foto = ctx.procesador.foto
    g = ctx.parametros.geo
    aviso = []
    for c in foto.cuadrillas:
        if c.cuadrilla.id not in ids:
            continue
        filas = [b for b in foto.bomberos if b.cuadrilla_id == c.cuadrilla.id]
        posiciones = [(b.nodo.posicion.lat, b.nodo.posicion.lon) for b in filas if b.nodo and b.nodo.posicion]
        centro = centroide(posiciones)
        zona = None
        if centro is not None:
            u = a_utm(centro[0], centro[1], g.zona_utm, g.hemisferio)
            zona = {"utm": {"zona": u.zona, "letra": u.letra, "este": u.este, "norte": u.norte}, "posiciones": len(posiciones)}
        aviso.append(
            {
                "id": c.cuadrilla.id,
                "nombre": c.cuadrilla.nombre,
                "tarea": c.tarea,
                "desplegada_desde": hora(c.desplegada_desde),
                "integrantes": [{"bombero_id": b.bombero_id, "nombre": b.nombre, "dispositivo_id": b.dispositivo_id} for b in filas],
                "zona_aproximada": zona,
            }
        )
    return aviso


@router.post("/incidentes/{incidente_id}/cerrar")
async def cerrar_incidente(
    request: Request,
    incidente_id: int,
    cuerpo: Annotated[CerrarIncidente | None, Body()] = None,
    x_perfil: XPerfil = None,
) -> dict[str, Any]:
    """Cierra el incidente. No con maydays sin cerrar (D49, A27). Si hay cuadrillas desplegadas,
    responde 409 `cuadrillas_desplegadas` con el aviso; al reenviar con `replegar` (sus ids), cada
    despliegue se cierra a la hora del cierre (D59). La exportación y la retención llegan en P7."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    await _exigir_incidente_abierto(ctx.bd.lector, incidente_id)
    pendientes = [a.id for a in await alarmas.abiertas(ctx.bd.lector)]
    if pendientes:
        raise error(
            409,
            "maydays_sin_cerrar",
            "no se puede cerrar el incidente con maydays sin cerrar; ciérralos con 'Emergencia superada' (D49)",
            alarmas=pendientes,
        )
    replegar = [] if cuerpo is None else cuerpo.replegar
    try:
        await accion(ctx, lambda tx, ts: incidentes.cerrar(tx, incidente_id, ts=ts, perfil=perfil, replegar=replegar))
    except CuadrillasDesplegadas as e:
        raise error(409, "cuadrillas_desplegadas", str(e), cuadrillas=aviso_cuadrillas(ctx, e.cuadrilla_ids)) from None
    return {"incidente_id": incidente_id, "seq": ctx.difusor.seq}


# --- Enlaces --------------------------------------------------------------------------------


class NuevoEnlace(BaseModel):
    dispositivo_id: str
    nombre: str  # texto libre, escrito en el momento (SW-ASG-02)
    rol: str | None = None
    # Confirmar que el equipo deja a su bombero actual (desenlace por error de enlace, D63).
    reasignar: StrictBool = False


class Desenlace(BaseModel):
    motivo: MotivoDesenlace  # obligatorio (D63)
    detalle: str | None = None
    confirmar: StrictBool = False  # tras el aviso de cuadrilla desplegada o sin reporte (D63)


class CambioEquipo(BaseModel):
    nuevo_dispositivo_id: str
    detalle: str | None = None  # por ejemplo, "batería agotada"


def avisos_enlace(ctx: Contexto, dispositivo_id: str) -> list[str]:
    """Antes del despliegue (SIS-CON-07, SW-INT-03): sin reporte, batería baja y la clave del
    gateway. Los mismos que trae cada bombero en la foto (entidades.avisos_enlace)."""
    fila = next((b for b in ctx.procesador.foto.bomberos if b.dispositivo_id == dispositivo_id), None)
    return [] if fila is None else entidades.avisos_enlace(fila)


def aviso_desenlace(ctx: Contexto, dispositivo_id: str) -> dict[str, Any] | None:
    """D63, opción B: si el bombero está en una cuadrilla desplegada o SIN REPORTE, lo que el
    operador ve antes de confirmar que sale de la lista. None si no hay nada que advertir."""
    fila = next((b for b in ctx.procesador.foto.bomberos if b.dispositivo_id == dispositivo_id), None)
    if fila is None:
        return None
    condiciones = []
    if fila.desplegado_desde is not None:
        condiciones.append("cuadrilla_desplegada")
    if Estado.SIN_REPORTE in fila.calculado.condiciones:
        condiciones.append("sin_reporte")
    if not condiciones:
        return None
    nodo = fila.nodo
    return {
        "condiciones": condiciones,
        "bombero_id": fila.bombero_id,
        "nombre": fila.nombre,
        "dispositivo_id": fila.dispositivo_id,
        "estado": fila.calculado.estado.value,
        "cuadrilla": fila.cuadrilla,
        "desplegado_desde": hora(fila.desplegado_desde),
        "ultimo_contacto": None if nodo is None else hora(nodo.ultimo_contacto),
        "posicion": None if nodo is None else Serializador(ctx.parametros).posicion(nodo.posicion),
    }


async def _exigir_sin_mayday(c: aiosqlite.Connection, dispositivo_id: str) -> None:
    abiertas = await incidentes.maydays_del_equipo(c, dispositivo_id)
    if abiertas:
        raise incidentes.MaydayAbierto(dispositivo_id, abiertas)


@router.post("/enlaces", status_code=201)
async def enlazar(request: Request, cuerpo: NuevoEnlace, x_perfil: XPerfil = None) -> dict[str, Any]:
    """Enlaza un wearable con un bombero (nombre libre) en el incidente abierto y avisa si la batería
    está baja, si no reporta o si le falta la clave del gateway (no impide el enlace, D32).

    Si el equipo ya es de otro bombero, responde 409 `equipo_asignado` con el aviso sobre esa
    persona; con `reasignar` la desenlaza por error de enlace (D63) y enlaza a la nueva. Nunca con un
    mayday abierto de ese equipo."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)

    async def enlazar_tx(tx: aiosqlite.Connection, ts: datetime) -> tuple[str, int, int]:
        # Las verificaciones van dentro de la transacción: dos enlaces simultáneos del mismo equipo
        # no pueden saltarse la confirmación de `reasignar`.
        inc = await _incidente_abierto(tx)
        d = await personal.obtener_dispositivo(tx, cuerpo.dispositivo_id)
        if d is None:
            raise error(404, "equipo_desconocido", f"equipo desconocido: {cuerpo.dispositivo_id!r}")
        if d.tipo != TipoDispositivo.WEARABLE:
            raise error(409, "no_es_wearable", f"{d.id} es un {d.tipo}: solo se enlazan wearables a un bombero")
        previa = await incidentes.asignacion_abierta(tx, inc, d.id)
        if previa is not None:
            await _exigir_sin_mayday(tx, d.id)
            if not cuerpo.reasignar:
                b = await personal.obtener_bombero(tx, previa.bombero_id)
                raise error(
                    409,
                    "equipo_asignado",
                    f"{d.id} está enlazado con {b.nombre if b else previa.bombero_id}: confirma con reasignar",
                    bombero_id=previa.bombero_id,
                    aviso=aviso_desenlace(ctx, d.id),
                )
            await incidentes.desenlazar(tx, inc, d.id, motivo=MotivoDesenlace.ERROR_DE_ENLACE, ts=ts, perfil=perfil,
                                        detalle=f"reasignado a {cuerpo.nombre.strip()}")
        bombero = await personal.crear_bombero(tx, cuerpo.nombre, cuerpo.rol)
        asignacion = await incidentes.asignar(
            tx, incidente_id=inc, bombero_id=bombero, dispositivo_id=d.id, ts=ts, perfil=perfil
        )
        return d.id, bombero, asignacion

    dispositivo_id, bombero_id, asignacion_id = await accion(ctx, enlazar_tx)
    return {
        "bombero_id": bombero_id,
        "asignacion_id": asignacion_id,
        "avisos": avisos_enlace(ctx, dispositivo_id),
        "seq": ctx.difusor.seq,
    }


async def _enlace_abierto(c: aiosqlite.Connection, dispositivo_id: str) -> int:
    inc = await _incidente_abierto(c)
    if await incidentes.asignacion_abierta(c, inc, dispositivo_id) is None:
        raise error(404, "sin_enlace", f"{dispositivo_id} no está enlazado en el incidente abierto")
    return inc


@router.post("/enlaces/{dispositivo_id}/desenlazar")
async def desenlazar(request: Request, dispositivo_id: str, cuerpo: Desenlace, x_perfil: XPerfil = None) -> dict[str, Any]:
    """El bombero sale de la lista y de su cuadrilla (D63). Motivo obligatorio. Con un mayday sin
    cerrar de ese equipo, 409 `mayday_abierto`: primero se cierra con "Emergencia superada". Si está
    en una cuadrilla desplegada o SIN REPORTE, 409 `confirmar_desenlace` con el aviso; al reenviar
    con `confirmar`, se desenlaza."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    inc = await _enlace_abierto(ctx.bd.lector, dispositivo_id)
    await _exigir_sin_mayday(ctx.bd.lector, dispositivo_id)
    aviso = aviso_desenlace(ctx, dispositivo_id)
    if aviso is not None and not cuerpo.confirmar:
        raise error(
            409,
            "confirmar_desenlace",
            f"{aviso['nombre']} sale de la lista y de su cuadrilla: confirma que ya no está en la zona",
            aviso=aviso,
        )
    bombero_id, cuadrilla_id = await accion(
        ctx,
        lambda tx, ts: incidentes.desenlazar(
            tx, inc, dispositivo_id, motivo=cuerpo.motivo, detalle=cuerpo.detalle, ts=ts, perfil=perfil
        ),
    )
    return {"bombero_id": bombero_id, "cuadrilla_id": cuadrilla_id, "seq": ctx.difusor.seq}


@router.post("/enlaces/{dispositivo_id}/cambiar")
async def cambiar_equipo(request: Request, dispositivo_id: str, cuerpo: CambioEquipo, x_perfil: XPerfil = None) -> dict[str, Any]:
    """El mismo bombero sigue con otro wearable (D63): conserva su cuadrilla, su rol de líder y su
    tiempo desplegado. Con un mayday sin cerrar del equipo actual, 409 `mayday_abierto`."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    inc = await _enlace_abierto(ctx.bd.lector, dispositivo_id)
    if await personal.obtener_dispositivo(ctx.bd.lector, cuerpo.nuevo_dispositivo_id) is None:
        raise error(404, "equipo_desconocido", f"equipo desconocido: {cuerpo.nuevo_dispositivo_id!r}")
    await accion(
        ctx,
        lambda tx, ts: incidentes.cambiar_equipo(
            tx, inc, dispositivo_id, cuerpo.nuevo_dispositivo_id, ts=ts, perfil=perfil, detalle=cuerpo.detalle
        ),
    )
    return {"avisos": avisos_enlace(ctx, cuerpo.nuevo_dispositivo_id), "seq": ctx.difusor.seq}


# --- Cuadrillas -----------------------------------------------------------------------------


class NuevaCuadrilla(BaseModel):
    nombre: str | None = None
    miembros: list[int] = []
    dispositivo_ids: list[str] = []
    lider_bombero_id: int | None = None
    auto_lider: StrictBool = False
    tarea: str | None = None
    unidad_sci: str | None = None
    sin_nominar: int = 0  # D93: conteo rápido +N sin nominar
    # Armar y desplegar en la misma transacción (nodo sin enlazar, SW-ASG-05: "Enlazar y desplegar").
    desplegar: StrictBool = False


class CambioCuadrilla(BaseModel):
    nombre: str | None = None
    agregar: list[int] = []
    agregar_dispositivos: list[str] = []
    retirar: list[int] = []
    lider_bombero_id: int | None = None  # presente y null: quita el líder
    tarea: str | None = None
    sin_nominar: int | None = None  # D93: ajuste de conteo +N sin nominar


class OrdenCuadrillas(BaseModel):
    cuadrillas: list[int]


class Disolucion(BaseModel):
    confirmar: StrictBool = False  # tras el aviso de cuadrilla desplegada (D59)


def aviso_minimo(aviso: BajoMinimo | None) -> dict[str, int] | None:
    """D80: menos de N_mín_cuadrilla integrantes. Se informa; no bloquea."""
    return None if aviso is None else {"integrantes": aviso.integrantes, "minimo": aviso.minimo}


@router.post("/cuadrillas", status_code=201)
async def crear_cuadrilla(
    request: Request,
    cuerpo: Annotated[NuevaCuadrilla | None, Body()] = None,
    x_perfil: XPerfil = None,
) -> dict[str, Any]:
    """Arma una cuadrilla (SW-ASG-01). Permite creación inline sin payload obligatorio (genera
    nombre correlativo 'Cuadrilla N' y líder automático si corresponde)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    datos = NuevaCuadrilla() if cuerpo is None else cuerpo
    inc = await _incidente_abierto(ctx.bd.lector)
    await _exigir_asignados(ctx.bd.lector, inc, [*datos.miembros, *filter(None, [datos.lider_bombero_id])])
    n_min = ctx.parametros.incidente.n_min_cuadrilla

    async def crear_tx(tx: aiosqlite.Connection, ts: datetime) -> tuple[int, BajoMinimo | None]:
        miembros_ids = list(datos.miembros)
        for disp_id in dict.fromkeys(datos.dispositivo_ids):
            d = await personal.obtener_dispositivo(tx, disp_id)
            if d is None:
                raise error(404, "equipo_desconocido", f"equipo desconocido: {disp_id!r}")
            asg = await padron.asegurar_operativo(
                tx, incidente_id=inc, dispositivo_id=disp_id, ts=ts, perfil=perfil, forzar=True
            )
            assert asg is not None
            miembros_ids.append(asg.bombero_id)

        miembros_unicos = list(dict.fromkeys(miembros_ids))
        nombre_final = (
            datos.nombre.strip()
            if datos.nombre is not None and datos.nombre.strip()
            else await cuadrillas.siguiente_nombre(tx, inc)
        )

        lider_final = datos.lider_bombero_id
        if lider_final is None and miembros_unicos and (datos.auto_lider or datos.nombre is None):
            # Elegir automáticamente al oficial de mayor precedencia (orden_mando más bajo) o primer miembro.
            lista_of = await padron.oficialidad(tx)
            comps_map = {c.id: c for c in await padron.companias(tx)}
            mejor_id = miembros_unicos[0]
            mejor_orden = 999
            for bid in miembros_unicos:
                b = await personal.obtener_bombero(tx, bid)
                cia_obj = comps_map.get(b.compania_id) if (b is not None and b.compania_id is not None) else None
                orden_m, _, _ = padron.info_mando_detalle(
                    None if b is None else b.rango,
                    None if b is None else b.compania_id,
                    clave_radial=None if b is None else b.clave_radial,
                    lista_oficialidad=lista_of,
                    compania_codigo=None if cia_obj is None else cia_obj.codigo_efectivo,
                )
                if orden_m < mejor_orden:
                    mejor_orden = orden_m
                    mejor_id = bid
            lider_final = mejor_id

        cuadrilla_id = await cuadrillas.crear(
            tx,
            incidente_id=inc,
            nombre=nombre_final,
            miembros=miembros_unicos,
            lider_bombero_id=lider_final,
            tarea=datos.tarea,
            unidad_sci=datos.unidad_sci,
            sin_nominar=datos.sin_nominar,
            ts=ts,
            perfil=perfil,
        )
        if datos.desplegar:
            _, aviso = await cuadrillas.desplegar(tx, cuadrilla_id, ts=ts, perfil=perfil, n_min=n_min)
            return cuadrilla_id, aviso
        n = len(miembros_unicos) + datos.sin_nominar
        return cuadrilla_id, BajoMinimo(n, n_min) if n < n_min else None

    cuadrilla_id, aviso = await accion(ctx, crear_tx)
    return {"id": cuadrilla_id, "aviso_minimo": aviso_minimo(aviso), "seq": ctx.difusor.seq}


# PUT /cuadrillas/orden va antes de las rutas con {cuadrilla_id} para que "orden" no se lea como id.
@router.put("/cuadrillas/orden")
async def ordenar_cuadrillas(request: Request, cuerpo: OrdenCuadrillas, x_perfil: XPerfil = None) -> dict[str, Any]:
    """El CI fija el orden de la lista (D57): todas las cuadrillas vigentes, cada una una vez."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    inc = await _incidente_abierto(ctx.bd.lector)
    await accion(ctx, lambda tx, ts: cuadrillas.reordenar(tx, inc, cuerpo.cuadrillas, ts=ts, perfil=perfil))
    return {"seq": ctx.difusor.seq}


@router.patch("/cuadrillas/{cuadrilla_id}")
async def cambiar_cuadrilla(
    request: Request, cuadrilla_id: int, cuerpo: CambioCuadrilla, x_perfil: XPerfil = None
) -> dict[str, Any]:
    """Integrantes, nombre, líder y tarea, en una sola transacción y conservando el historial (SW-ASG-03, 04)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    inc = await _cuadrilla_del_incidente(ctx.bd.lector, cuadrilla_id)
    await _exigir_asignados(ctx.bd.lector, inc, cuerpo.agregar)
    cambia_lider = "lider_bombero_id" in cuerpo.model_fields_set

    async def cambiar(tx: aiosqlite.Connection, ts: datetime) -> None:
        if cuerpo.nombre is not None:
            await cuadrillas.renombrar(tx, cuadrilla_id, cuerpo.nombre, ts=ts, perfil=perfil)
        for disp_id in dict.fromkeys(cuerpo.agregar_dispositivos):
            d = await personal.obtener_dispositivo(tx, disp_id)
            if d is None:
                raise error(404, "equipo_desconocido", f"equipo desconocido: {disp_id!r}")
            asg = await padron.asegurar_operativo(
                tx, incidente_id=inc, dispositivo_id=disp_id, ts=ts, perfil=perfil, forzar=True
            )
            assert asg is not None
            await cuadrillas.agregar_miembro(tx, cuadrilla_id, asg.bombero_id, ts=ts, perfil=perfil)
        for b in dict.fromkeys(cuerpo.agregar):
            await cuadrillas.agregar_miembro(tx, cuadrilla_id, b, ts=ts, perfil=perfil)
        for b in dict.fromkeys(cuerpo.retirar):
            await cuadrillas.retirar_miembro(tx, cuadrilla_id, b, ts=ts, perfil=perfil)
        if cambia_lider:
            await cuadrillas.cambiar_lider(tx, cuadrilla_id, cuerpo.lider_bombero_id, ts=ts, perfil=perfil)
        if cuerpo.tarea is not None:
            await cuadrillas.cambiar_tarea(tx, cuadrilla_id, cuerpo.tarea, ts=ts, perfil=perfil)
        if cuerpo.sin_nominar is not None:
            await cuadrillas.cambiar_sin_nominar(tx, cuadrilla_id, cuerpo.sin_nominar, ts=ts, perfil=perfil)

    await accion(ctx, cambiar)
    return {"seq": ctx.difusor.seq}


@router.post("/cuadrillas/{cuadrilla_id}/desplegar")
async def desplegar(request: Request, cuadrilla_id: int, x_perfil: XPerfil = None) -> dict[str, Any]:
    """Inicio del tiempo desplegado de la cuadrilla y de sus integrantes (D56); parte de cero (D58).
    Bajo N_mín_cuadrilla se despliega igual: el aviso vuelve en `aviso_minimo` y queda en la bitácora
    junto con el despliegue (D80)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    await _cuadrilla_del_incidente(ctx.bd.lector, cuadrilla_id)
    n_min = ctx.parametros.incidente.n_min_cuadrilla
    despliegue_id, aviso = await accion(
        ctx, lambda tx, ts: cuadrillas.desplegar(tx, cuadrilla_id, ts=ts, perfil=perfil, n_min=n_min)
    )
    return {"despliegue_id": despliegue_id, "aviso_minimo": aviso_minimo(aviso), "seq": ctx.difusor.seq}


@router.post("/cuadrillas/{cuadrilla_id}/replegar")
async def replegar(request: Request, cuadrilla_id: int, x_perfil: XPerfil = None) -> dict[str, Any]:
    """Fin del despliegue en curso (D56); queda en el registro de despliegues (D58)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    await _cuadrilla_del_incidente(ctx.bd.lector, cuadrilla_id)
    await accion(ctx, lambda tx, ts: cuadrillas.replegar(tx, cuadrilla_id, ts=ts, perfil=perfil))
    return {"seq": ctx.difusor.seq}


@router.post("/cuadrillas/{cuadrilla_id}/disolver")
async def disolver(
    request: Request,
    cuadrilla_id: int,
    cuerpo: Annotated[Disolucion | None, Body()] = None,
    x_perfil: XPerfil = None,
) -> dict[str, Any]:
    """Disuelve la cuadrilla (agregada en P5): sus integrantes quedan sin cuadrilla, en el PM. Si está
    desplegada, 409 `cuadrillas_desplegadas` con el aviso de D59; al reenviar con `confirmar`, se
    repliega a esta hora y se disuelve."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    await _cuadrilla_del_incidente(ctx.bd.lector, cuadrilla_id)
    confirmar = cuerpo is not None and cuerpo.confirmar
    try:
        await accion(ctx, lambda tx, ts: cuadrillas.disolver(tx, cuadrilla_id, ts=ts, perfil=perfil, replegar=confirmar))
    except CuadrillasDesplegadas as e:
        raise error(409, "cuadrillas_desplegadas", str(e), cuadrillas=aviso_cuadrillas(ctx, e.cuadrilla_ids)) from None
    return {"seq": ctx.difusor.seq}


# --- Alarmas (D31) --------------------------------------------------------------------------


class CierreAlarma(BaseModel):
    confirmado_por: ConfirmadoPor
    confirmado_texto: str | None = None


async def _exigir_alarma(c: aiosqlite.Connection, alarma_id: int) -> None:
    a = await alarmas.obtener(c, alarma_id)
    if a is None:
        raise error(404, "alarma_desconocida", f"alarma desconocida: {alarma_id}")
    if a.ts_cierre is not None:
        raise error(409, "alarma_cerrada", f"la alarma {alarma_id} ya está cerrada")


@router.post("/alarmas/{alarma_id}/reconocer")
async def reconocer(request: Request, alarma_id: int, x_perfil: XPerfil = None) -> dict[str, Any]:
    """Registra hora y perfil (SIS-CON-09). No cierra la alarma (SIS-CON-11)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    await _exigir_alarma(ctx.bd.lector, alarma_id)
    nueva = await accion(ctx, lambda tx, ts: alarmas.reconocer(tx, alarma_id, ts=ts, perfil=perfil))
    return {"reconocida": nueva, "seq": ctx.difusor.seq}


@router.post("/alarmas/{alarma_id}/cerrar")
async def cerrar_alarma(request: Request, alarma_id: int, cuerpo: CierreAlarma, x_perfil: XPerfil = None) -> dict[str, Any]:
    """"Emergencia superada" (SIS-CON-11): solo con "Confirmado por"; "otro" exige texto."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    if cuerpo.confirmado_por is ConfirmadoPor.OTRO and not (cuerpo.confirmado_texto or "").strip():
        raise error(422, "confirmado_texto_requerido", "'Confirmado por: otro' exige un texto")
    await _exigir_alarma(ctx.bd.lector, alarma_id)
    await accion(
        ctx,
        lambda tx, ts: alarmas.cerrar(
            tx,
            alarma_id,
            confirmado_por=cuerpo.confirmado_por,
            confirmado_texto=cuerpo.confirmado_texto,
            ts=ts,
            perfil=perfil,
        ),
    )
    return {"seq": ctx.difusor.seq}


# --- Nodo no identificado (D47) -------------------------------------------------------------


class MarcaAjeno(BaseModel):
    ajeno: StrictBool  # true marca, false deshace (D77)


class Identificacion(BaseModel):
    dispositivo_id: str  # etiqueta impresa: un equipo registrado o uno nuevo
    tipo: TipoDispositivo | None = None  # solo para un equipo nuevo
    hw_version: str | None = None


def leer_node_id(texto: str) -> int:
    """Acepta el formato de Meshtastic (!0badcafe) o el número decimal."""
    try:
        valor = int(texto[1:], 16) if texto.startswith("!") else int(texto)
    except ValueError:
        raise error(422, "node_id_invalido", f"node_id inválido: {texto!r}") from None
    if not 0 <= valor <= 0xFFFF_FFFF:
        raise error(422, "node_id_invalido", f"node_id fuera de rango: {texto!r}")
    return valor


@router.post("/nodos/{node_id}/identificar")
async def identificar(request: Request, node_id: str, cuerpo: Identificacion, x_perfil: XPerfil = None) -> dict[str, Any]:
    """"Identificar nodo" (D47): un equipo registrado cuyo node_id cambió, o un equipo nuevo."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    nid = leer_node_id(node_id)
    if nid not in ctx.procesador.nodos:
        raise error(404, "nodo_desconocido", f"no llegó ningún paquete de {node_id}")
    await accion(
        ctx,
        lambda tx, ts: personal.identificar_nodo(
            tx, nid, cuerpo.dispositivo_id, ts=ts, perfil=perfil, tipo=cuerpo.tipo, hw_version=cuerpo.hw_version
        ),
    )
    return {"seq": ctx.difusor.seq}


@router.post("/nodos/{node_id}/ajeno")
async def marcar_ajeno(request: Request, node_id: str, cuerpo: MarcaAjeno, x_perfil: XPerfil = None) -> dict[str, Any]:
    """Marca o desmarca un nodo no identificado como "ajeno" (D77; agregada en P5). Pasa a una sección
    plegada de la interfaz, pero sus maydays nunca se ocultan. Queda en la bitácora con hora y perfil
    y vale hasta que alguien la deshaga."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    nid = leer_node_id(node_id)
    if nid not in ctx.procesador.nodos:
        raise error(404, "nodo_desconocido", f"no llegó ningún paquete de {node_id}")
    cambio = await accion(ctx, lambda tx, ts: personal.marcar_ajeno(tx, nid, cuerpo.ajeno, ts=ts, perfil=perfil))
    return {"cambio": cambio, "seq": ctx.difusor.seq}


# --- Clima (A15) y posiciones del PM y de infraestructura (D46, D76, D86) ------------------


class NuevoClima(BaseModel):
    temp_c: float | None = None
    humedad_pct: float | None = Field(default=None, ge=0, le=100)
    viento_kmh: float | None = Field(default=None, ge=0)
    viento_dir: str | None = None
    observacion: str | None = None
    ts_lectura: datetime | None = None
    fuente: str = "manual"


class PosicionManual(BaseModel):
    modo: Literal["manual", "gateway", "gnss"] = "manual"
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    este: float | None = None
    norte: float | None = None
    zona: int | None = Field(default=None, ge=1, le=60)
    hemisferio: Literal["N", "S"] | None = None
    alt_m: float | None = None


def _resolver_latlon(cuerpo: PosicionManual, ctx: Contexto) -> tuple[float, float]:
    if cuerpo.lat is not None and cuerpo.lon is not None:
        return cuerpo.lat, cuerpo.lon
    if cuerpo.este is not None and cuerpo.norte is not None:
        zona = cuerpo.zona or ctx.parametros.geo.zona_utm
        hem = cuerpo.hemisferio or ctx.parametros.geo.hemisferio
        try:
            lat, lon = _utm.to_latlon(cuerpo.este, cuerpo.norte, zona, northern=(hem == "N"))
        except Exception as e:
            raise error(422, "utm_invalida", f"coordenadas UTM inválidas: {e}") from None
        return round(float(lat), 7), round(float(lon), 7)
    raise error(422, "coordenadas_requeridas", "indica lat/lon o coordenadas UTM (este y norte)")


@router.put("/clima")
async def actualizar_clima(request: Request, cuerpo: NuevoClima, x_perfil: XPerfil = None) -> dict[str, Any]:
    """Registra condiciones meteorológicas manuales con hora de lectura y perfil (A15, SW-UI-11)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    if (
        cuerpo.temp_c is None
        and cuerpo.humedad_pct is None
        and cuerpo.viento_kmh is None
        and not (cuerpo.viento_dir or "").strip()
        and not (cuerpo.observacion or "").strip()
    ):
        raise error(422, "clima_vacio", "indica al menos una variable meteorológica")
    lectura = LecturaClima(
        temp_c=cuerpo.temp_c,
        humedad_pct=cuerpo.humedad_pct,
        viento_kmh=cuerpo.viento_kmh,
        viento_dir=cuerpo.viento_dir,
        observacion=cuerpo.observacion,
        fuente=cuerpo.fuente,
        ts_lectura=cuerpo.ts_lectura,
    )

    async def guardar_tx(tx: aiosqlite.Connection, ts: datetime) -> int:
        inc = await incidentes.abierto(tx)
        return await clima.registrar(tx, incidente_id=None if inc is None else inc.id, lectura=lectura, ts=ts, perfil=perfil)

    clima_id = await accion(ctx, guardar_tx)
    return {"id": clima_id, "seq": ctx.difusor.seq}


@router.put("/pm")
async def actualizar_pm(request: Request, cuerpo: PosicionManual, x_perfil: XPerfil = None) -> dict[str, Any]:
    """Fija la posición manual del PM o vuelve a seguir el GNSS del gateway (D76, D86)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    if cuerpo.modo == "gnss":
        modo = "gateway"
        lat = lon = None
    elif cuerpo.modo == "gateway":
        modo = "gateway"
        lat = lon = None
    else:
        modo = "manual"
        lat, lon = _resolver_latlon(cuerpo, ctx)

    async def guardar_tx(tx: aiosqlite.Connection, ts: datetime) -> int:
        inc = await incidentes.abierto(tx)
        return await posiciones.fijar_pm(
            tx,
            incidente_id=None if inc is None else inc.id,
            modo=modo,
            lat=lat,
            lon=lon,
            alt_m=cuerpo.alt_m,
            ts=ts,
            perfil=perfil,
        )

    pm_id = await accion(ctx, guardar_tx)
    return {"id": pm_id, "modo": modo, "seq": ctx.difusor.seq}


@router.put("/infra/{dispositivo_id}/posicion")
async def actualizar_infra(
    request: Request, dispositivo_id: str, cuerpo: PosicionManual, x_perfil: XPerfil = None
) -> dict[str, Any]:
    """Fija la posición manual de un repetidor (o vuelve a su GNSS, D46)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    d = await personal.obtener_dispositivo(ctx.bd.lector, dispositivo_id)
    if d is None:
        raise error(404, "equipo_desconocido", f"equipo desconocido: {dispositivo_id!r}")
    if d.tipo not in (TipoDispositivo.REPETIDOR, TipoDispositivo.GATEWAY):
        raise error(409, "no_es_infraestructura", f"{dispositivo_id} es {d.tipo}: solo infraestructura admite posición manual")
    if cuerpo.modo in ("gnss", "gateway"):
        modo = "gnss"
        lat = lon = None
    else:
        modo = "manual"
        lat, lon = _resolver_latlon(cuerpo, ctx)

    async def guardar_tx(tx: aiosqlite.Connection, ts: datetime) -> int:
        inc = await incidentes.abierto(tx)
        return await posiciones.fijar_infra(
            tx,
            dispositivo_id,
            incidente_id=None if inc is None else inc.id,
            modo=modo,
            lat=lat,
            lon=lon,
            alt_m=cuerpo.alt_m,
            ts=ts,
            perfil=perfil,
        )

    pos_id = await accion(ctx, guardar_tx)
    return {"id": pos_id, "modo": modo, "seq": ctx.difusor.seq}


# --- Exportación CSV (A12, A13, D58, D64) y reproducción (A21, SW-DAT-04) -------------------


_EXPORTADORES = {
    "sci211": ("SCI_211_Control_Recursos.csv", exportar_sci211),
    "sci204": ("SCI_204_Asignaciones_Tacticas.csv", exportar_sci204),
    "registro": ("LoRa_Beacon_Registro_Completo.csv", exportar_registro),
    "despliegues": ("LoRa_Beacon_Despliegues.csv", exportar_despliegues),
}


@router.get("/export/{formato}.csv")
async def exportar_csv(request: Request, formato: str, incidente_id: int | None = None) -> Response:
    """Exporta SCI 211, SCI 204, registro completo o registro de despliegues en CSV (UTF-8 con BOM)."""
    ctx = contexto(request)
    if formato not in _EXPORTADORES:
        raise error(404, "formato_desconocido", f"exportación desconocida: {formato!r}")
    inc = await resolver_incidente(ctx.bd.lector, incidente_id)
    if inc is None:
        raise error(404, "sin_incidente", "no hay ningún incidente para exportar")
    nombre, fn = _EXPORTADORES[formato]
    contenido = await fn(ctx.bd.lector, inc, ctx.parametros)
    return Response(
        content=contenido,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"', "Cache-Control": "no-store"},
    )


@router.get("/incidentes/{incidente_id}/resumen")
async def resumen_incidente(request: Request, incidente_id: int) -> dict[str, Any]:
    """Vista previa de SCI 211 y SCI 204 para la pantalla de cierre."""
    ctx = contexto(request)
    inc = await incidentes.obtener(ctx.bd.lector, incidente_id)
    if inc is None:
        raise error(404, "incidente_desconocido", f"incidente desconocido: {incidente_id}")
    return {
        "incidente": {
            "id": inc.id,
            "nombre": inc.nombre,
            "tipo": inc.tipo,
            "inicio": hora(inc.inicio),
            "fin": hora(inc.fin),
            "modo_sombra": inc.modo_sombra,
        },
        "sci211": await datos_sci211(ctx.bd.lector, inc, ctx.parametros),
        "sci204": await datos_sci204(ctx.bd.lector, inc),
    }


@router.get("/incidentes/{incidente_id}/reproduccion")
async def reproduccion_incidente(request: Request, incidente_id: int) -> dict[str, Any]:
    """Línea de tiempo real desde `evento.ts_rx` para reproducir el incidente sobre el mapa (A21)."""
    ctx = contexto(request)
    inc = await incidentes.obtener(ctx.bd.lector, incidente_id)
    if inc is None:
        raise error(404, "incidente_desconocido", f"incidente desconocido: {incidente_id}")
    return await construir_reproduccion(ctx.bd.lector, inc, ctx.parametros)


# --- Padrón CBP Peñaflor y Caracterización de Nodos -----------------------------------------


class ImportarPadron(BaseModel):
    csv: str | None = None  # si es None, re-sincroniza desde config/padron_cbp.csv


class CaracterizarNodo(BaseModel):
    numero_servicio: int | None = None
    nombre: str | None = None
    compania_id: int | None = None
    rango: str | None = None
    clave_radial: str | None = None
    especialidades: list[str] | None = None


class NuevoNominal(BaseModel):
    numero_servicio: int | None = None
    nombre: str | None = None
    compania_id: int | None = None
    rango: str | None = None
    clave_radial: str | None = None
    especialidades: list[str] | None = None
    cuadrilla_id: int | None = None


class PromoverNominal(BaseModel):
    dispositivo_id: str


class RetirarPersonal(BaseModel):
    motivo: MotivoDesenlace = MotivoDesenlace.SALE_DEL_INCIDENTE
    detalle: str | None = None


class ResolverReinicio(BaseModel):
    accion: Literal["restaurar", "ignorar"]


class ResolverConflicto(BaseModel):
    accion: Literal["mantener_manual", "usar_telemetria"]


@router.get("/cuerpo")
async def obtener_cuerpo(request: Request) -> dict[str, Any]:
    """Identidad y catálogos del Cuerpo de Bomberos instalado (D92)."""
    ctx = contexto(request)
    cu = await padron.obtener_cuerpo(ctx.bd.lector)
    comps = await padron.companias(ctx.bd.lector)
    ofs = await padron.oficialidad(ctx.bd.lector)
    esps = await padron.especialidades(ctx.bd.lector)
    return {
        "configurado": cu is not None,
        "cuerpo": (
            None
            if cu is None
            else {
                "nombre": cu.nombre,
                "sigla": cu.sigla,
                "comuna": cu.comuna,
                "region": cu.region,
                "color_institucional": cu.color_institucional,
                "zona_utm": cu.zona_utm,
            }
        ),
        "companias": [
            {
                "id": c.id,
                "codigo": c.codigo_efectivo,
                "nombre": c.nombre,
                "nombre_corto": c.nombre_corto,
                "color_hex": c.color_hex,
                "rango_inicio": c.rango_inicio if c.tiene_rango else None,
                "rango_fin": c.rango_fin if c.tiene_rango else None,
            }
            for c in comps
        ],
        "oficialidad": [
            {
                "id": o.id,
                "cargo": o.cargo,
                "ambito": o.ambito,
                "tipo": o.tipo,
                "orden_mando": o.orden_mando,
                "patron_clave_radial": o.patron_clave_radial,
            }
            for o in ofs
        ],
        "especialidades": [
            {
                "id": e.id,
                "nombre": e.nombre,
                "abreviatura": e.abreviatura,
                "mostrar_en_filtro": e.mostrar_en_filtro,
            }
            for e in esps
        ],
    }


@router.get("/cuerpo/plantilla.xlsx")
def descargar_plantilla_cuerpo(ejemplo: bool = False) -> Response:
    """Descarga la plantilla .xlsx formato tipo (o el ejemplo de CBP Peñaflor si ejemplo=true)."""
    datos = cuerpo_xlsx.generar_plantilla_xlsx(ejemplo_penaflor=ejemplo)
    nombre = "cbp_penaflor.xlsx" if ejemplo else "plantilla_cuerpo_bomberos.xlsx"
    return Response(
        content=datos,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


@router.post("/cuerpo/importar")
async def importar_cuerpo_xlsx(
    request: Request,
    dry_run: bool = False,
    x_perfil: XPerfil = None,
) -> Any:
    """Analiza (dry_run=true) o aplica (dry_run=false) un archivo .xlsx de Cuerpo de Bomberos (D92).

    Recibe los bytes crudos del `.xlsx` en el cuerpo de la petición (sin requerir python-multipart).
    """
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    contenido = await request.body()
    if not contenido:
        raise error(400, "archivo_vacio", "envía el contenido del archivo .xlsx en el cuerpo de la petición")
    analisis = await cuerpo_xlsx.analizar_xlsx(contenido, ctx.bd.lector)
    if dry_run:
        return analisis.a_dict()
    if not analisis.valido:
        return JSONResponse(status_code=422, content=analisis.a_dict())
    resumen = await accion(ctx, lambda tx, ts: cuerpo_xlsx.aplicar_xlsx(tx, analisis, ts=ts, perfil=perfil))
    return {**analisis.a_dict(), "resumen": resumen, "aplicado": True, "seq": ctx.difusor.seq}


@router.get("/padron")
async def buscar_padron(request: Request, q: str = "", limite: int = 30) -> dict[str, Any]:
    """Búsqueda instantánea en el padrón offline por número de servicio, nombre o clave de cargo."""
    ctx = contexto(request)
    comps = await padron.companias(ctx.bd.lector)
    ofs = await padron.oficialidad(ctx.bd.lector)
    comp_por_id = {c.id: c for c in comps}
    vols = await padron.buscar_voluntarios_con_mando(
        ctx.bd.lector,
        q=q,
        limite=max(1, min(limite, 200)),
        companias_lista=comps,
        oficialidad_lista=ofs,
    )
    resultado_vols = []
    for v, orden_m, cod_of, ambito in vols:
        cia = comp_por_id.get(v.compania_id) if v.compania_id is not None else None
        resultado_vols.append(
            {
                "numero_servicio": v.numero_servicio,
                "nombre": v.nombre,
                "compania_id": v.compania_id,
                "compania_nombre": None if cia is None else cia.nombre,
                "compania_nombre_corto": None if cia is None else cia.nombre_corto,
                "compania_color": None if cia is None else cia.color_hex,
                "rango": v.rango,
                "codigo_oficial": cod_of,
                "orden_mando": orden_m,
                "ambito_mando": ambito,
                "especialidades": list(v.especialidades),
            }
        )
    return {
        "voluntarios": resultado_vols,
        "companias": [
            {
                "id": c.id,
                "codigo": c.codigo_efectivo,
                "nombre": c.nombre,
                "nombre_corto": c.nombre_corto,
                "color_hex": c.color_hex,
                "rango_inicio": c.rango_inicio if c.tiene_rango else None,
                "rango_fin": c.rango_fin if c.tiene_rango else None,
            }
            for c in comps
        ],
    }


@router.post("/padron/importar")
async def importar_padron(
    request: Request,
    cuerpo: Annotated[ImportarPadron | None, Body()] = None,
    x_perfil: XPerfil = None,
) -> dict[str, Any]:
    """Recarga el padrón offline desde CSV enviado o desde `config/padron_cbp.csv`."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    ruta_csv = config.RAIZ_REPO / "config" / "padron_cbp.csv"

    async def importar_tx(tx: aiosqlite.Connection, ts: datetime) -> int:
        enviado = cuerpo is not None and cuerpo.csv is not None
        if enviado:
            total = await padron.importar_csv_texto(tx, cuerpo.csv)  # type: ignore[union-attr,arg-type]
        else:
            total = await padron.sincronizar_csv(tx, ruta_csv)
        inc = await incidentes.abierto(tx)
        # C-021: una recarga de datos personales queda trazada con perfil y conteo.
        await bitacora.registrar(
            tx,
            incidente_id=None if inc is None else inc.id,
            ts=ts,
            perfil=perfil,
            tipo="padron_importado",
            detalle={"origen": "csv_enviado" if enviado else "config", "voluntarios": total},
        )
        return total

    total = await accion(ctx, importar_tx)
    return {"importados": total, "seq": ctx.difusor.seq}


@router.post("/nodos/{dispositivo_id}/caracterizar")
async def caracterizar_nodo(
    request: Request,
    dispositivo_id: str,
    cuerpo: CaracterizarNodo,
    x_perfil: XPerfil = None,
) -> dict[str, Any]:
    """Caracteriza un wearable por `numero_servicio` (contra padrón offline) o `nombre` libre.
    Nunca exige `cuadrilla_id`."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    inc = await _incidente_abierto(ctx.bd.lector)
    d = await personal.obtener_dispositivo(ctx.bd.lector, dispositivo_id)
    if d is None:
        raise error(404, "equipo_desconocido", f"equipo desconocido: {dispositivo_id!r}")
    if d.tipo != TipoDispositivo.WEARABLE:
        raise error(409, "no_es_wearable", f"{d.id} es un {d.tipo}: solo se caracterizan wearables")
    bombero_id, asignacion_id = await accion(
        ctx,
        lambda tx, ts: padron.caracterizar_nodo(
            tx,
            incidente_id=inc,
            dispositivo_id=d.id,
            ts=ts,
            perfil=perfil,
            origen="manual",
            numero_servicio=cuerpo.numero_servicio,
            nombre=cuerpo.nombre,
            compania_id=cuerpo.compania_id,
            rango=cuerpo.rango,
            clave_radial=cuerpo.clave_radial,
            especialidades=cuerpo.especialidades,
        ),
    )
    return {"bombero_id": bombero_id, "asignacion_id": asignacion_id, "seq": ctx.difusor.seq}


@router.post("/personal/nominal", status_code=201)
async def agregar_personal_nominal(
    request: Request,
    cuerpo: NuevoNominal,
    x_perfil: XPerfil = None,
) -> dict[str, Any]:
    """Incorpora un bombero nominal SIN wearable (`dispositivo_id = NULL`) al incidente (D93)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    inc = await _incidente_abierto(ctx.bd.lector)
    if cuerpo.cuadrilla_id is not None:
        await _cuadrilla_del_incidente(ctx.bd.lector, cuerpo.cuadrilla_id)
    bombero_id, asignacion_id = await accion(
        ctx,
        lambda tx, ts: padron.agregar_nominal(
            tx,
            incidente_id=inc,
            ts=ts,
            perfil=perfil,
            numero_servicio=cuerpo.numero_servicio,
            nombre=cuerpo.nombre,
            compania_id=cuerpo.compania_id,
            rango=cuerpo.rango,
            clave_radial=cuerpo.clave_radial,
            especialidades=cuerpo.especialidades,
            cuadrilla_id=cuerpo.cuadrilla_id,
        ),
    )
    return {"bombero_id": bombero_id, "asignacion_id": asignacion_id, "seq": ctx.difusor.seq}


@router.post("/personal/{bombero_id}/enlazar-equipo")
async def promover_personal_nominal(
    request: Request,
    bombero_id: int,
    cuerpo: PromoverNominal,
    x_perfil: XPerfil = None,
) -> dict[str, Any]:
    """Enlaza un wearable real a un bombero nominal sin perder cuadrilla, T_zona ni llegada SCI 211 (D93)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    inc = await _incidente_abierto(ctx.bd.lector)
    asg_id = await accion(
        ctx,
        lambda tx, ts: padron.promover_nominal(
            tx,
            incidente_id=inc,
            bombero_id=bombero_id,
            dispositivo_id=cuerpo.dispositivo_id,
            ts=ts,
            perfil=perfil,
        ),
    )
    return {"asignacion_id": asg_id, "avisos": avisos_enlace(ctx, cuerpo.dispositivo_id), "seq": ctx.difusor.seq}


@router.post("/personal/{bombero_id}/retirar")
async def retirar_personal_incidente(
    request: Request,
    bombero_id: int,
    cuerpo: RetirarPersonal | None = None,
    x_perfil: XPerfil = None,
) -> dict[str, Any]:
    """Retira a un bombero (nominal o con wearable) del incidente (D93)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    inc = await _incidente_abierto(ctx.bd.lector)
    datos = RetirarPersonal() if cuerpo is None else cuerpo
    _, cuadrilla_id = await accion(
        ctx,
        lambda tx, ts: incidentes.desenlazar_bombero(
            tx, inc, bombero_id, motivo=datos.motivo, ts=ts, perfil=perfil, detalle=datos.detalle
        ),
    )
    return {"bombero_id": bombero_id, "cuadrilla_id": cuadrilla_id, "seq": ctx.difusor.seq}


@router.post("/maydays-danados/{node_id}/descartar")
async def descartar_mayday_danado(request: Request, node_id: int, x_perfil: XPerfil = None) -> dict[str, Any]:
    """Quita la notificación de un mayday dañado (D112) y lo deja en la bitácora con el perfil."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    if not ctx.procesador.descartar_mayday_danado(node_id):
        raise error(404, "sin_mayday_danado", "no hay una notificación de mayday dañado de ese nodo")
    inc = await incidentes.abierto(ctx.bd.lector)

    async def registrar(tx: aiosqlite.Connection, ts: datetime) -> None:
        await bitacora.registrar(
            tx,
            incidente_id=None if inc is None else inc.id,
            ts=ts,
            perfil=perfil,
            tipo="mayday_danado_descartado",
            detalle={"node_id": node_id},
        )

    await accion(ctx, registrar)
    return {"seq": ctx.difusor.seq}


@router.post("/nodos/{dispositivo_id}/resolver-reinicio")
async def resolver_reinicio_nodo(
    request: Request,
    dispositivo_id: str,
    cuerpo: ResolverReinicio,
    x_perfil: XPerfil = None,
) -> dict[str, Any]:
    """Resuelve la sugerencia de restauración tras reinicio del wearable (`restaurar` | `ignorar`)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    inc = await _incidente_abierto(ctx.bd.lector)
    await accion(
        ctx,
        lambda tx, ts: padron.resolver_reinicio(
            tx, incidente_id=inc, dispositivo_id=dispositivo_id, accion=cuerpo.accion, ts=ts, perfil=perfil
        ),
    )
    return {"seq": ctx.difusor.seq}


@router.post("/nodos/{dispositivo_id}/resolver-conflicto")
async def resolver_conflicto_nodo(
    request: Request,
    dispositivo_id: str,
    cuerpo: ResolverConflicto,
    x_perfil: XPerfil = None,
) -> dict[str, Any]:
    """Resuelve conflicto telemetría vs. manual (`mantener_manual` | `usar_telemetria`)."""
    ctx, perfil = contexto(request), exigir_perfil(x_perfil)
    inc = await _incidente_abierto(ctx.bd.lector)
    await accion(
        ctx,
        lambda tx, ts: padron.resolver_conflicto(
            tx, incidente_id=inc, dispositivo_id=dispositivo_id, accion=cuerpo.accion, ts=ts, perfil=perfil
        ),
    )
    return {"seq": ctx.difusor.seq}


from . import version as api_version  # noqa: E402

router.include_router(api_version.router)
