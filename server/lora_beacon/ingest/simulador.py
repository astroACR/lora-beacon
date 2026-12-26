"""Simulador de la red: 20 bomberos, 2 repetidores y el gateway con el escenario de la maqueta.

Es una fuente de eventos como el adaptador serie (P8): entrega EventoRadio a la misma cola, así que
lo que simula pasa por la ingesta y el motor de verdad (A18). Los paquetes respetan los tiempos de
config/parametros.toml: latido cada T_latido con la batería (Formato 2, D99 y D123: ya no hay T_tel), posición según SIS-UBI-01
(al moverse más de D_mov con al menos T_mín entre posiciones, o cada T_reposo) e inmovilidad tras
T_inmóvil sin moverse. El gateway no emite latido por radio: entrega sus métricas locales por USB
cada T_USB_GW_S, como el adaptador serie (D123). Los campos siguen los mensajes propios (D62): la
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
from math import cos, hypot, pi, sin, tau
from typing import TYPE_CHECKING

import utm

from .. import config
from ..db import BaseDatos, cuadrillas, cuerpo_xlsx, incidentes, padron, personal
from ..db.modelos import Perfil, TipoEvento
from . import escenario_maqueta as esc
from .modelo import UINT32_MAX, EventoRadio
from .puerto_privado import EstadoLocal, Modo

if TYPE_CHECKING:
    from ..engine.foto import Foto

# Cada cuánto avanza el simulador en tiempo real. Menor que el plazo de SIS-CON-01 (5 s).
PASO_S = 1.0
# Cada cuánto el adaptador serie lee las métricas locales del gateway por USB (serial_meshtastic).
T_USB_GW_S = 15.0
# Retraso entre la copia directa del mayday y la de difusión de respaldo (D28), y entre una
# cancelación y la copia atrasada de su mayday (regla 4 de D50).
RETRASO_COPIA_S = 1.5
RETRASO_MAYDAY_ATRASADO_S = 5.0
# Las acciones del escenario (abrir el incidente, enlazar, armar cuadrillas) las hace el CI.
PERFIL_ESCENARIO = Perfil.CI

Reloj = Callable[[], datetime]

_ANGULO_AUREO = 2.399963229728653  # ~137.5°: reparte waypoints sin patrón circular


def _hash01(semilla: int, *valores: int) -> float:
    """Número determinista en [0, 1) a partir de la semilla y enteros de entrada."""
    h = (semilla + 0x9E37_79B9_7F4A_7C15) & 0xFFFF_FFFF_FFFF_FFFF
    for v in valores:
        h ^= (v + 0x9E37_79B9_7F4A_7C15 + ((h << 6) & 0xFFFF_FFFF_FFFF_FFFF) + (h >> 2))
        h &= 0xFFFF_FFFF_FFFF_FFFF
    h = ((h ^ (h >> 30)) * 0xBF58_476D_1CE4_E5B9) & 0xFFFF_FFFF_FFFF_FFFF
    h = ((h ^ (h >> 27)) * 0x94D0_49BB_1331_11EB) & 0xFFFF_FFFF_FFFF_FFFF
    h ^= h >> 31
    return (h & 0x1F_FFFF_FFFF_FFFF) / float(1 << 53)


@dataclass
class _Nodo:
    etiqueta: str | None  # None: nodo no registrado
    node_id: int
    modo: Modo
    sector_incidente: tuple[float, float]  # UTM en el sector de trabajo
    pos_pm: tuple[float, float]  # UTM de descanso/espera cerca del PM
    origen: tuple[float, float]  # UTM donde partió el traslado vigente
    destino: tuple[float, float]  # UTM hacia donde se dirige o donde opera actualmente
    inicio_traslado: datetime  # instante en que parte el traslado vigente
    en_incidente: bool  # True: desplegado (hacia/en incidente); False: replegado o sin cuadrilla (PM)
    cuadrilla_actual: str | None
    cuadrilla_origen: str | None
    radio_trabajo_m: float  # radio de movimientos dinámicos en el incidente (0 = fijo)
    radio_pm_m: float  # radio de movimientos dinámicos en el PM (0 = fijo)
    bat0: float  # batería en t0
    descarga_pct_h: float
    temp_c: float
    rssi: int | None
    snr: float | None
    hops: int
    activo_desde: datetime | None = None
    silencio_desde: datetime | None = None
    detenido_desde: datetime | None = None
    temp_forzada: float | None = None
    mayday_id: int | None = None
    mayday_desde: datetime | None = None
    contador: int = 0
    ultima_pos: tuple[float, float, datetime] | None = None
    tiene_clave_gw: bool | None = None
    sesion_local: int = 0  # cambia al cambiar de objetivo para variar la trayectoria local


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
        self._semilla = semilla
        self._rng = random.Random(semilla)
        self._pm_utm = self._escena_cfg.pm_utm
        self._sectores_cuadrilla: dict[str, tuple[float, float]] = {
            c.codigo: self._mover(c.sector_utm) for c in esc.CUADRILLAS
        }
        self._conectada = True
        self.confirmaciones: list[int] = []  # mayday_id confirmados por el servidor (D99)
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

    def _pos_pm_para(self, node_id: int, cuadrilla: str | None) -> tuple[float, float]:
        """Punto de descanso/espera cerca del PM, repartido por cuadrilla para no apilar marcadores."""
        ang_base = {
            "C1": 2.4,   # noroeste del PM
            "C2": 0.7,   # noreste del PM
            "C3": -0.7,  # sureste del PM
            "C4": 3.2,   # oeste del PM
            None: -2.1,  # sur/suroeste del PM (sin cuadrilla)
        }.get(cuadrilla, _hash01(self._semilla, node_id, 901) * tau)
        ang = ang_base + (_hash01(self._semilla, node_id, 902) - 0.5) * 0.9
        dist = 12.0 + _hash01(self._semilla, node_id, 903) * 16.0
        return (self._pm_utm[0] + dist * cos(ang), self._pm_utm[1] + dist * sin(ang))

    def _sector_para_cuadrilla(self, nombre: str | None, cuadrilla_id: int | None, node_id: int) -> tuple[float, float]:
        """Punto de trabajo en el incidente para un bombero de una cuadrilla dada."""
        if nombre is not None and nombre in self._sectores_cuadrilla:
            centro = self._sectores_cuadrilla[nombre]
        else:
            idx = (cuadrilla_id or node_id) % len(esc.SECTORES_INCIDENTE_UTM)
            centro = self._mover(esc.SECTORES_INCIDENTE_UTM[idx])
        ang = _hash01(self._semilla, node_id, cuadrilla_id or 0, 911) * tau
        dist = 18.0 + _hash01(self._semilla, node_id, cuadrilla_id or 0, 912) * 24.0
        return (centro[0] + dist * cos(ang), centro[1] + dist * sin(ang))

    def _crear_escenario(self) -> None:
        salida = {
            c.codigo: self._t0 - self._s(c.desplegada_s)
            for c in esc.CUADRILLAS
            if c.desplegada_s is not None
        }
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
                sector_incidente=pos,
                pos_pm=pos,
                origen=pos,
                destino=pos,
                inicio_traslado=self._inicio,
                en_incidente=False,
                cuadrilla_actual=None,
                cuadrilla_origen=None,
                radio_trabajo_m=0.0,
                radio_pm_m=0.0,
                bat0=i.bat_pct,
                descarga_pct_h=0 if i.bat_pct > 100 else esc.DESCARGA_REPETIDOR_PCT_H,
                temp_c=30,
                rssi=i.rssi,
                snr=i.snr,
                hops=i.hops,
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
        nid = esc.node_id_de(b.etiqueta)
        sector = self._mover(b.utm) if b.cuadrilla is not None else self._sector_para_cuadrilla(None, None, nid)
        pos_pm = self._pos_pm_para(nid, b.cuadrilla)
        desplegado = salida is not None
        radio_trabajo = float(b.patrulla_m) if b.patrulla_m > 0 else esc.RADIO_TRABAJO_INCIDENTE_M
        radio_pm = esc.RADIO_DESCANSO_PM_M
        if desplegado:
            # Continuidad exacta al instante `salida`: parte desde donde estaba moviéndose en el PM.
            ox, oy = self._offset_local_raw(nid, 0, (salida - self._inicio).total_seconds(), radio_pm, 0.45, 100.0)
            origen = (pos_pm[0] + ox, pos_pm[1] + oy)
            destino = sector
            inicio_traslado = salida
        else:
            origen = pos_pm
            destino = pos_pm
            inicio_traslado = self._inicio
        n = _Nodo(
            etiqueta=b.etiqueta,
            node_id=nid,
            modo=Modo.WEARABLE,
            sector_incidente=sector,
            pos_pm=pos_pm,
            origen=origen,
            destino=destino,
            inicio_traslado=inicio_traslado,
            en_incidente=desplegado,
            cuadrilla_actual=b.cuadrilla,
            cuadrilla_origen=b.cuadrilla,
            radio_trabajo_m=radio_trabajo,
            radio_pm_m=radio_pm,
            bat0=b.bat_pct,
            descarga_pct_h=esc.DESCARGA_WEARABLE_PCT_H,
            temp_c=b.temp_c,
            rssi=b.rssi,
            snr=b.snr,
            hops=b.hops,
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
            primera_tel = desde
            primera_pos = desde if n.etiqueta is not None else desde + self._s(self._rng.uniform(5.0, self._e.t_min_s))
        else:
            ultimo = self._t0 - self._s(latido_hace_s)
            vueltas = (ultimo - desde).total_seconds() // t_latido
            primero = ultimo - self._s(vueltas * t_latido)
            primera_tel = desde + self._s(self._rng.uniform(0, T_USB_GW_S))
            primera_pos = desde + self._s(self._rng.uniform(0, self._e.t_min_s))
        # D123: el gateway no emite latido periódico; solo el anuncio de presencia (D99, SW-INT-04, como
        # `anunciar_gateway` del adaptador serie) y luego sus métricas locales por USB.
        self._programar(primero, n, "latido")
        if n.modo is Modo.GATEWAY:
            self._programar(primera_tel, n, "tel")
        # Posición según SIS-UBI-01. La infraestructura también emite su GNSS (D46, rama "si el
        # firmware la emite"; decisión del autor en P6 para probar SW-UI-05 en el demo): como no se
        # mueve, solo cada T_reposo. El mapa usa la del gateway como PM mientras no se marque a mano
        # (D76, P7).
        self._programar(primera_pos, n, "pos")

    def _programar(self, ts: datetime, n: _Nodo, accion: str, carga: EventoRadio | None = None) -> None:
        heapq.heappush(self._cola, (ts, next(self._seq), n.node_id, accion, carga))

    # --- Modelo de cada nodo --------------------------------------------------------------

    def _waypoint(self, node_id: int, sesion: int, idx: int, radio: float) -> tuple[float, float]:
        """Punto determinista dentro del radio de trabajo/descanso, evitando trayectorias circulares."""
        if idx <= 0 or radio <= 0:
            return (0.0, 0.0)
        ang_0 = _hash01(self._semilla, node_id, sesion, 1) * tau
        jitter = (_hash01(self._semilla, node_id, sesion, idx * 3 + 10) - 0.5) * 1.1
        ang = ang_0 + idx * _ANGULO_AUREO + jitter
        r = radio * (0.45 + 0.55 * _hash01(self._semilla, node_id, sesion, idx * 3 + 11))
        return (r * cos(ang), r * sin(ang))

    def _offset_local_raw(
        self, node_id: int, sesion: int, dt: float, radio: float, pausa_frac: float, ciclo_base: float
    ) -> tuple[float, float]:
        """Desplazamiento orgánico con pausas y tramos curvos cortos alrededor del punto objetivo."""
        if radio <= 0 or dt <= 0:
            return (0.0, 0.0)
        ciclo = ciclo_base + _hash01(self._semilla, node_id, sesion, 0) * (ciclo_base * 0.35)
        k = int(dt // ciclo)
        u = (dt - k * ciclo) / ciclo
        p0 = self._waypoint(node_id, sesion, k, radio)
        if u < pausa_frac:
            return p0
        p1 = self._waypoint(node_id, sesion, k + 1, radio)
        f = (u - pausa_frac) / (1.0 - pausa_frac)
        s = f * f * (3.0 - 2.0 * f)  # smoothstep: arranque y frenada naturales
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        curva = (_hash01(self._semilla, node_id, sesion, k * 3 + 12) - 0.5) * 0.35 * sin(pi * f)
        return (p0[0] + dx * s - dy * curva, p0[1] + dy * s + dx * curva)

    def _utm(self, n: _Nodo, t: datetime) -> tuple[float, float]:
        if n.detenido_desde is not None and t > n.detenido_desde:
            t = n.detenido_desde
        if n.radio_trabajo_m <= 0 and n.radio_pm_m <= 0:
            return n.destino
        if t < n.inicio_traslado:
            # Historia previa al despliegue inicial: el bombero se mueve en el PM esperando órdenes.
            dt_pm = max(0.0, (t - self._inicio).total_seconds())
            ox, oy = self._offset_local_raw(n.node_id, 0, dt_pm, n.radio_pm_m, 0.45, 100.0)
            return (n.pos_pm[0] + ox, n.pos_pm[1] + oy)
        oe, on = n.origen
        de, dn = n.destino
        dx, dy = de - oe, dn - on
        dist = hypot(dx, dy)
        duracion = dist / esc.VELOCIDAD_TRASLADO_M_S if dist > 0 else 0.0
        dt_traslado = (t - n.inicio_traslado).total_seconds()
        if duracion > 0 and dt_traslado < duracion:
            avance = dt_traslado / duracion
            ux, uy = -dy / dist, dx / dist
            fase = _hash01(self._semilla, n.node_id, n.sesion_local, 7) * tau
            amplitud = min(14.0, dist * 0.06)
            desvio = sin(pi * avance) * sin(2.5 * pi * avance + fase) * amplitud
            return (oe + dx * avance + ux * desvio, on + dy * avance + uy * desvio)
        dt_local = max(0.0, dt_traslado - duracion)
        if n.en_incidente:
            ox, oy = self._offset_local_raw(n.node_id, n.sesion_local, dt_local, n.radio_trabajo_m, 0.30, 72.0)
        else:
            ox, oy = self._offset_local_raw(n.node_id, n.sesion_local, dt_local, n.radio_pm_m, 0.45, 100.0)
        return (de + ox, dn + oy)

    def sincronizar_foto(self, foto: Foto) -> None:
        """Sincroniza el destino de cada wearable con los despliegues y repliegues del CI."""
        pm_actual = self._escena_cfg.pm_utm
        if (
            foto.pm_manual is not None
            and foto.pm_manual.modo == "manual"
            and foto.pm_manual.lat is not None
            and foto.pm_manual.lon is not None
        ):
            e_pm, n_pm, _, _ = utm.from_latlon(foto.pm_manual.lat, foto.pm_manual.lon, force_zone_number=self._zona)
            pm_actual = (float(e_pm), float(n_pm))
        pm_cambio = hypot(pm_actual[0] - self._pm_utm[0], pm_actual[1] - self._pm_utm[1]) > 15.0
        if pm_cambio:
            self._pm_utm = pm_actual

        t = self._cursor
        for b in foto.bomberos:
            if b.node_id is None:
                continue
            n = self._nodos.get(b.node_id)
            if n is None or n.modo is not Modo.WEARABLE:
                continue
            desplegado = b.desplegado_desde is not None
            cambio_estado = desplegado != n.en_incidente
            cambio_cuadrilla = desplegado and b.cuadrilla != n.cuadrilla_actual
            if not cambio_estado and not cambio_cuadrilla and not (pm_cambio and not desplegado):
                continue
            if desplegado:
                if b.cuadrilla is not None and b.cuadrilla == n.cuadrilla_origen:
                    nuevo_destino = n.sector_incidente
                else:
                    nuevo_destino = self._sector_para_cuadrilla(b.cuadrilla, b.cuadrilla_id, n.node_id)
            else:
                nuevo_destino = self._pos_pm_para(n.node_id, b.cuadrilla)
                n.pos_pm = nuevo_destino
            pos_actual = self._utm(n, t)
            n.origen = pos_actual
            n.destino = nuevo_destino
            n.inicio_traslado = t
            n.en_incidente = desplegado
            n.cuadrilla_actual = b.cuadrilla
            n.sesion_local += 1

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
            if n.modo is not Modo.GATEWAY:
                self._programar(t + self._s(self._e.t_latido_s), n, "latido")
        elif accion == "tel":
            self._programar(t + self._s(T_USB_GW_S), n, "tel")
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
                bat_pct=self._bat(n, t),  # Formato 2 (D99): la batería viaja en el latido
            )
            n.contador += 1
            return ev
        if accion == "tel":
            bat = self._bat(n, t)
            return self._evento(  # métricas locales del gateway por USB (D123); sin temperatura (D61)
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

    def enviar_confirmacion_mayday(self, mayday_id: int) -> None:
        """Bajada de `Confirmacion` (D99, D111): en la demo el gateway siempre la recibe; queda anotada
        para que se vea que el servidor la envió (en la red real la recibe el wearable)."""
        self.confirmaciones.append(mayday_id)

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
            if await padron.obtener_cuerpo(tx) is None:
                analisis = await cuerpo_xlsx.analizar_xlsx(
                    cuerpo_xlsx.generar_plantilla_xlsx(ejemplo_penaflor=True), tx
                )
                await cuerpo_xlsx.aplicar_xlsx(tx, analisis, ts=self._inicio, perfil=perfil.value)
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
            for c in sorted(
                (c for c in esc.CUADRILLAS if c.desplegada_s is not None),
                key=lambda c: -c.desplegada_s,
            ):
                assert c.desplegada_s is not None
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
            # Retoma desde donde quedó sin saltar de posición.
            e, nn = self._utm(n, self._cursor)
            n.origen = (e, nn)
            n.inicio_traslado = self._cursor
            n.detenido_desde = None
            n.sesion_local += 1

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
                sector_incidente=pos_no_id,
                pos_pm=pos_no_id,
                origen=pos_no_id,
                destino=pos_no_id,
                inicio_traslado=self._cursor,
                en_incidente=True,
                cuadrilla_actual=None,
                cuadrilla_origen=None,
                radio_trabajo_m=22.0,
                radio_pm_m=15.0,
                bat0=55,
                descarga_pct_h=esc.DESCARGA_WEARABLE_PCT_H,
                temp_c=38,
                rssi=-97,
                snr=2.0,
                hops=2,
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
