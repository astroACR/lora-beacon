"""Mensajes propios del puerto privado: formato 1 (proto/lorabeacon.proto; D60, D61 y D62).

Toda la decodificación de los payloads del puerto privado vive en este módulo, y solo aquí.

* Puerto 300 (D60). Formato 1 (D62): un sobre `Paquete` con la versión del formato, la hora de
  envío (UTC en segundos; 0 = sin hora) y un solo cuerpo (mayday, cancelación, latido,
  inmovilidad o térmica). La temperatura interna viaja en el latido (D61).
* Las clases protobuf salen de `_lorabeacon_pb2.py`, armadas solo con `google.protobuf` (sin
  protoc ni grpcio-tools en el servidor). `interpretar_crudo` reproduce la referencia de
  proto/vectores/generar.py (`interpretar`) y `decodificar` entrega el `EventoRadio` que guarda la
  ingesta. Los `codificar_*` arman los mismos bytes que el firmware (gateway virtual y pruebas).
* Reglas de D62 que aplica el decodificador: un `formato` mayor se intenta decodificar igual y se
  registra (nunca se descarta un mayday por la versión); 0 en una hora es "sin hora" (None); 0 en
  `mayday_activo` es "ninguno" (None); la temperatura llega en décimas de °C, y en el latido su
  ausencia es "sin sensor" (None), mientras que 0 es una lectura de 0,0 °C.
* Un payload que no se puede decodificar (truncado, vacío, sin cuerpo o un mayday sin id) lanza
  `ErrorFormato`, que es un `ErrorEvento`: el adaptador lo registra y sigue (P8).
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from google.protobuf.message import DecodeError

from ..db.modelos import TipoEvento

if TYPE_CHECKING:
    from .modelo import EventoRadio

log = logging.getLogger(__name__)

PUERTO = 300  # D60: rango privado 256–511 de Meshtastic 2.7.26
FORMATO = 2  # D62 / D99: versión actual (retrocompatible con formato 1)


class Modo(StrEnum):
    """Modo que informa el nodo en su latido (SIS-CON-08, SW-INT-01, D37). `Latido.modo` del formato 1."""

    DESCONOCIDO = "desconocido"  # MODO_DESCONOCIDO = 0
    WEARABLE = "wearable"
    REPETIDOR = "repetidor"
    GATEWAY = "gateway"


class EstadoLocal(StrEnum):
    """Estado de movimiento que informa el nodo en su latido (regla E4). `Latido.estado` del formato 1.

    * SIN_DATO: nodo sin acelerómetro (infraestructura) o aún sin lectura. No cambia nada.
    * MOVIMIENTO termina la inmovilidad (E4).
    * QUIETO no cambia nada: el bombero está quieto, pero aún no cumple T_inmóvil.
    * INMOVIL la inicia aunque se haya perdido el mensaje de inmovilidad (D55, respaldo).
    """

    SIN_DATO = "sin_dato"
    MOVIMIENTO = "movimiento"
    QUIETO = "quieto"
    INMOVIL = "inmovil"


# Nombres del .proto ↔ valores del servidor (los mismos de proto/vectores/generar.py).
_MODO_PROTO = {
    "MODO_DESCONOCIDO": Modo.DESCONOCIDO,
    "WEARABLE": Modo.WEARABLE,
    "REPETIDOR": Modo.REPETIDOR,
    "GATEWAY": Modo.GATEWAY,
}
_ESTADO_PROTO = {
    "ESTADO_SIN_DATO": EstadoLocal.SIN_DATO,
    "EN_MOVIMIENTO": EstadoLocal.MOVIMIENTO,
    "QUIETO": EstadoLocal.QUIETO,
    "INMOVIL": EstadoLocal.INMOVIL,
}
_PROTO_MODO = {v: k for k, v in _MODO_PROTO.items()}
_PROTO_ESTADO = {v: k for k, v in _ESTADO_PROTO.items()}
_TIPO = {
    "mayday": TipoEvento.MAYDAY,
    "cancelacion": TipoEvento.CANCELACION,
    "latido": TipoEvento.LATIDO,
    "inmovilidad": TipoEvento.INMOVIL,
    "termica": TipoEvento.TERMICA,
    "confirmacion": TipoEvento.CONFIRMACION,
}


# --- ErrorFormato -----------------------------------------------------------------------------
#
# modelo.py importa Modo y EstadoLocal de este módulo, así que este módulo no puede importar
# modelo.py al cargarse (importación circular). ErrorFormato hereda de ErrorEvento: se crea la
# primera vez que alguien lo pide (PEP 562), cuando modelo.py ya terminó de cargarse.


def _clase_error_formato() -> type[Exception]:
    clase = globals().get("ErrorFormato")
    if clase is None:
        from .modelo import ErrorEvento

        class ErrorFormato(ErrorEvento):
            """Payload del puerto privado que no se puede decodificar (truncado, vacío, sin cuerpo o
            un mayday/cancelación sin mayday_id). Es un ErrorEvento: la fuente lo descarta y sigue."""

        ErrorFormato.__module__ = __name__
        ErrorFormato.__qualname__ = "ErrorFormato"
        globals()["ErrorFormato"] = clase = ErrorFormato
    return clase


def _clase_mayday_danado() -> type[Exception]:
    clase = globals().get("ErrorMaydayDanado")
    if clase is None:

        class ErrorMaydayDanado(_clase_error_formato()):  # type: ignore[misc]
            """Un mayday que no se puede usar: truncado o con mayday_id = 0 (D112). No crea una alarma
            de mayday (sin id no se aplican las reglas de D50), pero la fuente avisa con el node_id
            de la cabecera de Meshtastic para que el CI vea de qué bombero vino."""

            def __init__(self, mensaje: str, node_id: int) -> None:
                super().__init__(mensaje)
                self.node_id = node_id

        ErrorMaydayDanado.__module__ = __name__
        ErrorMaydayDanado.__qualname__ = "ErrorMaydayDanado"
        globals()["ErrorMaydayDanado"] = clase = ErrorMaydayDanado
    return clase


def __getattr__(nombre: str) -> Any:
    if nombre == "ErrorFormato":
        return _clase_error_formato()
    if nombre == "ErrorMaydayDanado":
        return _clase_mayday_danado()
    raise AttributeError(f"el módulo {__name__!r} no tiene el atributo {nombre!r}")


def _error(mensaje: str) -> Exception:
    return _clase_error_formato()(mensaje)


_CAMPO_MAYDAY = 3  # Paquete.cuerpo.mayday en proto/lorabeacon.proto


def _trae_cuerpo_mayday(crudo: bytes) -> bool:
    """¿El sobre trae el campo `mayday`, aunque el paquete esté truncado? Recorre los campos de primer
    nivel del protobuf hasta donde se pueda leer (D112: un mayday dañado no se descarta en silencio)."""
    i, n = 0, len(crudo)

    def varint() -> int | None:
        nonlocal i
        v = desplazamiento = 0
        while i < n:
            b = crudo[i]
            i += 1
            v |= (b & 0x7F) << desplazamiento
            if not b & 0x80:
                return v
            desplazamiento += 7
        return None

    while i < n:
        clave = varint()
        if clave is None:
            return False
        campo, tipo = clave >> 3, clave & 7
        if campo == _CAMPO_MAYDAY:
            return True
        if tipo == 0:
            if varint() is None:
                return False
        elif tipo == 1:
            i += 8
        elif tipo == 2:
            largo = varint()
            if largo is None:
                return False
            i += largo
        elif tipo == 5:
            i += 4
        else:
            return False
    return False


def _mayday_danado(mensaje: str, node_id: int) -> Exception:
    return _clase_mayday_danado()(mensaje, node_id)


# --- Utilidades de tiempo -----------------------------------------------------------------------


def _desde_epoch(s: int) -> datetime | None:
    """0 = sin hora (D51, D62); si no, UTC con zona."""
    return None if s == 0 else datetime.fromtimestamp(s, UTC)


def _a_epoch(d: datetime | None) -> int:
    if d is None:
        return 0
    if d.utcoffset() is None:
        raise ValueError("la hora debe traer zona horaria")
    return int(d.timestamp())


def _iso(d: datetime | None) -> str | None:
    return None if d is None else d.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _pb():  # noqa: ANN202
    from . import _lorabeacon_pb2

    return _lorabeacon_pb2


def _parsear(crudo: bytes) -> Any:
    p = _pb().Paquete()
    p.ParseFromString(bytes(crudo))
    return p


# --- Interpretación de referencia (vectores) ----------------------------------------------------


def interpretar_crudo(crudo: bytes) -> dict[str, Any]:
    """Interpreta un payload con los nombres y unidades de `EventoRadio`, como el campo "esperado" de
    proto/vectores/formato1.json (referencia: `interpretar` de proto/vectores/generar.py).

    No lanza: un payload que protobuf no acepta da {"error": "DecodeError"}."""
    pb = _pb()
    try:
        p = _parsear(crudo)
    except DecodeError:
        return {"error": "DecodeError"}
    c = p.WhichOneof("cuerpo")
    e: dict[str, Any] = {
        "tipo": None if c is None else str(_TIPO[c]),
        "formato": p.formato,
        "ts_tx": _iso(_desde_epoch(p.ts_tx)),
    }
    if c in ("mayday", "cancelacion"):
        m = getattr(p, c)
        tiene = m.HasField("ultima_pos")
        q = m.ultima_pos
        e |= {
            "mayday_id": m.mayday_id,
            "n_envio": m.n_envio,
            "lat": round(q.lat_i / 1e7, 7) if tiene else None,
            "lon": round(q.lon_i / 1e7, 7) if tiene else None,
            "alt_m": q.alt_m if tiene else None,
            "ts_fix": _iso(_desde_epoch(q.ts_fix)) if tiene else None,
        }
    elif c == "latido":
        la = p.latido
        e |= {
            "modo": str(_modo(pb, la.modo)),
            "estado_local": str(_estado(pb, la.estado)),
            "contador": la.contador,
            "tiene_clave_gw": la.clave_gateway,
            "mayday_id": la.mayday_activo or None,
            "temp_c": la.temp_dc / 10 if la.HasField("temp_dc") else None,
        }
        if la.numero_servicio:
            e["numero_servicio"] = la.numero_servicio
        if la.HasField("bat_pct"):
            e["bat_pct"] = la.bat_pct
    elif c == "inmovilidad":
        e |= {
            "seg_quieto": p.inmovilidad.seg_quieto,
            "ts_ultimo_movimiento": _iso(_desde_epoch(p.inmovilidad.ts_inicio)),
        }
    elif c == "termica":
        e |= {"temp_c": p.termica.temp_dc / 10}
    elif c == "confirmacion":
        e |= {"mayday_id": p.confirmacion.mayday_id}
    if c is None and not crudo:
        e["nota"] = "payload vacío"
    return e


def _modo(pb: Any, numero: int) -> Modo:
    v = pb.Modo.values_by_number.get(numero)
    if v is None:
        log.warning("modo desconocido en el latido: %d (se toma como 'desconocido')", numero)
        return Modo.DESCONOCIDO
    return _MODO_PROTO[v.name]


def _estado(pb: Any, numero: int) -> EstadoLocal:
    v = pb.EstadoLocal.values_by_number.get(numero)
    if v is None:
        log.warning("estado local desconocido en el latido: %d (se toma como 'sin dato')", numero)
        return EstadoLocal.SIN_DATO
    return _ESTADO_PROTO[v.name]


# --- Decodificador (payload → EventoRadio) ------------------------------------------------------


def decodificar(
    crudo: bytes,
    *,
    node_id: int,
    ts_rx: datetime,
    rssi: int | None = None,
    snr: float | None = None,
    hops: int | None = None,
) -> EventoRadio:
    """Decodifica el payload de un paquete del puerto 300 y lo normaliza a `EventoRadio` (D62).

    Lanza ErrorFormato (un ErrorEvento) si el payload no se puede usar, y su subclase
    ErrorMaydayDanado si lo que no se puede usar es un mayday (truncado o sin id; D112)."""
    from .modelo import EventoRadio

    if not crudo:
        raise _error(f"nodo {node_id:#010x}: payload vacío en el puerto {PUERTO}")
    try:
        p = _parsear(crudo)
    except DecodeError as ex:
        if _trae_cuerpo_mayday(crudo):
            raise _mayday_danado(
                f"nodo {node_id:#010x}: mayday dañado en el puerto {PUERTO} ({len(crudo)} bytes): {ex}", node_id
            ) from None
        raise _error(f"nodo {node_id:#010x}: payload del puerto {PUERTO} no decodificable ({len(crudo)} bytes): {ex}") from None
    c = p.WhichOneof("cuerpo")
    if c is None:
        raise _error(f"nodo {node_id:#010x}: paquete del formato {p.formato} sin cuerpo")
    if p.formato > FORMATO:
        # D62: nunca se descarta un mayday por la versión. Se decodifica con lo que se conoce.
        log.warning(
            "nodo %#010x: formato %d mayor que el conocido (%d); se decodifica igual (D62)", node_id, p.formato, FORMATO
        )
    elif p.formato < 1:
        log.warning("nodo %#010x: formato %d desconocido; se decodifica como formato %d", node_id, p.formato, FORMATO)

    pb = _pb()
    campos: dict[str, Any] = {
        "node_id": node_id,
        "tipo": _TIPO[c],
        "ts_rx": ts_rx,
        "ts_tx": _desde_epoch(p.ts_tx),
        "rssi": rssi,
        "snr": snr,
        "hops": hops,
    }
    if c in ("mayday", "cancelacion"):
        m = getattr(p, c)
        if m.mayday_id == 0:
            texto = f"nodo {node_id:#010x}: {c} sin mayday_id (D50 exige un id distinto de 0)"
            raise _mayday_danado(texto, node_id) if c == "mayday" else _error(texto)
        campos |= {"mayday_id": m.mayday_id, "n_envio": m.n_envio}
        if m.HasField("ultima_pos"):
            q = m.ultima_pos
            campos |= {
                "lat": round(q.lat_i / 1e7, 7),
                "lon": round(q.lon_i / 1e7, 7),
                "alt_m": q.alt_m,
                "ts_fix": _desde_epoch(q.ts_fix),
            }
    elif c == "latido":
        la = p.latido
        campos |= {
            "modo": _modo(pb, la.modo),
            "estado_local": _estado(pb, la.estado),
            "contador": la.contador,
            "tiene_clave_gw": la.clave_gateway,
            "mayday_id": la.mayday_activo or None,
            "temp_c": la.temp_dc / 10 if la.HasField("temp_dc") else None,  # 0 es 0,0 °C (D61)
            "numero_servicio": la.numero_servicio or None,
            "bat_pct": la.bat_pct if la.HasField("bat_pct") else None,
        }
    elif c == "inmovilidad":
        campos |= {
            "seg_quieto": p.inmovilidad.seg_quieto,
            "ts_ultimo_movimiento": _desde_epoch(p.inmovilidad.ts_inicio),
        }
    elif c == "termica":
        campos |= {"temp_c": p.termica.temp_dc / 10}
    elif c == "confirmacion":
        if p.confirmacion.mayday_id == 0:
            raise _error(f"nodo {node_id:#010x}: confirmacion sin mayday_id (D50 exige un id distinto de 0)")
        campos |= {"mayday_id": p.confirmacion.mayday_id}
    return EventoRadio(**campos)


# --- Codificadores (gateway virtual y pruebas) --------------------------------------------------


def _deci(temp_c: float) -> int:
    return round(temp_c * 10)


def _sobre(ts_tx: datetime | None, formato: int) -> Any:
    return _pb().Paquete(formato=formato, ts_tx=_a_epoch(ts_tx))


def _mayday_o_cancelacion(
    cuerpo: str,
    *,
    ts_tx: datetime | None,
    mayday_id: int,
    n_envio: int,
    lat: float | None,
    lon: float | None,
    alt_m: float | None,
    ts_fix: datetime | None,
    formato: int,
) -> bytes:
    if not 0 < mayday_id <= 0xFFFF_FFFF:
        raise ValueError(f"mayday_id fuera de rango (D50: nunca 0): {mayday_id}")
    if (lat is None) != (lon is None):
        raise ValueError("lat y lon van juntas")
    p = _sobre(ts_tx, formato)
    m = getattr(p, cuerpo)
    m.mayday_id = mayday_id
    m.n_envio = n_envio
    if lat is not None and lon is not None:
        m.ultima_pos.lat_i = round(lat * 1e7)
        m.ultima_pos.lon_i = round(lon * 1e7)
        m.ultima_pos.alt_m = 0 if alt_m is None else round(alt_m)
        m.ultima_pos.ts_fix = _a_epoch(ts_fix)
    else:
        m.SetInParent()
    return p.SerializeToString()


def codificar_mayday(
    *,
    ts_tx: datetime | None,
    mayday_id: int,
    n_envio: int = 0,
    lat: float | None = None,
    lon: float | None = None,
    alt_m: float | None = None,
    ts_fix: datetime | None = None,
    formato: int = FORMATO,
) -> bytes:
    """Mayday (D50, D51): sin lat/lon, sin `ultima_pos` (nodo sin fix desde que arrancó)."""
    return _mayday_o_cancelacion(
        "mayday", ts_tx=ts_tx, mayday_id=mayday_id, n_envio=n_envio, lat=lat, lon=lon, alt_m=alt_m, ts_fix=ts_fix,
        formato=formato,
    )


def codificar_cancelacion(
    *,
    ts_tx: datetime | None,
    mayday_id: int,
    n_envio: int = 0,
    lat: float | None = None,
    lon: float | None = None,
    alt_m: float | None = None,
    ts_fix: datetime | None = None,
    formato: int = FORMATO,
) -> bytes:
    """Cancelación del mayday `mayday_id` (D50 regla 3)."""
    return _mayday_o_cancelacion(
        "cancelacion", ts_tx=ts_tx, mayday_id=mayday_id, n_envio=n_envio, lat=lat, lon=lon, alt_m=alt_m,
        ts_fix=ts_fix, formato=formato,
    )


def codificar_latido(
    *,
    ts_tx: datetime | None,
    modo: Modo | str,
    estado: EstadoLocal | str,
    contador: int,
    clave_gateway: bool,
    mayday_activo: int | None = None,
    temp_c: float | None = None,
    numero_servicio: int | None = None,
    bat_pct: int | None = None,
    formato: int = FORMATO,
) -> bytes:
    """Latido (D51, D61, D99): `temp_c=None` = sin sensor; `bat_pct=101` = alimentación externa."""
    if bat_pct is not None and bat_pct < 0:
        raise ValueError(f"bat_pct negativo: {bat_pct}")
    pb = _pb()
    p = _sobre(ts_tx, formato)
    la = p.latido
    la.modo = pb.Modo.values_by_name[_PROTO_MODO[Modo(modo)]].number
    la.estado = pb.EstadoLocal.values_by_name[_PROTO_ESTADO[EstadoLocal(estado)]].number
    la.contador = contador
    la.clave_gateway = clave_gateway
    la.mayday_activo = mayday_activo or 0
    if temp_c is not None:
        la.temp_dc = _deci(temp_c)
    if numero_servicio:
        la.numero_servicio = numero_servicio
    if bat_pct is not None:
        la.bat_pct = bat_pct
    p.latido.SetInParent()
    return p.SerializeToString()


def codificar_confirmacion(*, ts_tx: datetime | None, mayday_id: int, formato: int = FORMATO) -> bytes:
    """Confirmación de recepción de Mayday desde servidor/gateway hacia el wearable (D99)."""
    if not 0 < mayday_id <= 0xFFFF_FFFF:
        raise ValueError(f"mayday_id fuera de rango (D50: nunca 0): {mayday_id}")
    p = _sobre(ts_tx, formato)
    p.confirmacion.mayday_id = mayday_id
    p.confirmacion.SetInParent()
    return p.SerializeToString()


def codificar_inmovilidad(
    *, ts_tx: datetime | None, seg_quieto: int, ts_inicio: datetime | None = None, formato: int = FORMATO
) -> bytes:
    """Inmovilidad al cumplirse T_inmóvil (SIS-CON-03); `ts_inicio=None` = sin hora."""
    p = _sobre(ts_tx, formato)
    p.inmovilidad.seg_quieto = seg_quieto
    p.inmovilidad.ts_inicio = _a_epoch(ts_inicio)
    p.inmovilidad.SetInParent()
    return p.SerializeToString()


def codificar_termica(*, ts_tx: datetime | None, temp_c: float, formato: int = FORMATO) -> bytes:
    """Alerta térmica (SIS-CON-06, D53)."""
    p = _sobre(ts_tx, formato)
    p.termica.temp_dc = _deci(temp_c)
    p.termica.SetInParent()
    return p.SerializeToString()
