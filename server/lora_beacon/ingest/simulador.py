"""Simulador de la red: 20 bomberos, 2 repetidores y el gateway con el escenario de la maqueta.

Es una fuente de eventos como el adaptador serie (P8): entrega EventoRadio a la misma cola, así que
lo que simula pasa por la ingesta y el motor de verdad (A18). Los paquetes respetan los tiempos de
config/parametros.toml: latido cada T_latido, telemetría cada T_tel, posición según SIS-UBI-01
(al moverse más de D_mov con al menos T_mín entre posiciones, o cada T_reposo) e inmovilidad tras
T_inmóvil sin moverse. Los campos siguen el formato 1 de los mensajes propios (D62): la
temperatura interna va en el latido de todo nodo (D61), el contador parte en 0, la infraestructura
informa el estado local "sin dato" y su posición GNSS (D46; desde P6), el mayday y la cancelación llevan el número de envío y la hora
del fix de su última posición, y la inmovilidad, los segundos sin movimiento. El reloj de cada nodo
coincide con el del simulador (en la realidad puede estar desfasado; el motor no depende de eso).

Determinista: con la misma semilla y la misma hora t0, genera los mismos paquetes. El simulador no
lee el reloj para generar: `eventos_hasta(t)` entrega todo lo que toca hasta t, y la historia del
incidente (desde la apertura hasta t0) sale igual que el tiempo real. Solo `ejecutar` usa el reloj
y espera entre pasos.

Inyecciones (barra "DATOS SIMULADOS" de la maqueta; /api/demo/* desde P3): mayday, cancelación,
inmovilidad y fin de la inmovilidad, alerta térmica y fin de la alerta, nodo tardío sin enlazar,
nodo no identificado (D47), cancelación que llega antes que su mayday (D50) y corte del gateway.
Ocurren en la hora del cursor: la última hasta la que se pidieron eventos.
"""

from __future__ import annotations

import asyncio
import heapq
import itertools
import random
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from math import cos, hypot, sin

import utm

from .. import config
from ..db import BaseDatos, cuadrillas, incidentes, personal
from ..db.modelos import Perfil, TipoEvento
from . import escenario_maqueta as esc
from .modelo import UINT32_MAX, EventoRadio
from .puerto_privado import EstadoLocal, Modo

# Cada cuánto avanza el simulador en tiempo real. Menor que el plazo de SIS-CON-01 (5 s).
PASO_S = 1.0
# Retraso entre la copia directa del mayday y la de difusión de respaldo (D28), y entre una
# cancelación y la copia atrasada de su mayday (regla 4 de D50).
RETRASO_COPIA_S = 1.5
RETRASO_MAYDAY_ATRASADO_S = 5.0
# Las acciones del escenario (abrir el incidente, enlazar, armar cuadrillas) las hace el CI.
PERFIL_ESCENARIO = Perfil.CI

Reloj = Callable[[], datetime]


@dataclass
class _Nodo:
    etiqueta: str | None  # None: nodo no registrado
    node_id: int
    modo: Modo
    base: tuple[float, float]  # UTM en el sector de trabajo (en t0)
    pm: tuple[float, float]  # UTM antes de salir del PM
    salida: datetime | None  # despliegue de su cuadrilla (D56); None: no sale del PM
    patrulla_m: float
    bat0: float  # batería en t0
    descarga_pct_h: float
    temp_c: float
    rssi: int | None
    snr: float | None
    hops: int
    t_tel_s: int
    activo_desde: datetime | None = None
    silencio_desde: datetime | None = None
    detenido_desde: datetime | None = None
    temp_forzada: float | None = None
    mayday_id: int | None = None
    mayday_desde: datetime | None = None
    contador: int = 0
    ultima_pos: tuple[float, float, datetime] | None = None
    tiene_clave_gw: bool | None = None
    ref_patrulla: datetime | None = None  # instante en que la patrulla pasa por `base` (t0 por defecto)


