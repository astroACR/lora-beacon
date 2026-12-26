"""Motor de estados (SW-CON-03, T1.3): funciones puras, sin E/S y con reloj inyectado.

Dos pasos:
1. `aplicar(nodo, evento, p)`: acumula lo que se sabe de un nodo a partir de sus paquetes. No lee
   el reloj: usa las horas del evento.
2. `calcular(nodo, alarmas, p, ahora)`: el estado que se muestra en ese instante.

Reglas (docs/plan-prototipo-ci.md, sección 5; Anexo F de la ERS):
* E1. Cualquier paquete del nodo renueva su último contacto.
* E2 (D42). SIN REPORTE al cumplirse K_latido × T_latido + T_gracia sin ningún paquete. La edad
  del último contacto se informa desde el primer segundo (SIS-CON-01). Un nodo del que nunca llegó
  un paquete está SIN REPORTE desde el primer momento (D54).
* E3 (D43, D126). Se muestra la condición de mayor prioridad: mayday > cancelado por bombero > inmóvil >
  apagado térmico > sin reporte > batería baja > OK. Las demás quedan como insignias.
* E4. La inmovilidad empieza con el mensaje de inmovilidad (SIS-CON-03) o, como respaldo, con un
  latido que informa el estado local "inmóvil" (D55). Termina con un latido "en movimiento" o con
  una posición nueva a más de D_mov de la que tenía al empezar.
* E5 (D31). El mayday nunca cambia por el paso del tiempo: lo que se ve sale de la alarma, que
  solo cambia al reconocerla, por la cancelación del bombero o al cerrarla con "Confirmado por".
* Apagado térmico (D118, D125, D126): vigente desde el aviso "apagado térmico" del nodo hasta que
  llegue cualquier otro paquete suyo (volvió a encender). Es un aviso, no un mayday. La temperatura
  ya no viaja por radio (D125), así que no hay alerta térmica por umbral.
* Batería baja (SIS-CON-07): vigente mientras la última batería informada esté bajo B_baja.

Horas: el motor usa la hora de recepción en el servidor (ts_rx) para el contacto, la posición y
la inmovilidad, no la hora del nodo. Sin internet, el reloj de la laptop puede no coincidir con
la hora GNSS de los nodos, y mezclar los dos relojes daría edades negativas o falsas. Inf.
La única hora del nodo que se usa es una diferencia medida en su propio reloj: la antigüedad de
la "última posición conocida" del mayday y la cancelación al enviarla (hora de envío − hora del
fix, D62), que se resta de la hora de recepción (D67). Sin una de las dos horas, la antigüedad es
desconocida.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from enum import StrEnum

from .. import config
from ..db.modelos import Alarma, TipoEvento
from ..geo.distancia import distancia_m
from ..ingest.modelo import EventoRadio
from ..ingest.puerto_privado import EstadoLocal, Modo

# Meshtastic informa battery_level = 101 cuando el nodo tiene alimentación externa (PV: confirmar
# en el firmware 2.7.26; Anexo H.1). No es un parámetro: es un valor del protocolo.
BATERIA_ALIMENTACION_EXTERNA = 101


@dataclass(frozen=True)
class ParamsMotor:
    """Los parámetros de la tabla 4.1 que usa el motor (config/parametros.toml)."""

    t_latido_s: int
    k_latido: int
    t_gracia_s: int
    d_mov_m: float
    b_baja_pct: int

    @classmethod
    def desde(cls, p: config.Parametros) -> ParamsMotor:
        e = p.estados
        return cls(
            t_latido_s=e.t_latido_s,
            k_latido=e.k_latido,
            t_gracia_s=e.t_gracia_s,
            d_mov_m=e.d_mov_m,
            b_baja_pct=e.b_baja_pct,
        )

    @property
    def umbral_sin_reporte_s(self) -> int:
        """D42: K_latido × T_latido + T_gracia (135 s con los valores iniciales)."""
        return self.k_latido * self.t_latido_s + self.t_gracia_s


class Estado(StrEnum):
    MAYDAY = "mayday"
    CANCELADO_BOMBERO = "cancelado_bombero"
    INMOVIL = "inmovil"
    APAGADO_TERMICO = "apagado_termico"  # D126 (antes "termica", D43)
    SIN_REPORTE = "sin_reporte"
    BATERIA_BAJA = "bateria_baja"
    OK = "ok"
    SIN_EQUIPO = "sin_equipo"  # D93: personal nominal sin wearable (no cuenta como OK RF)


# D43: de mayor a menor prioridad. OK es la ausencia de condiciones.
PRIORIDAD: tuple[Estado, ...] = (
    Estado.MAYDAY,
    Estado.CANCELADO_BOMBERO,
    Estado.INMOVIL,
    Estado.APAGADO_TERMICO,
    Estado.SIN_REPORTE,
    Estado.BATERIA_BAJA,
)


class EstadoAlarma(StrEnum):
    """Estado de una alarma de mayday para su banner (D31, D44)."""

    ACTIVA = "activa"
    RECONOCIDA = "reconocida"
    CANCELADA = "cancelada"  # cancelada por el bombero; sigue abierta hasta "Emergencia superada"
    CERRADA = "cerrada"


def estado_alarma(a: Alarma) -> EstadoAlarma:
    if a.ts_cierre is not None:
        return EstadoAlarma.CERRADA
    if a.ts_cancelacion is not None:
        return EstadoAlarma.CANCELADA
    if a.ts_ack is not None:
        return EstadoAlarma.RECONOCIDA
    return EstadoAlarma.ACTIVA


@dataclass(frozen=True)
class Posicion:
    lat: float
    lon: float
    alt_m: float | None
    ts: datetime | None  # recepción en el servidor; None = antigüedad desconocida


@dataclass(frozen=True)
class EstadoNodo:
    """Lo que se sabe de un nodo (por node_id) a partir de sus paquetes."""

    node_id: int
    primer_contacto: datetime | None = None  # SIS-CON-04 (llegada)
    ultimo_contacto: datetime | None = None  # E1
    posicion: Posicion | None = None
    bat_pct: int | None = None
    temp_c: float | None = None
    temp_ambiente_c: float | None = None
    inmovil_desde: datetime | None = None
    ref_inmovil: Posicion | None = None  # posición al empezar la inmovilidad (E4)
    apagado_termico_ts: datetime | None = None  # D126: aviso recibido y sin paquetes posteriores
    # Último latido (PROVISORIO)
    modo: Modo | None = None
    estado_local: EstadoLocal | None = None
    contador: int | None = None
    tiene_clave_gw: bool | None = None
    numero_servicio: int | None = None
    ultimo_reinicio: datetime | None = None
    latido_sin_mayday_ts: datetime | None = None  # D100: aviso si llega mayday_activo=0 con alarma abierta
    # Último paquete recibido y telemetría de radio (SIS-DAT-03, SIS-RAD-03)
    rssi: int | None = None
    snr: float | None = None
    hops: int | None = None
    channel_utilization: float | None = None
    air_util_tx: float | None = None


def aplicar(n: EstadoNodo | None, e: EventoRadio, p: ParamsMotor) -> EstadoNodo:
    """El nodo después de recibir `e`. Los eventos se aplican en orden de llegada."""
    if n is None:
        n = EstadoNodo(node_id=e.node_id)
    if n.node_id != e.node_id:
        raise ValueError(f"evento de {e.node_id} aplicado al nodo {n.node_id}")
    cambios: dict[str, object] = {
        # E1: cualquier paquete renueva el último contacto.
        "ultimo_contacto": e.ts_rx if n.ultimo_contacto is None else max(n.ultimo_contacto, e.ts_rx),
        "primer_contacto": e.ts_rx if n.primer_contacto is None else min(n.primer_contacto, e.ts_rx),
    }
    for campo in ("rssi", "snr", "hops", "bat_pct", "temp_c", "temp_ambiente_c", "channel_utilization", "air_util_tx"):
        v = getattr(e, campo)
        if v is not None:
            cambios[campo] = v

    inmovil_desde, ref = n.inmovil_desde, n.ref_inmovil
    posicion = n.posicion

    if e.tiene_posicion:
        assert e.lat is not None and e.lon is not None
        if e.tipo is TipoEvento.POS:
            posicion = Posicion(e.lat, e.lon, e.alt_m, e.ts_rx)
            # E4: una posición nueva a más de D_mov de la del inicio termina la inmovilidad. Si la
            # inmovilidad empezó sin posición conocida, la primera que llega pasa a ser la referencia.
            if inmovil_desde is not None:
                if ref is None:
                    ref = posicion
                elif distancia_m(ref.lat, ref.lon, posicion.lat, posicion.lon) > p.d_mov_m:
                    inmovil_desde, ref = None, None
        else:
            # "Última posición conocida" del mayday o la cancelación (B2, D51, D100). Con hora del fix
            # (D62) se ubica en el reloj del servidor (D67); si ts_tx == 0 (ts is None), igualmente
            # reemplaza una posición previa que ya superó el umbral de sin reporte (D100).
            ts = hora_del_fix(e)
            previa_vieja = (
                posicion is not None
                and posicion.ts is not None
                and (e.ts_rx - posicion.ts).total_seconds() >= p.umbral_sin_reporte_s
            )
            if posicion is None or (ts is not None and (posicion.ts is None or ts > posicion.ts)) or (ts is None and previa_vieja):
                posicion = Posicion(e.lat, e.lon, e.alt_m, ts)

    # D126: el aviso de apagado por calor vale hasta el próximo paquete del nodo, sea cual sea.
    cambios["apagado_termico_ts"] = e.ts_rx if e.tipo is TipoEvento.APAGADO_TERMICO else None

    if e.tipo is TipoEvento.MAYDAY:
        cambios["latido_sin_mayday_ts"] = None
    elif e.tipo is TipoEvento.LATIDO:
        if e.contador is not None and n.contador is not None and e.contador < n.contador:
            cambios["ultimo_reinicio"] = e.ts_rx
        cambios["latido_sin_mayday_ts"] = e.ts_rx if e.mayday_id is None else None
        for campo in ("modo", "estado_local", "contador", "tiene_clave_gw"):
            v = getattr(e, campo)
            if v is not None:
                cambios[campo] = v
        if e.numero_servicio is not None:
            cambios["numero_servicio"] = e.numero_servicio
        if e.estado_local is EstadoLocal.MOVIMIENTO:
            inmovil_desde, ref = None, None  # E4
        elif e.estado_local is EstadoLocal.INMOVIL and inmovil_desde is None:
            inmovil_desde, ref = e.ts_rx, posicion  # D55: respaldo si se perdió el aviso
    elif e.tipo is TipoEvento.INMOVIL and inmovil_desde is None:
        inmovil_desde, ref = e.ts_rx, posicion  # SIS-CON-03

    cambios.update(posicion=posicion, inmovil_desde=inmovil_desde, ref_inmovil=ref)
    return replace(n, **cambios)  # type: ignore[arg-type]


def hora_del_fix(e: EventoRadio) -> datetime | None:
    """La hora del fix de la última posición del mayday o la cancelación, en el reloj del servidor
    (D67): hora de recepción − (hora de envío − hora del fix). La diferencia se mide entera en el reloj
    del nodo, así que un desfase entre la laptop y el GNSS no la altera. None si falta una de las dos
    horas del nodo o si la diferencia es negativa (reloj del nodo inconsistente)."""
    if e.ts_fix is None or e.ts_tx is None:
        return None
    antiguedad = e.ts_tx - e.ts_fix
    if antiguedad < timedelta(0):
        return None
    return e.ts_rx - antiguedad


def reconstruir(eventos: Iterable[EventoRadio], p: ParamsMotor) -> dict[int, EstadoNodo]:
    """Los nodos después de aplicar `eventos` en orden (al arrancar, desde la tabla evento)."""
    nodos: dict[int, EstadoNodo] = {}
    for e in eventos:
        nodos[e.node_id] = aplicar(nodos.get(e.node_id), e, p)
    return nodos


@dataclass(frozen=True)
class EstadoCalculado:
    estado: Estado  # el que se muestra (D43)
    condiciones: frozenset[Estado]  # todas las vigentes, incluido `estado` (vacío si es OK)
    edad_contacto_s: float | None  # SIS-CON-01; None = nunca reportó
    edad_posicion_s: float | None  # SIS-UBI-02 (A8); None = sin posición o antigüedad desconocida
    alimentacion_externa: bool  # bat_pct = 101 (PV)

    @property
    def insignias(self) -> tuple[Estado, ...]:
        """Condiciones secundarias, en orden de prioridad (D43)."""
        return tuple(c for c in PRIORIDAD if c in self.condiciones and c is not self.estado)


def _edad(desde: datetime | None, ahora: datetime) -> float | None:
    return None if desde is None else max(0.0, (ahora - desde).total_seconds())


def calcular(n: EstadoNodo | None, alarmas: Iterable[Alarma], p: ParamsMotor, ahora: datetime) -> EstadoCalculado:
    """Estado de un nodo en el instante `ahora`.

    `alarmas`: las alarmas de mayday de ese equipo; las cerradas no cuentan (E5)."""
    if ahora.utcoffset() is None:
        raise ValueError("ahora debe traer zona horaria")
    condiciones: set[Estado] = set()

    abiertas = [a for a in alarmas if a.abierta]
    if any(a.ts_cancelacion is None for a in abiertas):
        condiciones.add(Estado.MAYDAY)  # activa o reconocida: reconocer no la cierra (SIS-CON-11)
    if any(a.ts_cancelacion is not None for a in abiertas):
        condiciones.add(Estado.CANCELADO_BOMBERO)  # SIS-CON-10

    edad_contacto = _edad(None if n is None else n.ultimo_contacto, ahora)
    if edad_contacto is None or edad_contacto >= p.umbral_sin_reporte_s:
        condiciones.add(Estado.SIN_REPORTE)  # SIS-CON-01, D42, D54

    externa = False
    if n is not None:
        if n.inmovil_desde is not None:
            condiciones.add(Estado.INMOVIL)  # SIS-CON-03
        if n.apagado_termico_ts is not None:
            condiciones.add(Estado.APAGADO_TERMICO)  # D126
        if n.bat_pct is not None:
            externa = n.bat_pct >= BATERIA_ALIMENTACION_EXTERNA
            if n.bat_pct < p.b_baja_pct:
                condiciones.add(Estado.BATERIA_BAJA)  # SIS-CON-07

    estado = next((c for c in PRIORIDAD if c in condiciones), Estado.OK)
    edad_posicion = None
    if n is not None and n.posicion is not None:
        edad_posicion = _edad(n.posicion.ts, ahora)
    return EstadoCalculado(estado, frozenset(condiciones), edad_contacto, edad_posicion, externa)


def alarmas_de(
    alarmas: Iterable[Alarma], *, dispositivo_id: str | None = None, node_id: int | None = None
) -> list[Alarma]:
    """Las alarmas de un equipo: las que ya tienen su etiqueta o vienen de su node_id actual."""
    return [
        a
        for a in alarmas
        if (dispositivo_id is not None and a.dispositivo_id == dispositivo_id)
        or (node_id is not None and a.node_id == node_id and (a.dispositivo_id is None or a.dispositivo_id == dispositivo_id))
    ]

