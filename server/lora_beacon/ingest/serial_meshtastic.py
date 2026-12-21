"""Adaptador de ingesta para Meshtastic por puerto serie o TCP (SIS-DAT-03, SIS-INT-03).

Conecta con el nodo gateway mediante `SerialInterface` (USB) o `TCPInterface` (red o
`scripts/gateway_virtual.py`), traduce sus callbacks de `pypubsub` al bucle asyncio y normaliza
los paquetes a `EventoRadio` para la única cola que consume `Procesador`:

* Puerto privado 300 (`puerto_privado.decodificar`): mayday, cancelación, latido, inmovilidad y
  térmica (formato 1; D60–D62). Si el payload es inválido (`ErrorEvento`), se registra un aviso y se
  descarta sin detener la ingesta.
* `POSITION_APP` (3): posición WGS-84 del nodo (`TipoEvento.POS`).
* `TELEMETRY_APP` (67): batería, voltaje, utilización del canal y ambiente (`TipoEvento.TELEMETRIA`).

Si el enlace con el gateway cae (cable desconectado o socket cerrado), `conectada` pasa a False
para que `MonitorEnlace` publique el corte por SSE (SIS-INT-03) y el adaptador reintenta la
conexión cada `reconexion_s` segundos sin duplicar listeners en `pypubsub`.
"""

from __future__ import annotations

import asyncio
import base64
import contextlib
import logging
import threading
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from typing import Any

from pubsub import pub

from ..db.modelos import TipoEvento
from . import puerto_privado
from .modelo import ErrorEvento, EventoRadio

log = logging.getLogger(__name__)

PUERTO_TCP_DEFECTO = 4403
PORTNUM_POSICION = 3
PORTNUM_TELEMETRIA = 67


def _ahora_local() -> datetime:
    return datetime.now().astimezone()


def _numero_entero(valor: Any) -> int | None:
    if isinstance(valor, bool) or valor is None:
        return None
    if isinstance(valor, int):
        return valor
    if isinstance(valor, (float, str)):
        try:
            return int(valor)
        except ValueError:
            return None
    return None


def _numero_flotante(valor: Any) -> float | None:
    if isinstance(valor, bool) or valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    if isinstance(valor, str):
        try:
            return float(valor)
        except ValueError:
            return None
    return None


def _extraer_payload(decoded: Mapping[str, Any], raw: Any) -> bytes:
    payload = decoded.get("payload")
    if payload is None and raw is not None and hasattr(raw, "decoded"):
        payload = raw.decoded.payload
    if isinstance(payload, bytes):
        return payload
    if isinstance(payload, (bytearray, memoryview)):
        return bytes(payload)
    if isinstance(payload, str):
        try:
            return base64.b64decode(payload, validate=True)
        except ValueError:
            return b""
    return b""


def _extraer_saltos(paquete: Mapping[str, Any]) -> int | None:
    inicio = _numero_entero(paquete.get("hopStart"))
    limite = _numero_entero(paquete.get("hopLimit"))
    if inicio is None or limite is None:
        return None
    return max(0, inicio - limite)


def _es_puerto_privado(portnum: Any) -> bool:
    return portnum == puerto_privado.PUERTO or portnum == str(puerto_privado.PUERTO)


def _es_posicion(portnum: Any) -> bool:
    return portnum in ("POSITION_APP", PORTNUM_POSICION, str(PORTNUM_POSICION))


def _es_telemetria(portnum: Any) -> bool:
    return portnum in ("TELEMETRY_APP", PORTNUM_TELEMETRIA, str(PORTNUM_TELEMETRIA))