class Simulador:
    def __init__(
        self,
        parametros: config.Parametros,
        t0: datetime,
        *,
        reloj: Reloj | None = None,
        semilla: int = 1,
        con_incidente: bool = True,
        escena: str = esc.ESCENA_POR_DEFECTO,
    ) -> None:
        if t0.utcoffset() is None:
            raise ValueError("t0 debe traer zona horaria")
        if escena not in esc.ESCENAS_DEMO:
            raise ValueError(f"escena desconocida: {escena!r}")
        self._escena_cfg = esc.ESCENAS_DEMO[escena]
        self._dx = self._escena_cfg.pm_utm[0] - esc.PM_UTM[0]
        self._dy = self._escena_cfg.pm_utm[1] - esc.PM_UTM[1]
        self._e = parametros.estados
        self._zona = parametros.geo.zona_utm
        self._norte = parametros.geo.hemisferio == "N"
        self._t0 = t0
        self._inicio = t0 - timedelta(seconds=esc.TRANSCURRIDO_S)
        self._enlace = self._inicio + timedelta(seconds=esc.ENLACE_TRAS_APERTURA_S)
        self._con_incidente = con_incidente
        self._reloj = reloj or (lambda: datetime.now().astimezone())
        self._rng = random.Random(semilla)
        self._conectada = True
        self._cursor = self._inicio
        self._cola: list[tuple[datetime, int, int, str, EventoRadio | None]] = []
        self._seq = itertools.count()
        self._nodos: dict[int, _Nodo] = {}
        self._crear_escenario()

    # --- Escenario ------------------------------------------------------------------------

    def _s(self, segundos: float) -> timedelta:
        return timedelta(seconds=segundos)

    def _mover(self, utm_xy: tuple[float, float]) -> tuple[float, float]:
        """Desplaza una coordenada de la maqueta al puesto de mando de la escena activa."""
        return (utm_xy[0] + self._dx, utm_xy[1] + self._dy)

    def _crear_escenario(self) -> None:
        salida = {c.codigo: self._t0 - self._s(c.desplegada_s) for c in esc.CUADRILLAS}
        for b in esc.BOMBEROS:
            n = self._nodo_bombero(b, salida.get(b.cuadrilla) if b.cuadrilla else None)
            self._activar(n, self._enlace, latido_hace_s=b.latido_hace_s)
        for i in esc.INFRAESTRUCTURA:
            gateway = i.tipo == "gateway"
            pos = self._mover(i.utm)
            n = _Nodo(
                etiqueta=i.etiqueta,
                node_id=esc.node_id_de(i.etiqueta),
                modo=Modo.GATEWAY if gateway else Modo.REPETIDOR,
                base=pos,
                pm=pos,
                salida=None,
                patrulla_m=0,
                bat0=i.bat_pct,
                descarga_pct_h=0 if i.bat_pct > 100 else esc.DESCARGA_REPETIDOR_PCT_H,
                temp_c=30,
                rssi=i.rssi,
                snr=i.snr,
                hops=i.hops,
                t_tel_s=self._e.t_tel_repetidor_s,
            )
            self._activar(n, self._inicio, latido_hace_s=i.latido_hace_s)

        mayday_etq, mayday_hace = esc.MAYDAY
        n = self._por_etiqueta(mayday_etq)
        self._mayday(n, self._t0 - self._s(mayday_hace))

        inmovil_etq, aviso_hace = esc.INMOVIL
        n = self._por_etiqueta(inmovil_etq)
        aviso = self._t0 - self._s(aviso_hace)
        n.detenido_desde = aviso - self._s(self._e.t_inmovil_s)
        self._programar(aviso, n, "evento", self._inmovilidad(n, aviso))

        n = self._por_etiqueta(esc.SIN_REPORTE)
        b = next(b for b in esc.BOMBEROS if b.etiqueta == esc.SIN_REPORTE)
        n.silencio_desde = self._t0 - self._s(b.latido_hace_s - 1)

    def _nodo_bombero(self, b: esc.BomberoSim, salida: datetime | None) -> _Nodo:
        pos = self._mover(b.utm)
        n = _Nodo(
            etiqueta=b.etiqueta,
            node_id=esc.node_id_de(b.etiqueta),
            modo=Modo.WEARABLE,
            base=pos,
            pm=self._escena_cfg.pm_utm if salida is not None else pos,
            salida=salida,
            patrulla_m=b.patrulla_m,
            bat0=b.bat_pct,
            descarga_pct_h=esc.DESCARGA_WEARABLE_PCT_H,
            temp_c=b.temp_c,
            rssi=b.rssi,
            snr=b.snr,
            hops=b.hops,
            t_tel_s=self._e.t_tel_wearable_s,
            tiene_clave_gw=True,
        )
        self._nodos[n.node_id] = n
        return n

    def _por_etiqueta(self, etiqueta: str) -> _Nodo:
        for n in self._nodos.values():
            if n.etiqueta == etiqueta:
                return n
        raise KeyError(f"equipo desconocido en el simulador: {etiqueta!r}")

    def _activar(self, n: _Nodo, desde: datetime, *, latido_hace_s: int | None = None) -> None:
        """Empieza a emitir. El primer latido calza con la edad que tiene en t0 (latido_hace_s)."""
        self._nodos[n.node_id] = n
        n.activo_desde = desde
        t_latido = self._e.t_latido_s
        if latido_hace_s is None:
            primero = desde
        else:
            ultimo = self._t0 - self._s(latido_hace_s)
            vueltas = (ultimo - desde).total_seconds() // t_latido
            primero = ultimo - self._s(vueltas * t_latido)
        self._programar(primero, n, "latido")
        self._programar(desde + self._s(self._rng.uniform(0, n.t_tel_s)), n, "tel")
        # Posición según SIS-UBI-01. La infraestructura también emite su GNSS (D46, rama "si el
        # firmware la emite"; decisión del autor en P6 para probar SW-UI-05 en el demo): como no se
        # mueve, solo cada T_reposo. El mapa usa la del gateway como PM mientras no se marque a mano
        # (D76, P7).
        self._programar(desde + self._s(self._rng.uniform(0, self._e.t_min_s)), n, "pos")

    def _programar(self, ts: datetime, n: _Nodo, accion: str, carga: EventoRadio | None = None) -> None:
        heapq.heappush(self._cola, (ts, next(self._seq), n.node_id, accion, carga))

    # --- Modelo de cada nodo --------------------------------------------------------------

    def _utm(self, n: _Nodo, t: datetime) -> tuple[float, float]:
        if n.detenido_desde is not None and t > n.detenido_desde:
            t = n.detenido_desde
        if n.salida is None or t <= n.salida:
            return n.pm if n.salida is not None else self._patrulla(n, t)
        (pe, pn), (be, bn) = n.pm, n.base
        traslado = hypot(be - pe, bn - pn) / esc.VELOCIDAD_TRASLADO_M_S
        avance = (t - n.salida).total_seconds() / traslado if traslado else 1.0
        if avance < 1:
            return pe + (be - pe) * avance, pn + (bn - pn) * avance
        return self._patrulla(n, t)

    def _patrulla(self, n: _Nodo, t: datetime) -> tuple[float, float]:
        """Recorre lentamente un círculo de radio patrulla_m que pasa por `base` en t0."""
        if n.patrulla_m <= 0:
            return n.base
        w = esc.VELOCIDAD_PATRULLA_M_S / n.patrulla_m
        a = w * (t - (n.ref_patrulla or self._t0)).total_seconds()
        return n.base[0] + n.patrulla_m * (cos(a) - 1), n.base[1] + n.patrulla_m * sin(a)

    def _latlon(self, e: float, n: float) -> tuple[float, float]:
        lat, lon = utm.to_latlon(e, n, self._zona, northern=self._norte)
        return round(float(lat), 7), round(float(lon), 7)

    def _bat(self, n: _Nodo, t: datetime) -> int:
        if n.bat0 > 100:
            return int(n.bat0)  # alimentación externa
        horas_antes = (self._t0 - t).total_seconds() / 3600
        return int(round(max(0.0, min(100.0, n.bat0 + n.descarga_pct_h * horas_antes))))

    def _estado_local(self, n: _Nodo, t: datetime) -> EstadoLocal:
        if n.detenido_desde is not None and t >= n.detenido_desde:
            if (t - n.detenido_desde).total_seconds() >= self._e.t_inmovil_s:
                return EstadoLocal.INMOVIL
            return EstadoLocal.QUIETO
        return EstadoLocal.MOVIMIENTO

    def _evento(self, n: _Nodo, tipo: TipoEvento, t: datetime, *, posicion: bool = False, **campos) -> EventoRadio:
        rssi, snr = n.rssi, n.snr
        if rssi is not None and snr is not None:
            rssi = int(round(rssi + self._rng.gauss(0, 1.5)))
            snr = round(snr + self._rng.gauss(0, 0.7), 1)
        ts_tx = t - self._s(round(self._rng.uniform(0.3, 2.0), 3))
        if posicion:
            campos["lat"], campos["lon"] = self._latlon(*self._utm(n, t))
            if tipo in (TipoEvento.MAYDAY, TipoEvento.CANCELACION):
                # D62: la última posición conocida lleva la hora de su fix (UTC en segundos). El GNSS
                # da un fix por segundo: el último es de hasta 1 s antes del envío.
                campos["ts_fix"] = (ts_tx - self._s(1)).replace(microsecond=0)
        return EventoRadio(
            node_id=n.node_id,
            tipo=tipo,
            ts_rx=t,
            ts_tx=ts_tx,
            rssi=rssi,
            snr=snr,
            hops=n.hops,
            **campos,
        )

    def _inmovilidad(self, n: _Nodo, t: datetime) -> EventoRadio:
        """Aviso de inmovilidad (D62): segundos sin movimiento y hora del último movimiento."""
        assert n.detenido_desde is not None
        return self._evento(
            n,
            TipoEvento.INMOVIL,
            t,
            seg_quieto=round((t - n.detenido_desde).total_seconds()),
            ts_ultimo_movimiento=n.detenido_desde.replace(microsecond=0),
        )

    def _periodico(self, n: _Nodo, accion: str, t: datetime) -> EventoRadio | None:
        if accion == "latido":
            self._programar(t + self._s(self._e.t_latido_s), n, "latido")
        elif accion == "tel":
            self._programar(t + self._s(n.t_tel_s), n, "tel")
        else:
            self._programar(t + self._s(self._e.t_min_s), n, "pos")
        if n.silencio_desde is not None and t >= n.silencio_desde:
            return None

        if accion == "latido":
            wearable = n.modo is Modo.WEARABLE
            # D62: el mayday activo solo mientras no esté cancelado (cancelar() lo borra).
            mayday = n.mayday_id if n.mayday_desde is not None and t >= n.mayday_desde else None
            # D61: la temperatura interna viaja en el latido, en décimas de °C, desde todo nodo.
            temp = n.temp_forzada if n.temp_forzada is not None else n.temp_c + self._rng.gauss(0, 0.5)
            ev = self._evento(
                n,
                TipoEvento.LATIDO,
                t,
                modo=n.modo,
                contador=n.contador,  # D62: 0 en el primer latido tras arrancar
                estado_local=self._estado_local(n, t) if wearable else EstadoLocal.SIN_DATO,
                tiene_clave_gw=n.tiene_clave_gw,
                mayday_id=mayday,
                temp_c=round(temp, 1),
            )
            n.contador += 1
            return ev
        if accion == "tel":
            bat = self._bat(n, t)
            return self._evento(  # DeviceMetrics: sin temperatura (D61)
                n,
                TipoEvento.TELEMETRIA,
                t,
                bat_pct=bat,
                voltage=None if bat > 100 else round(3.3 + 0.009 * bat, 2),
                channel_utilization=round(max(0.0, esc.CANAL_PCT + self._rng.gauss(0, 1.0)), 1),
                air_util_tx=round(max(0.0, esc.AIRE_TX_PCT + self._rng.gauss(0, 0.2)), 2),
            )
        # Posición según SIS-UBI-01 (los chequeos van cada T_mín).
        e, nn = self._utm(n, t)
        if n.ultima_pos is not None:
            ue, un, ut = n.ultima_pos
            transcurrido = (t - ut).total_seconds()
            if hypot(e - ue, nn - un) <= self._e.d_mov_m and transcurrido < self._e.t_reposo_s:
                return None
        n.ultima_pos = (e, nn, t)
        return self._evento(n, TipoEvento.POS, t, posicion=True, alt_m=self._escena_cfg.altitud_m)

    # --- Fuente de eventos ----------------------------------------------------------------

    @property
    def conectada(self) -> bool:
        return self._conectada

    @property
    def t0(self) -> datetime:
        return self._t0

    @property
    def cursor(self) -> datetime:
        return self._cursor

    def eventos_hasta(self, t: datetime) -> list[EventoRadio]:
        """Los paquetes que llegan al gateway hasta `t`, en orden. Con el gateway cortado, se pierden."""
        salida = []
        while self._cola and self._cola[0][0] <= t:
            ts, _, node_id, accion, carga = heapq.heappop(self._cola)
            n = self._nodos[node_id]
            ev = carga if accion == "evento" else self._periodico(n, accion, ts)
            if ev is not None and self._conectada:
                salida.append(ev)
        self._cursor = max(self._cursor, t)
        return salida

    async def ejecutar(self, cola: asyncio.Queue[EventoRadio]) -> None:
        while True:
            for e in self.eventos_hasta(self._reloj()):
                cola.put_nowait(e)
            await asyncio.sleep(PASO_S)

    async def sembrar(self, bd: BaseDatos) -> int | None:
        """Registra los equipos y, si corresponde, abre el incidente con sus asignaciones y
        cuadrillas a las horas del escenario. Devuelve el id del incidente."""
        perfil = PERFIL_ESCENARIO
        async with bd.escribir() as tx:
            for b in (*esc.BOMBEROS, esc.TARDIO):
                await personal.registrar_dispositivo(
                    tx, b.etiqueta, "wearable", self._inicio, node_id=esc.node_id_de(b.etiqueta), hw_version="sim"
                )
            for i in esc.INFRAESTRUCTURA:
                await personal.registrar_dispositivo(
                    tx, i.etiqueta, i.tipo, self._inicio, node_id=esc.node_id_de(i.etiqueta), hw_version="sim"
                )
            if not self._con_incidente:
                return None
            inc = await incidentes.abrir(
                tx,
                nombre=self._escena_cfg.nombre_incidente,
                tipo=esc.TIPO_INCIDENTE,
                modo_sombra=esc.MODO_SOMBRA,
                t_zona_min=esc.T_ZONA_MIN,
                t_rastro=esc.T_RASTRO,
                ts=self._inicio,
                perfil=perfil,
            )
            bombero_de: dict[str, int] = {}
            for b in esc.BOMBEROS:
                bombero_de[b.etiqueta] = await personal.crear_bombero(tx, b.nombre)
                await incidentes.asignar(
                    tx,
                    incidente_id=inc,
                    bombero_id=bombero_de[b.etiqueta],
                    dispositivo_id=b.etiqueta,
                    ts=self._enlace,
                    perfil=perfil,
                )
            # Las cuadrillas se arman al enlazar, en el orden de la maqueta (D57), y cada una sale
            # cuando el CI la despliega (D56), a la hora de la escena.
            cuadrilla_de: dict[str, int] = {}
            for c in esc.CUADRILLAS:
                miembros = [c.lider, *(b.etiqueta for b in esc.BOMBEROS if b.cuadrilla == c.codigo and b.etiqueta != c.lider)]
                cuadrilla_de[c.codigo] = await cuadrillas.crear(
                    tx,
                    incidente_id=inc,
                    nombre=c.codigo,
                    miembros=[bombero_de[m] for m in miembros],
                    lider_bombero_id=bombero_de[c.lider],
                    tarea=c.tarea,
                    ts=self._enlace,
                    perfil=perfil,
                )
            for c in sorted(esc.CUADRILLAS, key=lambda c: -c.desplegada_s):
                await cuadrillas.desplegar(tx, cuadrilla_de[c.codigo], ts=self._t0 - self._s(c.desplegada_s), perfil=perfil)
            return inc

    # --- Inyecciones (A18; /api/demo/* desde P3) ------------------------------------------

    def _mayday(self, n: _Nodo, t: datetime) -> int:
        n.mayday_id = self._rng.randint(0, UINT32_MAX)  # D50: aleatorio por activación
        n.mayday_desde = t
        for retraso, saltos in ((0.0, n.hops), (RETRASO_COPIA_S, n.hops + 1)):  # directo + respaldo (D28)
            ts = t + self._s(retraso)
            ev = self._evento(n, TipoEvento.MAYDAY, ts, posicion=True, mayday_id=n.mayday_id, n_envio=0)
            self._programar(ts, n, "evento", _con_saltos(ev, saltos))
        return n.mayday_id

    def mayday(self, etiqueta: str) -> int:
        """El bombero activa un mayday (SIS-UI-04). Devuelve su mayday_id."""
        return self._mayday(self._por_etiqueta(etiqueta), self._cursor)

    def cancelar(self, etiqueta: str) -> int:
        """El bombero cancela su mayday activo (SIS-UI-06): misma vía y mismo id (D28, D50)."""
        n = self._por_etiqueta(etiqueta)
        if n.mayday_id is None:
            raise ValueError(f"{etiqueta} no tiene un mayday activo")
        mayday_id, t = n.mayday_id, self._cursor
        for retraso, saltos in ((0.0, n.hops), (RETRASO_COPIA_S, n.hops + 1)):
            ts = t + self._s(retraso)
            ev = self._evento(n, TipoEvento.CANCELACION, ts, posicion=True, mayday_id=mayday_id, n_envio=0)
            self._programar(ts, n, "evento", _con_saltos(ev, saltos))
        n.mayday_id = n.mayday_desde = None
        return mayday_id

    def cancelacion_antes_que_mayday(self, etiqueta: str) -> int:
        """Llega la cancelación y después una copia atrasada de su mayday (regla 4 y luego 2 de D50)."""
        n = self._por_etiqueta(etiqueta)
        mayday_id, t = self._rng.randint(0, UINT32_MAX), self._cursor
        cancelacion = self._evento(n, TipoEvento.CANCELACION, t, posicion=True, mayday_id=mayday_id, n_envio=0)
        self._programar(t, n, "evento", cancelacion)
        atrasado = t + self._s(RETRASO_MAYDAY_ATRASADO_S)
        mayday = self._evento(n, TipoEvento.MAYDAY, atrasado, posicion=True, mayday_id=mayday_id, n_envio=0)
        self._programar(atrasado, n, "evento", mayday)
        return mayday_id

    def inmovil(self, etiqueta: str) -> None:
        """El wearable cumple T_inmóvil sin moverse y envía la alerta (SIS-CON-03)."""
        n, t = self._por_etiqueta(etiqueta), self._cursor
        n.detenido_desde = t - self._s(self._e.t_inmovil_s)
        self._programar(t, n, "evento", self._inmovilidad(n, t))

    def mover(self, etiqueta: str) -> None:
        """El bombero vuelve a moverse: el próximo latido informa "en movimiento" (E4)."""
        n = self._por_etiqueta(etiqueta)
        if n.detenido_desde is not None:
            # Retoma desde donde quedó: la base pasa a ser el punto donde se detuvo.
            e, nn = self._utm(n, self._cursor)
            n.base = n.pm = (e, nn)
            n.salida, n.detenido_desde, n.ref_patrulla = None, None, self._cursor

    def termica(self, etiqueta: str, temp_c: float) -> None:
        """La temperatura interna supera U_term (SIS-CON-06): alerta y lecturas altas hasta enfriar."""
        n, t = self._por_etiqueta(etiqueta), self._cursor
        n.temp_forzada = temp_c
        self._programar(t, n, "evento", self._evento(n, TipoEvento.TERMICA, t, temp_c=temp_c))

    def enfriar(self, etiqueta: str) -> None:
        """La temperatura vuelve a la normal: la alerta termina con la próxima lectura (D53)."""
        self._por_etiqueta(etiqueta).temp_forzada = None

    def reiniciar(self, etiqueta: str) -> None:
        """Simula el reinicio de un wearable: contador vuelve a 0 y numero_servicio se borra (0)."""
        n, t = self._por_etiqueta(etiqueta), self._cursor
        n.contador = 0
        ev = self._evento(
            n,
            TipoEvento.LATIDO,
            t,
            modo=n.modo,
            estado_local=self._estado_local(n, t) if n.modo is Modo.WEARABLE else EstadoLocal.SIN_DATO,
            contador=0,
            tiene_clave_gw=n.tiene_clave_gw,
            mayday_id=n.mayday_id,
            temp_c=round(n.temp_c, 1),
            numero_servicio=None,
        )
        n.contador = 1
        self._programar(t, n, "evento", ev)

    def nodo_tardio(self) -> str:
        """LB-21 llega al PM encendido y sin enlazar (SW-ASG-05), con batería baja."""
        b = esc.TARDIO
        if any(n.etiqueta == b.etiqueta for n in self._nodos.values()):
            return b.etiqueta
        self._activar(self._nodo_bombero(b, None), self._cursor)
        return b.etiqueta

    def nodo_no_identificado(self) -> int:
        """Un node_id que no está registrado empieza a reportar (D47)."""
        nid = esc.NO_IDENTIFICADO_NODE_ID
        if nid not in self._nodos:
            pos_no_id = self._mover(esc.NO_IDENTIFICADO_UTM)
            n = _Nodo(
                etiqueta=None,
                node_id=nid,
                modo=Modo.WEARABLE,
                base=pos_no_id,
                pm=pos_no_id,
                salida=None,
                patrulla_m=10,
                bat0=55,
                descarga_pct_h=esc.DESCARGA_WEARABLE_PCT_H,
                temp_c=38,
                rssi=-97,
                snr=2.0,
                hops=2,
                t_tel_s=self._e.t_tel_wearable_s,
                tiene_clave_gw=False,
            )
            self._activar(n, self._cursor)
        return nid

    def mayday_no_identificado(self) -> int:
        """El nodo no identificado activa un mayday (D47: se gestiona igual)."""
        return self._mayday(self._nodos[self.nodo_no_identificado()], self._cursor)

    def cortar_gateway(self) -> None:
        """Se pierde la conexión USB con el gateway (SIS-INT-03): los paquetes no llegan."""
        self._conectada = False

    def reconectar_gateway(self) -> None:
        self._conectada = True


def _con_saltos(e: EventoRadio, hops: int) -> EventoRadio:
    return replace(e, hops=hops)
