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

Las acciones de los operadores (api/rutas.py) escriben con los repositorios y luego llaman a
`refrescar()`.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Sequence
from datetime import datetime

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
from ..engine.foto import Foto, Transicion, componer, transiciones
from ..engine.motor import EstadoNodo, ParamsMotor, aplicar, reconstruir
from .modelo import EventoRadio

log = logging.getLogger(__name__)

# Cuántos eventos de la cola se guardan como máximo en una sola transacción. No es un parámetro
# del sistema: solo evita una transacción enorme si se acumula la cola (por ejemplo, al sembrar la
# historia del modo demo).
LOTE_MAXIMO = 500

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
        al_nuevo_mayday: Callable[[int], None] | None = None,
        ventana_pista_s: float | None = None,
    ) -> None:
        self._bd = bd
        self._p = p
        self._reloj = reloj
        self._periodo = periodo_evaluacion_s
        self._ventana_pista = ventana_pista_s  # pista automática de un nodo no identificado (D77)
        self.al_cambiar = al_cambiar
        self.al_nuevo_mayday = al_nuevo_mayday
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
        c = self._bd.lector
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
        self._incidente, self._bomberos, self._dispositivos, self._registrados = incidente, bomberos, dispositivos, registrados
        self._ajenos = ajenos
        self._asignaciones, self._cerradas, self._cuadrillas, self._alarmas = asignaciones, cerradas, vigentes, abiertas
        self._llegadas, self._clima, self._pm_manual, self._infra_manual = llegadas, clima_actual, pm_actual, infra_actual
        self._companias = lista_companias
        self._cuerpo = cuerpo_actual
        self._oficialidad = lista_oficialidad
        self._especialidades = lista_especialidades
        return self.evaluar()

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
        cambios = transiciones(self._foto, foto)
        self._foto = foto
        if cambios and self.al_cambiar is not None:
            self.al_cambiar(foto, cambios)
        for observador in self.observadores:
            observador(foto)
        return foto

    async def procesar(self, lote: Sequence[EventoRadio]) -> Foto:
        """Guarda y aplica un lote de eventos. Si la BD rechaza el lote, reintenta uno por uno para
        no perder los demás (SIS-INT-03): solo se descarta, con un error en el registro, el que falla."""
        async with self._lock:
            lote_ord = sorted(
                lote,
                key=lambda e: 0 if e.tipo in (TipoEvento.MAYDAY, TipoEvento.CANCELACION) else 1,
            )
            try:
                guardados, cambio_alarmas, cambio_personal, nuevos_maydays = await self._guardar(lote_ord)
            except ErrorDatos:
                if len(lote_ord) == 1:
                    log.exception("la BD rechazó un evento de %s; se descarta", lote_ord[0].node_id)
                    return self.evaluar()
                guardados, cambio_alarmas, cambio_personal, nuevos_maydays = [], False, False, []
                for e in lote_ord:
                    try:
                        g, c, cp, nm = await self._guardar([e])
                    except ErrorDatos:
                        log.exception("la BD rechazó un evento de %s; se descarta", e.node_id)
                        continue
                    guardados += g
                    cambio_alarmas |= c
                    cambio_personal |= cp
                    nuevos_maydays += nm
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
        if self.al_nuevo_mayday is not None:
            for mid in nuevos_maydays:
                self.al_nuevo_mayday(mid)
        return foto

    async def _guardar(self, lote: Sequence[EventoRadio]) -> tuple[list[EventoRadio], bool, bool, list[int]]:
        cambio_alarmas = False
        cambio_personal = False
        nuevos_maydays: list[int] = []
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
                        if r.nueva:
                            nuevos_maydays.append(e.mayday_id)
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
        return list(lote_bd), cambio_alarmas, cambio_personal, nuevos_maydays

    async def ejecutar(self, cola: asyncio.Queue[EventoRadio]) -> None:
        """Consume la cola hasta que lo cancelen. Sin eventos, evalúa cada periodo."""
        while True:
            try:
                primero = await asyncio.wait_for(cola.get(), timeout=self._periodo)
            except TimeoutError:
                async with self._lock:
                    self.evaluar()
                continue
            lote = [primero]
            while len(lote) < LOTE_MAXIMO and not cola.empty():
                lote.append(cola.get_nowait())
            await self.procesar(lote)
