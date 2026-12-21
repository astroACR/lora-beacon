"""Procesador de la ingesta: cola → tabla evento → alarmas → motor → foto (plan, sección 4).

Es la capa con E/S alrededor del motor puro:
1. Lee EventoRadio de la única asyncio.Queue (simulador o, en P8, el adaptador serie).
2. En una transacción: guarda cada paquete en `evento` (SIS-DAT-03) con el incidente abierto, si
   lo hay, y aplica las reglas de D50 a los maydays, las cancelaciones y los latidos que traen un
   mayday activo (D51).
3. Aplica los eventos al motor y compone una foto nueva con la hora del reloj inyectado.
4. Cada `periodo_evaluacion_s` vuelve a componerla aunque no llegue nada: así SIN REPORTE aparece
   dentro de 5 s (SIS-CON-01).
5. Avisa las transiciones a `al_cambiar` (la consola) y entrega cada foto a los `observadores`
   (la difusión por SSE, api/difusion.py, que publica solo lo que cambió, con su seq).

Confiabilidad (P9a; C-001, D104): ningún error de un lote detiene el procesador. Un evento que la
BD rechaza por una regla del modelo (`ErrorDatos`) se descarta, como antes; cualquier otro error
(SQLite bloqueado, disco lleno, un error de programa) deja el evento pendiente y se reintenta en la
vuelta siguiente, hasta `REINTENTOS_MAXIMOS`. Mientras haya pendientes, o si la tarea deja de dar
vueltas, `estado_salud()` informa el procesador como detenido y la interfaz muestra "contabilidad
detenida" (D104). `ejecutar_supervisado()` reinicia el bucle si aun así termina con un error.

Las acciones de los operadores (api/rutas.py) escriben con los repositorios y luego llaman a
`refrescar()`.
"""

from __future__ import annotations

import asyncio
import dataclasses
import logging
import time
from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Any

from ..db import BaseDatos, ErrorDatos, alarmas, clima, cuadrillas, eventos, incidentes, padron, personal, posiciones
from ..db.alarmas import ResultadoCancelacion
from ..db.cuadrillas import CuadrillaVigente
from ..db.modelos import (
    Alarma,
    Asignacion,
    Bombero,
    Clima,
    Compania,
    Cuerpo,
    Dispositivo,
    Especialidad,
    Incidente,
    InfraPosicion,
    Oficialidad,
    PmPosicion,
    TipoDispositivo,
    TipoEvento,
)
from ..engine.foto import Foto, Transicion, VistaMaydayDanado, componer, transiciones
from ..engine.motor import EstadoNodo, ParamsMotor, aplicar, reconstruir
from .modelo import EventoRadio

log = logging.getLogger(__name__)

# Cuántos eventos de la cola se guardan como máximo en una sola transacción. No es un parámetro
# del sistema: solo evita una transacción enorme si se acumula la cola (por ejemplo, al sembrar la
# historia del modo demo).
LOTE_MAXIMO = 500
# Vueltas que un evento puede fallar por un error que no es una regla del modelo antes de
# descartarlo con un error en el registro (C-001). Con periodo_evaluacion_s = 1 son ~30 s.
REINTENTOS_MAXIMOS = 30
# Espera antes de reiniciar el bucle si termina con un error (ejecutar_supervisado).
ESPERA_REINICIO_S = 1.0

Reloj = Callable[[], datetime]
AlCambiar = Callable[[Foto, list[Transicion]], None]
Observador = Callable[[Foto], None]