def normalizar_paquete(paquete: Mapping[str, Any], *, ts_rx: datetime) -> EventoRadio | None:
    """Convierte un diccionario de paquete de `meshtastic` en `EventoRadio`.

    Devuelve None si el paquete corresponde a otro puerto (por ejemplo `NODEINFO_APP` o texto), si no
    trae posición utilizable o si el payload privado no se pudo decodificar (lanza `ErrorEvento` solo
    si el caller quiere distinguirlo; aquí `decodificar` sí lanza `ErrorEvento` para que
    `AdaptadorMeshtastic` cuente `paquetes_descartados`)."""
    node_id = _numero_entero(paquete.get("from"))
    if node_id is None or node_id <= 0:
        return None

    decoded = paquete.get("decoded")
    if not isinstance(decoded, Mapping):
        return None

    raw = paquete.get("raw")
    portnum = decoded.get("portnum")
    if portnum is None and raw is not None and hasattr(raw, "decoded"):
        portnum = raw.decoded.portnum

    rssi = _numero_entero(paquete.get("rxRssi"))
    snr = _numero_flotante(paquete.get("rxSnr"))
    hops = _extraer_saltos(paquete)

    if _es_puerto_privado(portnum):
        payload = _extraer_payload(decoded, raw)
        ev = puerto_privado.decodificar(payload, node_id=node_id, ts_rx=ts_rx, rssi=rssi, snr=snr, hops=hops)
        if ev.tipo is TipoEvento.CONFIRMACION:
            return None  # D99: ignorar ecos RF de confirmaciones de bajada en servidor
        return ev

    if _es_posicion(portnum):
        pos = decoded.get("position")
        if not isinstance(pos, Mapping):
            return None
        lat_i = _numero_entero(pos.get("latitudeI"))
        lon_i = _numero_entero(pos.get("longitudeI"))
        if lat_i is not None and lon_i is not None:
            lat = round(lat_i / 1e7, 7)
            lon = round(lon_i / 1e7, 7)
        else:
            lat = _numero_flotante(pos.get("latitude"))
            lon = _numero_flotante(pos.get("longitude"))
        if lat is None or lon is None:
            return None
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
            log.warning("nodo %#010x: posición fuera de rango (lat=%s, lon=%s); se ignora", node_id, lat, lon)
            return None
        alt_m = _numero_flotante(pos.get("altitude"))
        tiempo_fix = _numero_entero(pos.get("time"))
        ts_fix = datetime.fromtimestamp(tiempo_fix, UTC) if tiempo_fix is not None and tiempo_fix > 0 else None
        return EventoRadio(
            node_id=node_id,
            tipo=TipoEvento.POS,
            ts_rx=ts_rx,
            lat=lat,
            lon=lon,
            alt_m=alt_m,
            ts_fix=ts_fix,
            rssi=rssi,
            snr=snr,
            hops=hops,
        )

    if _es_telemetria(portnum):
        tel = decoded.get("telemetry")
        if not isinstance(tel, Mapping):
            return None
        dev = tel.get("deviceMetrics")
        env = tel.get("environmentMetrics")
        dev_m = dev if isinstance(dev, Mapping) else {}
        env_m = env if isinstance(env, Mapping) else {}
        if not dev_m and not env_m:
            return None
        tiempo_tel = _numero_entero(tel.get("time"))
        ts_tx = datetime.fromtimestamp(tiempo_tel, UTC) if tiempo_tel is not None and tiempo_tel > 0 else None
        return EventoRadio(
            node_id=node_id,
            tipo=TipoEvento.TELEMETRIA,
            ts_rx=ts_rx,
            ts_tx=ts_tx,
            bat_pct=_numero_entero(dev_m.get("batteryLevel")),
            voltage=_numero_flotante(dev_m.get("voltage")),
            channel_utilization=_numero_flotante(dev_m.get("channelUtilization")),
            air_util_tx=_numero_flotante(dev_m.get("airUtilTx")),
            temp_c=None,
            temp_ambiente_c=_numero_flotante(env_m.get("temperature")),  # A2-04: no colisiona con D61
            presion_hpa=_numero_flotante(env_m.get("barometricPressure")),
            rssi=rssi,
            snr=snr,
            hops=hops,
        )

    return None


def _interfaz_viva(interfaz: Any) -> bool:
    """Comprueba el estado interno de una interfaz `meshtastic` real además de `meshtastic.connection.lost`.

    `TCPInterface` intenta reconectarse una vez en su hilo lector cuando el socket recibe EOF; si el
    socket ya quedó en None, la conexión está perdida o el hilo lector murió, damos el enlace por caído."""
    if interfaz is None:
        return False
    ev = getattr(interfaz, "isConnected", None)
    if isinstance(ev, threading.Event) and not ev.is_set():
        return False
    if hasattr(interfaz, "socket") and getattr(interfaz, "socket") is None:
        return False
    rx = getattr(interfaz, "_rxThread", None)
    if isinstance(rx, threading.Thread) and not rx.is_alive():
        return False
    return True


