"""Gateway Meshtastic virtual por TCP para ingesta sin hardware (D79, T1.2).

Escucha en TCP (por defecto 127.0.0.1:4403) hablando el protocolo de stream de Meshtastic
(`0x94 0xC3` + largo big-endian de 2 bytes + `FromRadio`/`ToRadio` en protobuf) y completa el
saludo de `TCPInterface` (`want_config_id` → `my_info`, `metadata`, `node_info`, `config`, `channel`
y `config_complete_id`, más respuestas a `heartbeat`) para que `meshtastic` 2.7.11 se conecte
como contra un gateway real.

Emite tráfico realista de una cuadrilla completa tomada desde `config/nodos/inventario.csv`:
* Latidos con la batería (Formato 2; D99, D123), mayday/cancelación opcional en el puerto privado 300.
* Posiciones `POSITION_APP` (puerto 3) alrededor de Padre Hurtado.
* Solo el gateway entrega `TELEMETRY_APP` (puerto 67), sus métricas locales, cada `T_USB_GW_S`; el
  resto ya no envía telemetría por radio (`T_tel` retirado, D123). El gateway anuncia su presencia
  con un único latido.
* Recibe la bajada de `Confirmacion` (D99) que envía el servidor y la anota en `confirmaciones`.
* Opción `--nodo-desconocido` para probar D47 (node_id fuera del inventario).

Uso:
    uv run --project server python scripts/gateway_virtual.py
    uv run --project server python scripts/gateway_virtual.py --aceleracion 60 --ciclo-mayday
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import heapq
import itertools
import logging
import math
import random
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

RAIZ_REPO = Path(__file__).resolve().parents[1]
RUTA_SERVER = RAIZ_REPO / "server"
if str(RUTA_SERVER) not in sys.path:
    sys.path.insert(0, str(RUTA_SERVER))

from meshtastic.protobuf import channel_pb2, config_pb2, mesh_pb2, portnums_pb2, telemetry_pb2  # noqa: E402

from lora_beacon import config  # noqa: E402
from lora_beacon.db.modelos import TipoDispositivo, TipoEvento  # noqa: E402
from lora_beacon.ingest import puerto_privado  # noqa: E402
from lora_beacon.ingest.inventario import EquipoInventario, leer_inventario  # noqa: E402
from lora_beacon.ingest.puerto_privado import EstadoLocal, Modo  # noqa: E402

log = logging.getLogger("gateway_virtual")

START1 = 0x94
START2 = 0xC3
MAX_TRAMA = 512
T_USB_GW_S = 15.0  # métricas locales del gateway, como las lee el adaptador serie (D123)

# Nodo fuera del inventario para probar D47 (el mismo node_id que usa la maqueta).
NODO_DESCONOCIDO_ID = 0x0BAD_CAFE

# Centro de Padre Hurtado (-33.5520, -70.8700, 400 m) para posiciones consistentes con los mapas.
BASE_LAT = -33.5520
BASE_LON = -70.8700
BASE_ALT_M = 400


@dataclass(frozen=True)
class EventoEmitido:
    """Registro de cada MeshPacket enviado efectivamente a un cliente conectado."""

    node_id: int
    tipo: TipoEvento
    portnum: int
    rssi: int
    snr: float
    hops: int
    t_sim_s: float


@dataclass
class _EstadoNodoSim:
    equipo: EquipoInventario
    node_id: int
    modo: Modo
    lat: float
    lon: float
    alt_m: int
    contador: int = 0
    bat_pct: int = 92
    temp_c: float = 34.0
    hops: int = 0
    rssi: int = -85
    snr: float = 6.5
    mayday_id: int | None = None
    n_envio: int = 0


def empaquetar_from_radio(msg: mesh_pb2.FromRadio) -> bytes:
    crudo = msg.SerializeToString()
    n = len(crudo)
    if n > MAX_TRAMA:
        raise ValueError(f"FromRadio excede {MAX_TRAMA} bytes ({n})")
    return bytes([START1, START2, (n >> 8) & 0xFF, n & 0xFF]) + crudo


def _modo_de(tipo: TipoDispositivo) -> Modo:
    if tipo is TipoDispositivo.GATEWAY:
        return Modo.GATEWAY
    if tipo is TipoDispositivo.REPETIDOR:
        return Modo.REPETIDOR
    return Modo.WEARABLE


def _metricas_rf(rng: random.Random, tipo: TipoDispositivo) -> tuple[int, float, int]:
    """RSSI, SNR y saltos realistas para preset MediumFast."""
    if tipo is TipoDispositivo.GATEWAY:
        return rng.randint(-55, -38), round(rng.uniform(8.0, 11.5), 2), 0
    if tipo is TipoDispositivo.REPETIDOR:
        return rng.randint(-82, -64), round(rng.uniform(4.5, 9.5), 2), 0
    hops = 0 if rng.random() < 0.6 else 1
    if hops == 0:
        return rng.randint(-96, -74), round(rng.uniform(2.5, 8.5), 2), 0
    return rng.randint(-112, -92), round(rng.uniform(-4.5, 3.5), 2), 1


@dataclass(order=True)
class _TareaSim:
    t_sim_s: float
    orden: int
    accion: str = field(compare=False)
    node_id: int = field(compare=False)


class GatewayVirtual:
    """Servidor TCP que simula un gateway Meshtastic hablando el protocolo de stream 2.7.x."""

    def __init__(
        self,
        equipos: list[EquipoInventario],
        *,
        host: str = "127.0.0.1",
        puerto: int = 4403,
        aceleracion: float = 1.0,
        t_latido_s: float = 60.0,
        t_pos_s: float = 43.0,
        nodo_desconocido: bool = False,
        ciclo_mayday: bool = False,
        duracion_simulada_s: float | None = None,
        semilla: int = 42,
        hora_inicio: datetime | None = None,
    ) -> None:
        if aceleracion <= 0:
            raise ValueError("aceleracion debe ser mayor que 0")
        con_id = [e for e in equipos if e.node_id is not None]
        if not con_id:
            raise ValueError("el inventario no tiene equipos con node_id")

        self.host = host
        self._puerto_solicitado = puerto
        self.puerto: int = puerto
        self.aceleracion = aceleracion
        self.t_latido_s = t_latido_s
        self.t_pos_s = t_pos_s
        self.confirmaciones: list[int] = []  # mayday_id de las Confirmacion recibidas (D99)
        self.nodo_desconocido = nodo_desconocido
        self.ciclo_mayday = ciclo_mayday
        self.duracion_simulada_s = duracion_simulada_s
        self._rng = random.Random(semilla)
        self._hora_inicio = (hora_inicio or datetime.now(UTC)).astimezone(UTC)

        self._nodos: dict[int, _EstadoNodoSim] = {}
        self._gw_node_id: int | None = None
        for idx, eq in enumerate(con_id):
            assert eq.node_id is not None
            if eq.tipo is TipoDispositivo.GATEWAY and self._gw_node_id is None:
                self._gw_node_id = eq.node_id
            angulo = idx * (2 * math.pi / max(1, len(con_id)))
            radio_deg = 0.0004 if eq.tipo is TipoDispositivo.GATEWAY else 0.0025 + 0.0005 * (idx % 4)
            rssi, snr, hops = _metricas_rf(self._rng, eq.tipo)
            self._nodos[eq.node_id] = _EstadoNodoSim(
                equipo=eq,
                node_id=eq.node_id,
                modo=_modo_de(eq.tipo),
                lat=round(BASE_LAT + radio_deg * math.sin(angulo), 7),
                lon=round(BASE_LON + radio_deg * math.cos(angulo), 7),
                alt_m=BASE_ALT_M + (idx * 7) % 45,
                bat_pct=101 if eq.tipo is TipoDispositivo.GATEWAY else self._rng.randint(72, 98),
                temp_c=29.0 if eq.tipo is not TipoDispositivo.WEARABLE else round(self._rng.uniform(33.5, 37.5), 1),
                hops=hops,
                rssi=rssi,
                snr=snr,
            )
        if self._gw_node_id is None:
            self._gw_node_id = con_id[0].node_id  # type: ignore[assignment]

        if nodo_desconocido:
            eq_ajeno = EquipoInventario("AJENO-VIRT", TipoDispositivo.WEARABLE, NODO_DESCONOCIDO_ID, None)
            self._nodos[NODO_DESCONOCIDO_ID] = _EstadoNodoSim(
                equipo=eq_ajeno,
                node_id=NODO_DESCONOCIDO_ID,
                modo=Modo.WEARABLE,
                lat=round(BASE_LAT + 0.0035, 7),
                lon=round(BASE_LON - 0.0028, 7),
                alt_m=BASE_ALT_M + 22,
                bat_pct=65,
                temp_c=35.2,
                hops=1,
                rssi=-102,
                snr=-1.5,
            )

        self._servidor: asyncio.Server | None = None
        self._clientes: dict[asyncio.StreamWriter, bool] = {}  # writer -> handshake listo
        self._cliente_listo = asyncio.Event()
        self.terminado = asyncio.Event()
        self._tarea_emision: asyncio.Task[None] | None = None
        self._packet_id_seq = itertools.count(1000)
        self.emitidos: list[EventoEmitido] = []

    async def iniciar(self) -> int:
        """Arranca el servidor TCP y la tarea de emisión. Devuelve el puerto escuchado."""
        self._servidor = await asyncio.start_server(self._atender_cliente, self.host, self._puerto_solicitado)
        sock = self._servidor.sockets[0]
        self.puerto = int(sock.getsockname()[1])
        self._tarea_emision = asyncio.create_task(self._bucle_emision(), name="gateway_virtual_emision")
        log.info("gateway virtual escuchando en %s:%d (%d nodos, aceleración x%.1f)", self.host, self.puerto, len(self._nodos), self.aceleracion)
        return self.puerto

    async def detener(self) -> None:
        if self._tarea_emision is not None:
            self._tarea_emision.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._tarea_emision
            self._tarea_emision = None
        for writer in list(self._clientes):
            writer.close()
            with contextlib.suppress(Exception):
                await writer.wait_closed()
        self._clientes.clear()
        if self._servidor is not None:
            self._servidor.close()
            await self._servidor.wait_closed()
            self._servidor = None

    async def _atender_cliente(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._clientes[writer] = False
        try:
            while True:
                trama = await self._leer_trama(reader)
                if trama is None:
                    break
                to_radio = mesh_pb2.ToRadio()
                try:
                    to_radio.ParseFromString(trama)
                except Exception as ex:
                    log.warning("ToRadio inválido del cliente: %s", ex)
                    continue
                variante = to_radio.WhichOneof("payload_variant")
                if variante == "want_config_id":
                    await self._enviar_config(writer, to_radio.want_config_id)
                    self._clientes[writer] = True
                    self._cliente_listo.set()
                elif variante == "heartbeat":
                    await self._enviar_queue_status(writer, 0)
                elif variante == "packet":
                    self._anotar_confirmacion(to_radio.packet)
                    await self._enviar_queue_status(writer, to_radio.packet.id)
                elif variante == "disconnect":
                    break
        except (ConnectionResetError, BrokenPipeError, EOFError):
            pass
        except asyncio.CancelledError:
            raise
        finally:
            self._clientes.pop(writer, None)
            writer.close()
            with contextlib.suppress(Exception):
                await writer.wait_closed()

    async def _leer_trama(self, reader: asyncio.StreamReader) -> bytes | None:
        """Lee la siguiente trama `0x94 0xC3 len_hi len_lo payload`, saltando bytes de despertar."""
        try:
            while True:
                b1 = await reader.readexactly(1)
                if b1[0] != START1:
                    continue
                b2 = await reader.readexactly(1)
                if b2[0] != START2:
                    continue
                largo_bytes = await reader.readexactly(2)
                largo = (largo_bytes[0] << 8) + largo_bytes[1]
                if largo > MAX_TRAMA:
                    continue
                return await reader.readexactly(largo)
        except asyncio.IncompleteReadError:
            return None

    async def _enviar_msg(self, writer: asyncio.StreamWriter, msg: mesh_pb2.FromRadio) -> None:
        writer.write(empaquetar_from_radio(msg))
        await writer.drain()

    def _anotar_confirmacion(self, pkt: mesh_pb2.MeshPacket) -> None:
        """Bajada del servidor por el puerto privado: anota las `Confirmacion` de mayday (D99, D111)."""
        if pkt.decoded.portnum != puerto_privado.PUERTO:
            return
        try:
            ev = puerto_privado.decodificar(bytes(pkt.decoded.payload), node_id=self._gw_node_id or 0, ts_rx=datetime.now(UTC))
        except Exception as ex:
            log.warning("bajada del puerto privado no decodificable: %s", ex)
            return
        if ev.tipo is TipoEvento.CONFIRMACION and ev.mayday_id is not None:
            log.info("Confirmacion recibida: mayday=%#010x", ev.mayday_id)
            self.confirmaciones.append(ev.mayday_id)

    async def _enviar_queue_status(self, writer: asyncio.StreamWriter, packet_id: int) -> None:
        qs = mesh_pb2.QueueStatus(res=0, free=16, maxlen=16, mesh_packet_id=packet_id)
        await self._enviar_msg(writer, mesh_pb2.FromRadio(queueStatus=qs))

    async def _enviar_config(self, writer: asyncio.StreamWriter, config_id: int) -> None:
        """Secuencia completa esperada por `StreamInterface.waitForConfig` en meshtastic 2.7.11."""
        assert self._gw_node_id is not None
        await self._enviar_msg(
            writer,
            mesh_pb2.FromRadio(
                my_info=mesh_pb2.MyNodeInfo(
                    my_node_num=self._gw_node_id,
                    reboot_count=1,
                    nodedb_count=len(self._nodos),
                )
            ),
        )
        await self._enviar_msg(
            writer,
            mesh_pb2.FromRadio(
                metadata=mesh_pb2.DeviceMetadata(
                    firmware_version="2.7.26",
                    hw_model=mesh_pb2.HardwareModel.HELTEC_V3,
                )
            ),
        )
        for nid, st in self._nodos.items():
            # No se envía el nodo desconocido en la NodeDB inicial para simular un intruso real (D47).
            if nid == NODO_DESCONOCIDO_ID:
                continue
            ni = mesh_pb2.NodeInfo(
                num=nid,
                user=mesh_pb2.User(
                    id=f"!{nid:08x}",
                    long_name=st.equipo.etiqueta,
                    short_name=st.equipo.etiqueta[-4:],
                ),
                hops_away=st.hops,
                snr=st.snr,
            )
            await self._enviar_msg(writer, mesh_pb2.FromRadio(node_info=ni))

        await self._enviar_msg(
            writer,
            mesh_pb2.FromRadio(config=config_pb2.Config(device=config_pb2.Config.DeviceConfig())),
        )
        await self._enviar_msg(
            writer,
            mesh_pb2.FromRadio(config=config_pb2.Config(lora=config_pb2.Config.LoRaConfig())),
        )
        await self._enviar_msg(
            writer,
            mesh_pb2.FromRadio(
                channel=channel_pb2.Channel(
                    index=0,
                    role=channel_pb2.Channel.Role.PRIMARY,
                    settings=channel_pb2.ChannelSettings(name="LoRaBeacon"),
                )
            ),
        )
        await self._enviar_msg(writer, mesh_pb2.FromRadio(config_complete_id=config_id))

    async def _difundir_paquete(self, st: _EstadoNodoSim, tipo: TipoEvento, t_sim_s: float) -> None:
        listos = [w for w, ok in self._clientes.items() if ok]
        if not listos:
            return
        paquete, portnum, rssi, snr, hops = self._armar_paquete(st, tipo, t_sim_s)
        trama = empaquetar_from_radio(mesh_pb2.FromRadio(packet=paquete))
        enviado = False
        for writer in listos:
            try:
                writer.write(trama)
                await writer.drain()
                enviado = True
            except OSError:
                pass
        if enviado:
            self.emitidos.append(
                EventoEmitido(
                    node_id=st.node_id,
                    tipo=tipo,
                    portnum=portnum,
                    rssi=rssi,
                    snr=snr,
                    hops=hops,
                    t_sim_s=t_sim_s,
                )
            )

    def _armar_paquete(
        self, st: _EstadoNodoSim, tipo: TipoEvento, t_sim_s: float
    ) -> tuple[mesh_pb2.MeshPacket, int, int, float, int]:
        ts_sim = self._hora_inicio + timedelta(seconds=t_sim_s)
        rssi = max(-122, min(-30, st.rssi + self._rng.randint(-3, 3)))
        snr = round(max(-12.0, min(12.0, st.snr + self._rng.uniform(-0.8, 0.8))), 2)
        hops = st.hops
        hop_start = 3
        hop_limit = max(0, hop_start - hops)

        pkt = mesh_pb2.MeshPacket(
            id=next(self._packet_id_seq),
            to=0xFFFF_FFFF,
            rx_time=int(ts_sim.timestamp()),
            rx_rssi=rssi,
            rx_snr=snr,
            hop_start=hop_start,
            hop_limit=hop_limit,
        )
        setattr(pkt, "from", st.node_id)

        if tipo is TipoEvento.LATIDO:
            portnum = puerto_privado.PUERTO
            temp_c = None if st.equipo.tipo is TipoDispositivo.REPETIDOR else st.temp_c
            pkt.decoded.portnum = portnum
            pkt.decoded.payload = puerto_privado.codificar_latido(
                ts_tx=ts_sim,
                modo=st.modo,
                estado=EstadoLocal.MOVIMIENTO if st.modo is Modo.WEARABLE else EstadoLocal.SIN_DATO,
                contador=st.contador,
                clave_gateway=True,
                mayday_activo=st.mayday_id,
                temp_c=temp_c,
                bat_pct=st.bat_pct,  # Formato 2 (D99)
            )
            st.contador += 1
        elif tipo is TipoEvento.MAYDAY:
            portnum = puerto_privado.PUERTO
            assert st.mayday_id is not None
            pkt.to = self._gw_node_id or 0xFFFF_FFFF
            pkt.want_ack = True
            pkt.decoded.portnum = portnum
            pkt.decoded.payload = puerto_privado.codificar_mayday(
                ts_tx=ts_sim,
                mayday_id=st.mayday_id,
                n_envio=st.n_envio,
                lat=st.lat,
                lon=st.lon,
                alt_m=st.alt_m,
                ts_fix=ts_sim - timedelta(seconds=1),
            )
            st.n_envio += 1
        elif tipo is TipoEvento.CANCELACION:
            portnum = puerto_privado.PUERTO
            assert st.mayday_id is not None
            pkt.to = self._gw_node_id or 0xFFFF_FFFF
            pkt.want_ack = True
            pkt.decoded.portnum = portnum
            pkt.decoded.payload = puerto_privado.codificar_cancelacion(
                ts_tx=ts_sim,
                mayday_id=st.mayday_id,
                n_envio=st.n_envio,
                lat=st.lat,
                lon=st.lon,
                alt_m=st.alt_m,
                ts_fix=ts_sim - timedelta(seconds=1),
            )
            st.mayday_id = None
            st.n_envio = 0
        elif tipo is TipoEvento.POS:
            portnum = int(portnums_pb2.PortNum.POSITION_APP)
            if st.modo is Modo.WEARABLE:
                st.lat = round(st.lat + self._rng.uniform(-0.00004, 0.00004), 7)
                st.lon = round(st.lon + self._rng.uniform(-0.00004, 0.00004), 7)
            pos = mesh_pb2.Position(
                latitude_i=round(st.lat * 1e7),
                longitude_i=round(st.lon * 1e7),
                altitude=st.alt_m,
                time=int(ts_sim.timestamp()),
            )
            pkt.decoded.portnum = portnum
            pkt.decoded.payload = pos.SerializeToString()
        elif tipo is TipoEvento.TELEMETRIA:
            portnum = int(portnums_pb2.PortNum.TELEMETRY_APP)
            if st.modo is not Modo.GATEWAY and st.bat_pct > 5:
                st.bat_pct = max(5, st.bat_pct - 1)
            tel = telemetry_pb2.Telemetry(
                time=int(ts_sim.timestamp()),
                device_metrics=telemetry_pb2.DeviceMetrics(
                    battery_level=st.bat_pct,
                    voltage=12.4 if st.bat_pct > 100 else round(3.3 + 0.009 * st.bat_pct, 2),
                    channel_utilization=round(self._rng.uniform(8.0, 16.0), 1),
                    air_util_tx=round(self._rng.uniform(0.6, 2.2), 2),
                ),
                environment_metrics=telemetry_pb2.EnvironmentMetrics(
                    temperature=round(self._rng.uniform(22.0, 31.0), 1),
                    barometric_pressure=round(self._rng.uniform(965.0, 975.0), 1),
                ),
            )
            pkt.decoded.portnum = portnum
            pkt.decoded.payload = tel.SerializeToString()
        else:
            raise ValueError(f"tipo no soportado por gateway_virtual: {tipo}")

        return pkt, portnum, rssi, snr, hops

    async def _bucle_emision(self) -> None:
        try:
            await self._bucle_emision_interno()
        finally:
            self.terminado.set()

    async def _bucle_emision_interno(self) -> None:
        await self._cliente_listo.wait()
        orden = itertools.count()
        cola: list[_TareaSim] = []

        # Escalonamos los nodos ligeramente para no enviar todos en el mismo milisegundo.
        nodos_ordenados = sorted(self._nodos.values(), key=lambda s: s.node_id)
        for idx, st in enumerate(nodos_ordenados):
            desfase = idx * 0.25
            heapq.heappush(cola, _TareaSim(desfase, next(orden), "latido", st.node_id))
            if st.modo is Modo.WEARABLE:
                heapq.heappush(cola, _TareaSim(desfase + 0.1, next(orden), "pos", st.node_id))
            elif st.node_id == self._gw_node_id:
                heapq.heappush(cola, _TareaSim(desfase + 0.2, next(orden), "telemetria", st.node_id))

        if self.ciclo_mayday:
            objetivo = next((s for s in nodos_ordenados if s.modo is Modo.WEARABLE), None)
            if objetivo is not None:
                heapq.heappush(cola, _TareaSim(90.0, next(orden), "mayday", objetivo.node_id))
                heapq.heappush(cola, _TareaSim(210.0, next(orden), "cancelacion", objetivo.node_id))

        cursor_sim = 0.0
        while cola:
            tarea = heapq.heappop(cola)
            if self.duracion_simulada_s is not None and tarea.t_sim_s > self.duracion_simulada_s:
                break
            espera_sim = max(0.0, tarea.t_sim_s - cursor_sim)
            if espera_sim > 0:
                await asyncio.sleep(espera_sim / self.aceleracion)
                cursor_sim = tarea.t_sim_s

            # Si no hay clientes listos en este momento, esperamos a que vuelva uno (sin descartar ni contar).
            while not any(self._clientes.values()):
                self._cliente_listo.clear()
                await self._cliente_listo.wait()

            st = self._nodos[tarea.node_id]
            if tarea.accion == "latido":
                await self._difundir_paquete(st, TipoEvento.LATIDO, tarea.t_sim_s)
                if st.node_id != self._gw_node_id:  # D123: el gateway solo anuncia su presencia
                    heapq.heappush(cola, _TareaSim(tarea.t_sim_s + self.t_latido_s, next(orden), "latido", st.node_id))
            elif tarea.accion == "pos":
                await self._difundir_paquete(st, TipoEvento.POS, tarea.t_sim_s)
                heapq.heappush(cola, _TareaSim(tarea.t_sim_s + self.t_pos_s, next(orden), "pos", st.node_id))
            elif tarea.accion == "telemetria":
                await self._difundir_paquete(st, TipoEvento.TELEMETRIA, tarea.t_sim_s)
                heapq.heappush(cola, _TareaSim(tarea.t_sim_s + T_USB_GW_S, next(orden), "telemetria", st.node_id))
            elif tarea.accion == "mayday":
                st.mayday_id = self._rng.randint(1, 0xFFFF_FFFF)
                st.n_envio = 0
                await self._difundir_paquete(st, TipoEvento.MAYDAY, tarea.t_sim_s)
            elif tarea.accion == "cancelacion":
                if st.mayday_id is not None:
                    await self._difundir_paquete(st, TipoEvento.CANCELACION, tarea.t_sim_s)

        self.terminado.set()


async def _ejecutar_cli(args: argparse.Namespace) -> None:
    params = config.cargar(args.config)
    equipos = leer_inventario(args.inventario)
    gw = GatewayVirtual(
        equipos,
        host=args.host,
        puerto=args.puerto,
        aceleracion=args.aceleracion,
        t_latido_s=float(params.estados.t_latido_s),
        t_pos_s=float(params.estados.t_min_s),
        nodo_desconocido=args.nodo_desconocido,
        ciclo_mayday=args.ciclo_mayday,
        duracion_simulada_s=args.duracion_s,
        semilla=args.semilla,
    )
    await gw.iniciar()
    try:
        if args.duracion_s is not None:
            await gw.terminado.wait()
        else:
            await asyncio.Event().wait()
    finally:
        await gw.detener()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1", help="dirección TCP donde escuchar (por defecto 127.0.0.1)")
    parser.add_argument("--puerto", type=int, default=4403, help="puerto TCP de Meshtastic (por defecto 4403)")
    parser.add_argument(
        "--inventario",
        type=Path,
        default=RAIZ_REPO / "config" / "nodos" / "inventario.csv",
        help="inventario CSV de nodos",
    )
    parser.add_argument("--config", type=Path, default=config.RUTA_PARAMETROS, help="archivo de parámetros")
    parser.add_argument("--aceleracion", type=float, default=1.0, help="factor de aceleración del reloj virtual")
    parser.add_argument("--nodo-desconocido", action="store_true", help="emite también un nodo fuera del inventario (D47)")
    parser.add_argument("--ciclo-mayday", action="store_true", help="emite un mayday y luego su cancelación")
    parser.add_argument("--duracion-s", type=float, default=None, help="detiene la emisión tras N segundos simulados")
    parser.add_argument("--semilla", type=int, default=42, help="semilla determinista para métricas RF")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(_ejecutar_cli(args))


if __name__ == "__main__":
    main()