class Procesador:
    def __init__(
        self,
        bd: BaseDatos,
        p: ParamsMotor,
        reloj: Reloj,
        *,
        periodo_evaluacion_s: float,
        al_cambiar: AlCambiar | None = None,
        al_confirmar_mayday: Callable[[int], None] | None = None,
        ventana_pista_s: float | None = None,
    ) -> None:
        self._bd = bd
        self._p = p
        self._reloj = reloj
        self._periodo = periodo_evaluacion_s
        self._ventana_pista = ventana_pista_s  # pista automática de un nodo no identificado (D77)
        self.al_cambiar = al_cambiar
        # D111: se llama con el mayday_id ante cada copia de un mayday abierto (y al crearlo).
        self.al_confirmar_mayday = al_confirmar_mayday
        self._lock = asyncio.Lock()
        self.observadores: list[Observador] = []
        self.ultimo_paquete: datetime | None = None  # ts_rx del último paquete guardado (SIS-INT-03)
        self._nodos: dict[int, EstadoNodo] = {}
        self._alarmas: list[Alarma] = []
        self._incidente: Incidente | None = None
        self._bomberos: dict[int, Bombero] = {}
        self._dispositivos: list[Dispositivo] = []
        self._asignaciones: list[Asignacion] = []
        self._cerradas: list[Asignacion] = []
        self._cuadrillas: list[CuadrillaVigente] = []
        self._registrados: set[int] = set()
        self._ajenos: set[int] = set()
        self._llegadas: dict[int, datetime] = {}
        self._clima: Clima | None = None
        self._pm_manual: PmPosicion | None = None
        self._infra_manual: dict[str, InfraPosicion] = {}
        self._companias: list[Compania] = []
        self._cuerpo: Cuerpo | None = None
        self._oficialidad: list[Oficialidad] = []
        self._especialidades: list[Especialidad] = []
        self._foto: Foto | None = None
        # D112: último mayday dañado por node_id, hasta que un operador lo descarte.
        self._maydays_danados: dict[int, datetime] = {}
        # Salud del procesador (C-001, D104).
        self._pendientes: list[tuple[EventoRadio, int]] = []  # (evento, vueltas fallidas)
        self._ejecutando = False
        self._latido_mono: float | None = None  # time.monotonic() de la última vuelta sin errores
        self._fallando = False  # hubo un error y todavía no llega una vuelta limpia
        self.errores = 0
        self.reinicios = 0
        self.descartados_bd = 0
        self.ultimo_error: str | None = None

    @property
    def foto(self) -> Foto:
        if self._foto is None:
            raise RuntimeError("el procesador no se ha iniciado: llama a iniciar()")
        return self._foto

    @property
    def nodos(self) -> dict[int, EstadoNodo]:
        return dict(self._nodos)

    async def iniciar(self) -> Foto:
        """Reconstruye el motor desde la tabla evento y compone la primera foto."""
        async with self._lock:
            guardados = await eventos.desde_ultimo_cierre(self._bd.lector)
            self._nodos = reconstruir((EventoRadio.desde_evento(e) for e in guardados), self._p)
            self.ultimo_paquete = max((e.ts_rx for e in guardados), default=self.ultimo_paquete)
            return await self._refrescar_sin_lock()

    async def refrescar(self) -> Foto:
        """Vuelve a leer personal, cuadrillas y alarmas (tras una acción de un operador).

        Protegido con `asyncio.Lock` y lectura atómica en `bd.lector` para evitar mezclas
        inconsistentes entre `bomberos` y `asignaciones` (`KeyError` en `componer()`)."""
        async with self._lock:
            return await self._refrescar_sin_lock()

    async def _refrescar_sin_lock(self) -> Foto:
        # C-007: todo se lee en una sola instantánea; una acción que se confirma entremedio no deja
        # una asignación sin su bombero.
        async with self._bd.leer() as c:
            datos = await self._leer_estado(c)
        self._aplicar_estado(*datos)
        return self.evaluar()

    async def _leer_estado(self, c: Any) -> tuple[Any, ...]:
        incidente = await incidentes.abierto(c)
        bomberos = {b.id: b for b in await personal.bomberos(c)}
        dispositivos = await personal.dispositivos(c)
        registrados = await personal.node_ids_registrados(c)
        asignaciones: list[Asignacion] = []
        cerradas: list[Asignacion] = []
        vigentes: list[CuadrillaVigente] = []
        llegadas: dict[int, datetime] = {}
        if incidente is not None:
            todas = await incidentes.asignaciones(c, incidente.id)
            asignaciones = [a for a in todas if a.hasta is None]
            cerradas = [a for a in todas if a.hasta is not None]  # último usuario de un equipo (D63)
            vigentes = await cuadrillas.vigentes(c, incidente.id)
            llegadas = await eventos.llegadas_bomberos(c, incidente.id)
        abiertas = await alarmas.abiertas(c)
        ajenos = await personal.nodos_ajenos(c)
        inc_id = None if incidente is None else incidente.id
        clima_actual = await clima.actual(c, inc_id)
        pm_actual = await posiciones.pm_actual(c, inc_id)
        infra_actual = await posiciones.infra_actuales(c)
        lista_companias = await padron.companias(c)
        cuerpo_actual = await padron.obtener_cuerpo(c)
        lista_oficialidad = await padron.oficialidad(c)
        lista_especialidades = await padron.especialidades(c)
        return (
            incidente, bomberos, dispositivos, registrados, ajenos, asignaciones, cerradas, vigentes, abiertas,
            llegadas, clima_actual, pm_actual, infra_actual, lista_companias, cuerpo_actual, lista_oficialidad,
            lista_especialidades,
        )  # fmt: skip

    def _aplicar_estado(
        self, incidente: Any, bomberos: Any, dispositivos: Any, registrados: Any, ajenos: Any, asignaciones: Any,
        cerradas: Any, vigentes: Any, abiertas: Any, llegadas: Any, clima_actual: Any, pm_actual: Any,
        infra_actual: Any, lista_companias: Any, cuerpo_actual: Any, lista_oficialidad: Any, lista_especialidades: Any,
    ) -> None:  # fmt: skip
        self._incidente, self._bomberos, self._dispositivos, self._registrados = incidente, bomberos, dispositivos, registrados
        self._ajenos = ajenos
        self._asignaciones, self._cerradas, self._cuadrillas, self._alarmas = asignaciones, cerradas, vigentes, abiertas
        self._llegadas, self._clima, self._pm_manual, self._infra_manual = llegadas, clima_actual, pm_actual, infra_actual
        self._companias = lista_companias
        self._cuerpo = cuerpo_actual
        self._oficialidad = lista_oficialidad
        self._especialidades = lista_especialidades

    def evaluar(self) -> Foto:
        """Compone la foto con la hora actual y avisa lo que cambió de estado."""
        foto = componer(
            ahora=self._reloj(),
            p=self._p,
            incidente=self._incidente,
            bomberos=self._bomberos,
            dispositivos=self._dispositivos,
            asignaciones=self._asignaciones,
            cuadrillas=self._cuadrillas,
            alarmas=self._alarmas,
            nodos=self._nodos,
            node_ids_registrados=self._registrados,
            asignaciones_cerradas=self._cerradas,
            ajenos=self._ajenos,
            ventana_pista_s=self._ventana_pista,
            llegadas=self._llegadas,
            clima=self._clima,
            pm_manual=self._pm_manual,
            infra_manual=self._infra_manual,
            companias=self._companias,
            cuerpo=self._cuerpo,
            oficialidad=self._oficialidad,
            especialidades=self._especialidades,
        )
        if self._maydays_danados:
            foto = dataclasses.replace(foto, maydays_danados=self._vistas_maydays_danados(foto))
        cambios = transiciones(self._foto, foto)
        self._foto = foto
        if cambios and self.al_cambiar is not None:
            self.al_cambiar(foto, cambios)
        for observador in self.observadores:
            observador(foto)
        return foto

    async def procesar(self, lote: Sequence[EventoRadio]) -> Foto:
        """Guarda y aplica un lote de eventos, en el orden en que llegaron (C-056: la tabla evento
        conserva el orden de recepción que usan `reconstruir` y la reproducción; todo el lote va en
        una sola transacción, así que el mayday no espera a nadie).

        Si la BD rechaza el lote, reintenta uno por uno para no perder los demás (SIS-INT-03). Un
        evento que viola una regla del modelo (`ErrorDatos`) se descarta con un error en el registro;
        uno que falla por otra causa queda pendiente para la vuelta siguiente (C-001)."""
        async with self._lock:
            # Los pendientes siguen contando en la salud hasta que se guarden o se descarten.
            intentos = {id(e): n for e, n in self._pendientes}
            todos = [e for e, _ in self._pendientes] + list(lote)
            quedan: list[tuple[EventoRadio, int]] = []
            try:
                guardados, cambio_alarmas, cambio_personal, confirmar = await self._guardar(todos)
            except Exception as ex:
                if len(todos) > 1 or not isinstance(ex, ErrorDatos):
                    self._registrar_error("el lote", ex, todos[0].node_id if len(todos) == 1 else None)
                guardados, cambio_alarmas, cambio_personal, confirmar = [], False, False, []
                for e in todos:
                    try:
                        g, c, cp, conf = await self._guardar([e])
                    except ErrorDatos:
                        self.descartados_bd += 1
                        log.exception("la BD rechazó un evento de %s; se descarta", e.node_id)
                        continue
                    except Exception as ex_e:
                        self._registrar_error("un evento", ex_e, e.node_id)
                        n = intentos.get(id(e), 0) + 1
                        if n >= REINTENTOS_MAXIMOS:
                            self.descartados_bd += 1
                            log.error("evento de %s descartado tras %d intentos fallidos", e.node_id, n)
                        else:
                            quedan.append((e, n))
                        continue
                    guardados += g
                    cambio_alarmas |= c
                    cambio_personal |= cp
                    confirmar += conf
            self._pendientes = quedan
            equipo_por_node = {d.node_id: d.id for d in self._dispositivos if d.node_id is not None}
            asign_por_equipo = {a.dispositivo_id: a for a in self._asignaciones if a.dispositivo_id is not None}
            for e in guardados:
                self._nodos[e.node_id] = aplicar(self._nodos.get(e.node_id), e, self._p)
                if self.ultimo_paquete is None or e.ts_rx > self.ultimo_paquete:
                    self.ultimo_paquete = e.ts_rx
                if self._incidente is not None:
                    eq = equipo_por_node.get(e.node_id)
                    asg = None if eq is None else asign_por_equipo.get(eq)
                    if asg is not None and asg.desde <= e.ts_rx:
                        prev = self._llegadas.get(asg.bombero_id)
                        if prev is None or e.ts_rx < prev:
                            self._llegadas[asg.bombero_id] = e.ts_rx
            if cambio_personal:
                foto = await self._refrescar_sin_lock()
            else:
                if cambio_alarmas:
                    self._alarmas = await alarmas.abiertas(self._bd.lector)
                foto = self.evaluar()
        if self.al_confirmar_mayday is not None:
            for mid in dict.fromkeys(confirmar):  # una confirmación por mayday y lote
                try:
                    self.al_confirmar_mayday(mid)
                except Exception as ex:
                    self._registrar_error("la confirmación del mayday", ex, None)
        return foto

    def _registrar_error(self, que: str, ex: BaseException, node_id: int | None) -> None:
        self.errores += 1
        self._fallando = True
        origen = "" if node_id is None else f" de {node_id}"
        self.ultimo_error = f"{type(ex).__name__}: {ex}"
        log.error("error al procesar %s%s: %s", que, origen, self.ultimo_error, exc_info=ex)

    async def _guardar(self, lote: Sequence[EventoRadio]) -> tuple[list[EventoRadio], bool, bool, list[int]]:
        cambio_alarmas = False
        cambio_personal = False
        confirmar: list[int] = []  # D111: maydays a confirmar al nodo
        lote_bd = [e for e in lote if e.tipo is not TipoEvento.CONFIRMACION]
        contadores_prev: dict[int, int | None] = {
            nid: nodo.contador for nid, nodo in self._nodos.items()
        }
        async with self._bd.escribir() as tx:
            inc = await incidentes.abierto(tx)
            inc_id = None if inc is None else inc.id
            if lote_bd:
                await eventos.guardar_lote(tx, [e.a_evento_nuevo(inc_id) for e in lote_bd])
            comps = await padron.companias(tx) if inc_id is not None else []
            disp_por_node = (
                {d.node_id: d for d in await personal.dispositivos(tx) if d.node_id is not None}
                if inc_id is not None and lote_bd
                else {}
            )
            asg_por_disp = (
                {
                    a.dispositivo_id: a
                    for a in await incidentes.asignaciones(tx, inc_id)
                    if a.hasta is None and a.dispositivo_id is not None
                }
                if inc_id is not None and lote_bd
                else {}
            )
            bomberos_por_id = (
                {b.id: b for b in await personal.bomberos(tx)}
                if inc_id is not None and lote_bd
                else {}
            )
            for e in lote_bd:
                if e.mayday_id is not None:
                    if e.tipo is TipoEvento.MAYDAY or e.tipo is TipoEvento.LATIDO:
                        # D50 reglas 1 y 2; D51: un latido con un mayday activo desconocido lo crea.
                        r = await alarmas.registrar_mayday(
                            tx, node_id=e.node_id, mayday_id=e.mayday_id, ts=e.ts_rx, incidente_id=inc_id
                        )
                        cambio_alarmas |= r.nueva
                        # D111: se confirma el mayday nuevo y cada copia de uno abierto (no un latido
                        # que solo lo repite, salvo que lo haya creado: D51).
                        if r.nueva or (e.tipo is TipoEvento.MAYDAY and r.abierta):
                            confirmar.append(e.mayday_id)
                    elif e.tipo is TipoEvento.CANCELACION:
                        # D50 reglas 3 y 4; SIS-CON-10.
                        _, rc = await alarmas.registrar_cancelacion(
                            tx, node_id=e.node_id, mayday_id=e.mayday_id, ts=e.ts_rx, incidente_id=inc_id
                        )
                        cambio_alarmas |= rc in (ResultadoCancelacion.CANCELADA, ResultadoCancelacion.SIN_MAYDAY)

                if inc_id is not None:
                    disp = disp_por_node.get(e.node_id)
                    if disp is not None and disp.tipo == TipoDispositivo.WEARABLE:
                        asg = asg_por_disp.get(disp.id)
                        # Auto-incorporación de wearables CBP (X10+) o con numero_servicio en telemetría.
                        if asg is None and (
                            padron.inferir_compania_id(disp.id, comps) is not None
                            or (e.tipo is TipoEvento.LATIDO and e.numero_servicio is not None)
                        ):
                            asg = await padron.asegurar_operativo(
                                tx, incidente_id=inc_id, dispositivo_id=disp.id, ts=e.ts_rx, perfil="ci"
                            )
                            if asg is not None:
                                asg_por_disp[disp.id] = asg
                                b_nuevo = await personal.obtener_bombero(tx, asg.bombero_id)
                                if b_nuevo is not None:
                                    bomberos_por_id[b_nuevo.id] = b_nuevo
                                cambio_personal = True

                        if e.tipo is TipoEvento.LATIDO and asg is not None:
                            b = bomberos_por_id.get(asg.bombero_id)
                            if b is None:
                                b = await personal.obtener_bombero(tx, asg.bombero_id)
                                if b is not None:
                                    bomberos_por_id[b.id] = b
                            prev_c = contadores_prev.get(e.node_id)
                            if e.contador is not None:
                                contadores_prev[e.node_id] = e.contador

                            if e.numero_servicio is not None and b is not None:
                                # Precedencia Telemetría vs. Manual
                                if b.origen_caracterizacion != "manual":
                                    if not b.caracterizado or b.numero_servicio != e.numero_servicio:
                                        await padron.caracterizar_nodo(
                                            tx,
                                            incidente_id=inc_id,
                                            dispositivo_id=disp.id,
                                            ts=e.ts_rx,
                                            perfil="ci",
                                            origen="telemetria",
                                            numero_servicio=e.numero_servicio,
                                        )
                                        asg_act = await incidentes.asignacion_abierta(tx, inc_id, disp.id)
                                        if asg_act is not None:
                                            asg_por_disp[disp.id] = asg_act
                                            b_act = await personal.obtener_bombero(tx, asg_act.bombero_id)
                                            if b_act is not None:
                                                bomberos_por_id[b_act.id] = b_act
                                        cambio_personal = True
                                elif b.numero_servicio != e.numero_servicio and asg.conflicto_servicio != e.numero_servicio:
                                    vol = await padron.obtener_voluntario(tx, e.numero_servicio)
                                    nombre_conf = vol.nombre if vol is not None else f"Voluntario #{e.numero_servicio}"
                                    await padron.registrar_conflicto_servicio(
                                        tx, asg.id, numero_servicio=e.numero_servicio, nombre=nombre_conf
                                    )
                                    asg_act = await incidentes.asignacion_abierta(tx, inc_id, disp.id)
                                    if asg_act is not None:
                                        asg_por_disp[disp.id] = asg_act
                                    cambio_personal = True
                            elif (
                                e.numero_servicio is None
                                and b is not None
                                and b.caracterizado
                                and prev_c is not None
                                and e.contador is not None
                                and e.contador < prev_c
                            ):
                                # Detección de reinicio: contador bajó y numero_servicio llegó en 0.
                                # Nunca borra la asignación del PM; sugiere restaurar discretamente.
                                await padron.registrar_sugerencia_reinicio(
                                    tx, asg.id, numero_servicio=b.numero_servicio, nombre=b.nombre
                                )
                                asg_act = await incidentes.asignacion_abierta(tx, inc_id, disp.id)
                                if asg_act is not None:
                                    asg_por_disp[disp.id] = asg_act
                                cambio_personal = True
        return list(lote_bd), cambio_alarmas, cambio_personal, confirmar

    async def ejecutar(self, cola: asyncio.Queue[EventoRadio]) -> None:
        """Consume la cola hasta que lo cancelen. Sin eventos, evalúa cada periodo. Un error en una
        vuelta se registra y el bucle sigue (C-001)."""
        self._ejecutando = True
        self._latido_mono = time.monotonic()  # recién arrancado: activo hasta que una vuelta falle o se atrase
        try:
            while True:
                try:
                    try:
                        primero = await asyncio.wait_for(cola.get(), timeout=self._periodo)
                    except TimeoutError:
                        async with self._lock:
                            if not self._pendientes:
                                self.evaluar()
                        if self._pendientes:
                            await self.procesar([])
                    else:
                        lote = [primero]
                        while len(lote) < LOTE_MAXIMO and not cola.empty():
                            lote.append(cola.get_nowait())
                        await self.procesar(lote)
                except Exception as ex:
                    self._registrar_error("una vuelta del procesador", ex, None)
                    await asyncio.sleep(min(self._periodo, ESPERA_REINICIO_S))
                    continue
                if not self._pendientes:
                    self._latido_mono = time.monotonic()
                    self._fallando = False
        finally:
            self._ejecutando = False

    async def ejecutar_supervisado(self, cola: asyncio.Queue[EventoRadio]) -> None:
        """`ejecutar` con reinicio automático si termina por un error inesperado (D104)."""
        while True:
            try:
                await self.ejecutar(cola)
                return
            except Exception as ex:
                self.reinicios += 1
                self._registrar_error("el procesador (se reinicia)", ex, None)
                await asyncio.sleep(ESPERA_REINICIO_S)

    def estado_salud(self) -> dict[str, Any]:
        """Para /api/salud y el pulso del SSE (D104). `activo` es False si la tarea no corre, si lleva
        más de max(3 periodos, 3 s) sin una vuelta limpia, o si falló algo y aún no hay una vuelta limpia."""
        edad = None if self._latido_mono is None else time.monotonic() - self._latido_mono
        limite = max(3 * self._periodo, 3.0)
        activo = self._ejecutando and edad is not None and edad <= limite and not (self._pendientes or self._fallando)
        return {
            "activo": activo,
            "pendientes": len(self._pendientes),
            "errores": self.errores,
            "reinicios": self.reinicios,
            "descartados_bd": self.descartados_bd,
            "ultimo_error": self.ultimo_error,
        }

    # --- Maydays dañados (D112) -------------------------------------------------------------------

    def registrar_mayday_danado(self, node_id: int, ts: datetime) -> None:
        """Lo llama la fuente cuando un mayday llega truncado o sin id. Sin alerta de mayday: queda
        como notificación con el bombero de origen hasta que un operador la descarte."""
        self._maydays_danados[node_id] = ts  # sale en la próxima evaluación (≤ periodo_evaluacion_s)

    def descartar_mayday_danado(self, node_id: int) -> bool:
        return self._maydays_danados.pop(node_id, None) is not None

    def _vistas_maydays_danados(self, foto: Foto) -> tuple[VistaMaydayDanado, ...]:
        por_node = {b.node_id: b for b in foto.bomberos if b.node_id is not None}
        equipos = {d.node_id: d.id for d in self._dispositivos if d.node_id is not None}
        vistas = []
        for node_id, ts in sorted(self._maydays_danados.items(), key=lambda kv: kv[1]):
            b = por_node.get(node_id)
            vistas.append(
                VistaMaydayDanado(
                    node_id=node_id,
                    ts=ts,
                    dispositivo_id=b.dispositivo_id if b is not None else equipos.get(node_id),
                    nombre=None if b is None else b.nombre,
                )
            )
        return tuple(vistas)