def _fabrica_serie(puerto_serie: str) -> Callable[[], Any]:
    def abrir() -> Any:
        from meshtastic.serial_interface import SerialInterface

        return SerialInterface(devPath=puerto_serie)

    return abrir


def _fabrica_tcp(host_tcp: str, puerto_tcp: int) -> Callable[[], Any]:
    def abrir() -> Any:
        from meshtastic.tcp_interface import TCPInterface

        return TCPInterface(hostname=host_tcp, portNumber=puerto_tcp)

    return abrir


class AdaptadorMeshtastic:
    """Fuente de eventos desde un gateway Meshtastic por puerto serie o TCP."""

    def __init__(
        self,
        *,
        puerto_serie: str | None = None,
        host_tcp: str | None = None,
        puerto_tcp: int = PUERTO_TCP_DEFECTO,
        reloj: Callable[[], datetime] = _ahora_local,
        fabrica: Callable[[], Any] | None = None,
        reconexion_s: float = 2.0,
        sondeo_enlace_s: float = 0.25,
    ) -> None:
        if fabrica is None:
            if (puerto_serie is None) == (host_tcp is None):
                raise ValueError("indica exactamente uno de puerto_serie o host_tcp (o entrega fabrica)")
            fabrica = _fabrica_serie(puerto_serie) if puerto_serie is not None else _fabrica_tcp(host_tcp, puerto_tcp)  # type: ignore[arg-type]
        if reconexion_s < 0:
            raise ValueError("reconexion_s no puede ser negativo")
        if sondeo_enlace_s <= 0:
            raise ValueError("sondeo_enlace_s debe ser mayor que 0")

        self.puerto_serie = puerto_serie
        self.host_tcp = host_tcp
        self.puerto_tcp = puerto_tcp
        self._reloj = reloj
        self._fabrica = fabrica
        self._reconexion_s = reconexion_s
        self._sondeo_enlace_s = sondeo_enlace_s

        self._interfaz: Any = None
        self._conectada = False
        self._ultimo_pos_local_key: tuple[Any, ...] | None = None
        self._ultimo_tel_local_ts: float = 0.0
        self.paquetes_recibidos = 0
        self.paquetes_descartados = 0
        # D112: un mayday dañado avisa con el node_id de origen (lo conecta main.py al procesador).
        self.al_mayday_danado: Callable[[int, datetime], None] | None = None
        # D111: confirmaciones que no salieron porque el gateway estaba caído; se envían al reconectar.
        self._confirmaciones_pendientes: dict[int, None] = {}
        self._envios: set[asyncio.Task[None]] = set()

    @property
    def conectada(self) -> bool:
        return self._conectada and _interfaz_viva(self._interfaz)

    @property
    def destino(self) -> str:
        if self.puerto_serie is not None:
            return f"serie {self.puerto_serie}"
        if self.host_tcp is not None:
            return f"TCP {self.host_tcp}:{self.puerto_tcp}"
        return "interfaz inyectada"

    def _despachar_paquete(self, paquete: Mapping[str, Any], cola: asyncio.Queue[EventoRadio]) -> None:
        try:
            evento = normalizar_paquete(paquete, ts_rx=self._reloj())
        except ErrorEvento as ex:
            self.paquetes_descartados += 1
            log.warning("paquete descartado del puerto %d: %s", puerto_privado.PUERTO, ex)
            if isinstance(ex, puerto_privado.ErrorMaydayDanado) and self.al_mayday_danado is not None:
                self.al_mayday_danado(ex.node_id, self._reloj())
            return
        if evento is not None:
            self.paquetes_recibidos += 1
            cola.put_nowait(evento)

    def _leer_telemetria_local_gw(self, interfaz: Any, cola: asyncio.Queue[EventoRadio]) -> None:
        """Lee posición GNSS y métricas locales del Gateway directo desde USB sin TX LoRa (D76, D99)."""
        my_info = getattr(interfaz, "myInfo", None)
        node_num = getattr(my_info, "my_node_num", None) if my_info is not None else None
        if not isinstance(node_num, int) or node_num <= 0:
            return
        nodos_map = getattr(interfaz, "nodesByNum", None)
        if not isinstance(nodos_map, Mapping):
            return
        gw_info = nodos_map.get(node_num)
        if not isinstance(gw_info, Mapping):
            return
        ts_rx = self._reloj()

        pos = gw_info.get("position")
        if isinstance(pos, Mapping):
            lat_i = _numero_entero(pos.get("latitudeI"))
            lon_i = _numero_entero(pos.get("longitudeI"))
            lat = round(lat_i / 1e7, 7) if lat_i is not None else _numero_flotante(pos.get("latitude"))
            lon = round(lon_i / 1e7, 7) if lon_i is not None else _numero_flotante(pos.get("longitude"))
            if lat is not None and lon is not None and -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0:
                alt_m = _numero_flotante(pos.get("altitude"))
                t_fix = _numero_entero(pos.get("time"))
                clave = (lat, lon, alt_m, t_fix)
                if clave != self._ultimo_pos_local_key:
                    self._ultimo_pos_local_key = clave
                    ts_fix = datetime.fromtimestamp(t_fix, UTC) if t_fix is not None and t_fix > 0 else None
                    cola.put_nowait(
                        EventoRadio(
                            node_id=node_num,
                            tipo=TipoEvento.POS,
                            ts_rx=ts_rx,
                            lat=lat,
                            lon=lon,
                            alt_m=alt_m,
                            ts_fix=ts_fix,
                        )
                    )

        import time as _time

        ahora_mono = _time.monotonic()
        dev = gw_info.get("deviceMetrics")
        if isinstance(dev, Mapping) and (ahora_mono - self._ultimo_tel_local_ts >= 15.0):
            bat = _numero_entero(dev.get("batteryLevel"))
            ch = _numero_flotante(dev.get("channelUtilization"))
            air = _numero_flotante(dev.get("airUtilTx"))
            if any(x is not None for x in (bat, ch, air)):
                self._ultimo_tel_local_ts = ahora_mono
                cola.put_nowait(
                    EventoRadio(
                        node_id=node_num,
                        tipo=TipoEvento.TELEMETRIA,
                        ts_rx=ts_rx,
                        bat_pct=bat,
                        channel_utilization=ch,
                        air_util_tx=air,
                    )
                )

    def _enviar_puerto_privado(
        self, payload: bytes, *, log_label: str, al_fallar: Callable[[], None] | None = None
    ) -> bool:
        """Entrega el payload al gateway en un hilo. False si no hay enlace para intentarlo; si el envío
        falla después, llama a `al_fallar` en el bucle de asyncio."""
        interfaz = self._interfaz
        if not self.conectada or interfaz is None:
            return False
        send_data = getattr(interfaz, "sendData", None)
        if not callable(send_data):
            return False
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return False

        def _tx() -> None:
            try:
                send_data(payload, portNum=puerto_privado.PUERTO, wantAck=False)
            except Exception as ex:
                log.warning("no se pudo enviar %s por gateway USB: %s", log_label, ex)
                if al_fallar is not None:
                    loop.call_soon_threadsafe(al_fallar)

        tarea = loop.create_task(asyncio.to_thread(_tx))
        self._envios.add(tarea)  # referencia fuerte: asyncio no la recolecta a medio camino
        tarea.add_done_callback(self._envios.discard)
        return True

    def enviar_confirmacion_mayday(self, mayday_id: int) -> None:
        """Envía Confirmacion(mayday_id) al canal privado vía gateway USB (D99). Si el gateway está
        caído, la deja en cola y sale al reconectar (D111)."""
        payload = puerto_privado.codificar_confirmacion(ts_tx=self._reloj(), mayday_id=mayday_id)
        enviada = self._enviar_puerto_privado(
            payload,
            log_label=f"Confirmacion mayday={mayday_id:#010x}",
            al_fallar=lambda: self._encolar_confirmacion(mayday_id),
        )
        if not enviada:
            self._encolar_confirmacion(mayday_id)

    def _encolar_confirmacion(self, mayday_id: int) -> None:
        if mayday_id not in self._confirmaciones_pendientes:
            log.info("gateway no disponible: Confirmacion mayday=%#010x queda en cola (D111)", mayday_id)
        self._confirmaciones_pendientes[mayday_id] = None

    @property
    def confirmaciones_pendientes(self) -> tuple[int, ...]:
        return tuple(self._confirmaciones_pendientes)

    def _enviar_confirmaciones_pendientes(self) -> None:
        pendientes, self._confirmaciones_pendientes = self._confirmaciones_pendientes, {}
        for mayday_id in pendientes:
            self.enviar_confirmacion_mayday(mayday_id)

    def anunciar_gateway(self) -> None:
        """Anuncia presencia del gateway (NodeInfo + Latido modo=GATEWAY) al abrir incidente (SW-INT-04, D99)."""
        interfaz = self._interfaz
        if not self.conectada or interfaz is None:
            return
        payload = puerto_privado.codificar_latido(
            ts_tx=self._reloj(),
            modo=puerto_privado.Modo.GATEWAY,
            estado=puerto_privado.EstadoLocal.SIN_DATO,
            contador=0,
            clave_gateway=True,
        )
        self._enviar_puerto_privado(payload, log_label="anuncio Gateway")
        local_node = getattr(interfaz, "localNode", None)
        send_ni = getattr(local_node, "sendNodeInfo", None) if local_node is not None else None
        if callable(send_ni):
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(asyncio.to_thread(send_ni))
            except Exception:
                pass

    async def ejecutar(self, cola: asyncio.Queue[EventoRadio]) -> None:
        """Mantiene la conexión con el gateway (con reconexión automática) hasta que cancelen la tarea."""
        loop = asyncio.get_running_loop()
        while True:
            conectando = True
            interfaz_actual: Any = None
            perdida = asyncio.Event()

            def al_recibir(packet: Mapping[str, Any], interface: Any) -> None:
                if not conectando and interface is not interfaz_actual:
                    return
                loop.call_soon_threadsafe(self._despachar_paquete, packet, cola)

            def al_conectar(interface: Any) -> None:
                if not conectando and interface is not interfaz_actual:
                    return

                def _marcar() -> None:
                    self._conectada = True

                loop.call_soon_threadsafe(_marcar)

            def al_perder(interface: Any) -> None:
                if not conectando and interface is not interfaz_actual:
                    return

                def _caer() -> None:
                    self._conectada = False
                    perdida.set()

                loop.call_soon_threadsafe(_caer)

            pub.subscribe(al_recibir, "meshtastic.receive")
            pub.subscribe(al_conectar, "meshtastic.connection.established")
            pub.subscribe(al_perder, "meshtastic.connection.lost")
            try:
                log.info("conectando con gateway Meshtastic (%s)...", self.destino)
                interfaz_actual = await asyncio.to_thread(self._fabrica)
                self._interfaz = interfaz_actual
                conectando = False

                ev = getattr(interfaz_actual, "isConnected", None)
                if isinstance(ev, threading.Event) and ev.is_set():
                    self._conectada = True

                log.info("gateway Meshtastic conectado (%s)", self.destino)
                self._ultimo_pos_local_key = None
                self._ultimo_tel_local_ts = 0.0
                self._leer_telemetria_local_gw(interfaz_actual, cola)
                if self.conectada:
                    self._enviar_confirmaciones_pendientes()

                while not perdida.is_set() and _interfaz_viva(interfaz_actual):
                    try:
                        await asyncio.wait_for(perdida.wait(), timeout=self._sondeo_enlace_s)
                    except TimeoutError:
                        self._leer_telemetria_local_gw(interfaz_actual, cola)
                        if self._confirmaciones_pendientes and self.conectada:
                            self._enviar_confirmaciones_pendientes()
                        continue

                self._conectada = False
                log.warning("se perdió el enlace con el gateway Meshtastic (%s); reconectando", self.destino)
            except asyncio.CancelledError:
                self._conectada = False
                raise
            except Exception as ex:
                self._conectada = False
                log.warning("no se pudo conectar con gateway Meshtastic (%s): %s", self.destino, ex)
            finally:
                conectando = False
                self._conectada = False
                for tema, fn in (
                    ("meshtastic.receive", al_recibir),
                    ("meshtastic.connection.established", al_conectar),
                    ("meshtastic.connection.lost", al_perder),
                ):
                    with contextlib.suppress(Exception):
                        pub.unsubscribe(fn, tema)
                if interfaz_actual is not None:
                    self._interfaz = None
                    with contextlib.suppress(Exception, TimeoutError):
                        await asyncio.wait_for(asyncio.shield(asyncio.to_thread(interfaz_actual.close)), timeout=3.0)

            await asyncio.sleep(self._reconexion_s)
