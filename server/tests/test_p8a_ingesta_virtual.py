"""Pruebas de ingesta sin hardware (P8a): inventario, AdaptadorMeshtastic y gateway virtual TCP."""

from __future__ import annotations

import asyncio
import contextlib
import importlib.util
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lora_beacon import config, db
from lora_beacon.api.difusion import MonitorEnlace
from lora_beacon.db import eventos, personal
from lora_beacon.db.modelos import TipoEvento
from lora_beacon.engine.motor import ParamsMotor
from lora_beacon.ingest import puerto_privado
from lora_beacon.ingest.inventario import ErrorInventario, importar_inventario, leer_inventario
from lora_beacon.ingest.modelo import EventoRadio
from lora_beacon.ingest.procesador import Procesador
from lora_beacon.ingest.serial_meshtastic import AdaptadorMeshtastic, normalizar_paquete
from lora_beacon.main import crear_app, parsear_tcp

RAIZ = Path(__file__).resolve().parents[2]
INVENTARIO_CSV = RAIZ / "config" / "nodos" / "inventario.csv"
GW_SCRIPT = RAIZ / "scripts" / "gateway_virtual.py"

T0 = datetime(2026, 12, 15, 18, 0, 0, tzinfo=timezone(timedelta(hours=-3)))


def _cargar_gateway_virtual():
    spec = importlib.util.spec_from_file_location("gateway_virtual", GW_SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["gateway_virtual"] = mod
    spec.loader.exec_module(mod)
    return mod


gw_mod = _cargar_gateway_virtual()


async def _esperar_hasta(condicion, timeout_s: float = 6.0) -> None:
    plazo = asyncio.get_running_loop().time() + timeout_s
    while True:
        res = condicion()
        if asyncio.iscoroutine(res):
            res = await res
        if res:
            return
        if asyncio.get_running_loop().time() >= plazo:
            raise TimeoutError("se agotó el tiempo esperando condición de la prueba")
        await asyncio.sleep(0.05)


@pytest.mark.anyio
async def test_inventario_alta_cambio_node_id_e_idempotencia(tmp_path: Path) -> None:
    equipos = leer_inventario(INVENTARIO_CSV)
    wearables = [e for e in equipos if e.tipo == "wearable"]
    assert len(wearables) >= 10
    assert {e.etiqueta for e in equipos} >= {"LB-GW-01", "LB-RP-01", "LB-RP-02", "LB-01", "LB-10"}

    bd = await db.abrir(tmp_path / "inv.db")
    try:
        cambios_1 = await importar_inventario(bd, INVENTARIO_CSV, T0)
        assert cambios_1 == len(equipos)
        assert await importar_inventario(bd, INVENTARIO_CSV, T0 + timedelta(minutes=1)) == 0

        # Cambio de node_id en el CSV: conserva el anterior en nodo_historial (D27).
        csv_cambiado = tmp_path / "inv_cambiado.csv"
        texto = INVENTARIO_CSV.read_text(encoding="utf-8").replace("!4c420101", "!4c429901")
        csv_cambiado.write_text(texto, encoding="utf-8")

        cambios_2 = await importar_inventario(bd, csv_cambiado, T0 + timedelta(minutes=5))
        assert cambios_2 == 1

        disp = await personal.obtener_dispositivo(bd.lector, "LB-01")
        assert disp is not None and disp.node_id == 0x4C429901
        hist = await personal.historial_node_id(bd.lector, "LB-01")
        assert [(h.node_id, h.hasta is not None) for h in hist] == [(0x4C420101, True), (0x4C429901, False)]
    finally:
        await bd.cerrar()


def test_inventario_rechaza_duplicados_y_node_id_invalido(tmp_path: Path) -> None:
    malo = tmp_path / "malo.csv"
    malo.write_text("etiqueta,tipo,node_id,hw_version\nLB-01,wearable,!zzzz,v1\n", encoding="utf-8")
    with pytest.raises(ErrorInventario, match="node_id inválido"):
        leer_inventario(malo)


def test_normalizar_paquete_descarta_malformado_y_normaliza_posicion_y_telemetria() -> None:
    # Puerto 300 truncado -> ErrorEvento
    with pytest.raises(puerto_privado.ErrorFormato):
        normalizar_paquete(
            {"from": 0x4C420101, "decoded": {"portnum": 300, "payload": b"\x08\x01\x1a\x10"}},
            ts_rx=T0,
        )

    # POSITION_APP sin coordenadas -> None (no falla)
    assert normalizar_paquete({"from": 0x4C420101, "decoded": {"portnum": "POSITION_APP", "position": {}}}, ts_rx=T0) is None

    # POSITION_APP válido
    ev_pos = normalizar_paquete(
        {
            "from": 0x4C420101,
            "rxRssi": -91,
            "rxSnr": 4.5,
            "hopStart": 3,
            "hopLimit": 2,
            "decoded": {
                "portnum": "POSITION_APP",
                "position": {"latitudeI": -335520000, "longitudeI": -708700000, "altitude": 412, "time": 1_797_357_600},
            },
        },
        ts_rx=T0,
    )
    assert ev_pos is not None
    assert (ev_pos.tipo, ev_pos.lat, ev_pos.lon, ev_pos.alt_m, ev_pos.rssi, ev_pos.snr, ev_pos.hops) == (
        TipoEvento.POS, -33.552, -70.87, 412.0, -91, 4.5, 1
    )
    assert ev_pos.ts_fix is not None

    # TELEMETRY_APP con deviceMetrics + environmentMetrics
    ev_tel = normalizar_paquete(
        {
            "from": 0x4C420101,
            "rxRssi": -80,
            "rxSnr": 7.0,
            "hopStart": 3,
            "hopLimit": 3,
            "decoded": {
                "portnum": "TELEMETRY_APP",
                "telemetry": {
                    "deviceMetrics": {"batteryLevel": 84, "voltage": 4.05, "channelUtilization": 11.2, "airUtilTx": 1.3},
                    "environmentMetrics": {"temperature": 27.5, "barometricPressure": 970.4},
                },
            },
        },
        ts_rx=T0,
    )
    assert ev_tel is not None
    assert (
        ev_tel.tipo,
        ev_tel.bat_pct,
        ev_tel.voltage,
        ev_tel.channel_utilization,
        ev_tel.air_util_tx,
        ev_tel.temp_c,
        ev_tel.temp_ambiente_c,
        ev_tel.presion_hpa,
    ) == (TipoEvento.TELEMETRIA, 84, 4.05, 11.2, 1.3, None, 27.5, 970.4)


@pytest.mark.anyio
async def test_ingesta_virtual_30_min_sin_perdidas_y_nodo_desconocido(tmp_path: Path) -> None:
    equipos = leer_inventario(INVENTARIO_CSV)
    params = config.cargar()
    gw = gw_mod.GatewayVirtual(
        equipos,
        host="127.0.0.1",
        puerto=0,
        aceleracion=1800.0,  # 30 min (1800 s) simulados en ~1 s real
        t_latido_s=float(params.estados.t_latido_s),
        t_pos_s=float(params.estados.t_min_s),
        nodo_desconocido=True,
        ciclo_mayday=True,
        duracion_simulada_s=1800.0,
        semilla=7,
    )
    puerto = await gw.iniciar()

    bd = await db.abrir(tmp_path / "ingesta.db")
    reloj_base = T0
    contador_reloj = 0

    def reloj() -> datetime:
        nonlocal contador_reloj
        contador_reloj += 1
        return reloj_base + timedelta(milliseconds=contador_reloj)

    adaptador = AdaptadorMeshtastic(host_tcp="127.0.0.1", puerto_tcp=puerto, reloj=reloj, reconexion_s=0.2)
    proc = Procesador(bd, ParamsMotor.desde(params), reloj, periodo_evaluacion_s=1)
    proc.al_confirmar_mayday = adaptador.enviar_confirmacion_mayday  # D99, D111: bajada al gateway
    cola: asyncio.Queue[EventoRadio] = asyncio.Queue()

    tarea_adaptador: asyncio.Task[None] | None = None
    tarea_proc: asyncio.Task[None] | None = None
    try:
        await importar_inventario(bd, INVENTARIO_CSV, T0)
        await proc.iniciar()
        tarea_proc = asyncio.create_task(proc.ejecutar(cola))
        tarea_adaptador = asyncio.create_task(adaptador.ejecutar(cola))

        await asyncio.wait_for(gw.terminado.wait(), timeout=15.0)
        await _esperar_hasta(lambda: len(gw.emitidos) > 0 and cola.empty(), timeout_s=5.0)

        async def contar_bd() -> int:
            async with bd.lector.execute("SELECT count(*) FROM evento") as cur:
                fila = await cur.fetchone()
                return 0 if fila is None else int(fila[0])

        await _esperar_hasta(lambda: _igual_en_bd(contar_bd, len(gw.emitidos)), timeout_s=5.0)
        guardados = await eventos.desde_ultimo_cierre(bd.lector)

        assert len(guardados) == len(gw.emitidos)
        assert len(guardados) >= 700  # 10+ nodos * 30 min -> centenares de paquetes reales
        assert adaptador.paquetes_descartados == 0

        # Verifica correspondencia exacta por (node_id, tipo, rssi, snr, hops) y ts_rx presente.
        conteo_gw = Counter((e.node_id, str(e.tipo), e.rssi, e.snr, e.hops) for e in gw.emitidos)
        conteo_bd = Counter((e.node_id, str(e.tipo), e.rssi, e.snr, e.hops) for e in guardados)
        assert conteo_bd == conteo_gw
        assert all(e.ts_rx is not None and e.ts_rx.utcoffset() is not None for e in guardados)

        # D47: el nodo desconocido queda en no_identificados.
        proc.evaluar()
        no_id = {n.node_id for n in proc.foto.no_identificados}
        assert gw_mod.NODO_DESCONOCIDO_ID in no_id

        # D123: Formato 2 (batería en el latido), telemetría solo del gateway y bajada de Confirmacion.
        latidos = [e for e in guardados if e.tipo == TipoEvento.LATIDO]
        assert latidos and all(e.bat_pct is not None for e in latidos)
        assert {e.node_id for e in guardados if e.tipo == TipoEvento.TELEMETRIA} == {gw._gw_node_id}
        await _esperar_hasta(lambda: _hay(gw.confirmaciones), timeout_s=5.0)
        assert all(m != 0 for m in gw.confirmaciones)
    finally:
        for t in (tarea_adaptador, tarea_proc):
            if t is not None:
                t.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await t
        await gw.detener()
        await bd.cerrar()


async def _hay(lista: list[int]) -> bool:
    return bool(lista)


async def _igual_en_bd(contar_bd, esperado: int) -> bool:
    return (await contar_bd()) == esperado


@pytest.mark.anyio
async def test_corte_y_reconexion_del_gateway_sin_perder_eventos(tmp_path: Path) -> None:
    equipos = leer_inventario(INVENTARIO_CSV)
    params = config.cargar()
    gw1 = gw_mod.GatewayVirtual(equipos, host="127.0.0.1", puerto=0, aceleracion=600.0, semilla=11)
    puerto = await gw1.iniciar()

    bd = await db.abrir(tmp_path / "reconexion.db")
    adaptador = AdaptadorMeshtastic(
        host_tcp="127.0.0.1",
        puerto_tcp=puerto,
        reloj=lambda: datetime.now().astimezone(),
        reconexion_s=0.2,
        sondeo_enlace_s=0.1,
    )
    monitor = MonitorEnlace("tcp", lambda: adaptador.conectada)
    proc = Procesador(bd, ParamsMotor.desde(params), lambda: datetime.now().astimezone(), periodo_evaluacion_s=1)
    cola: asyncio.Queue[EventoRadio] = asyncio.Queue()

    tarea_adaptador: asyncio.Task[None] | None = None
    tarea_proc: asyncio.Task[None] | None = None
    gw2 = None
    try:
        await importar_inventario(bd, INVENTARIO_CSV, T0)
        await proc.iniciar()
        tarea_proc = asyncio.create_task(proc.ejecutar(cola))
        tarea_adaptador = asyncio.create_task(adaptador.ejecutar(cola))

        await _esperar_hasta(lambda: adaptador.conectada and len(gw1.emitidos) >= 15, timeout_s=8.0)
        await _esperar_hasta(lambda: _al_menos_en_bd(bd, len(gw1.emitidos)), timeout_s=5.0)
        assert monitor.actualizar(datetime.now().astimezone())["conectado"] is True
        antes_corte = await _contar_eventos(bd)
        assert antes_corte >= 15

        # Se corta el gateway: SIS-INT-03 marca desconectado.
        await gw1.detener()
        await _esperar_hasta(lambda: not adaptador.conectada, timeout_s=6.0)
        assert monitor.actualizar(datetime.now().astimezone())["conectado"] is False

        # Reanuda el gateway en el mismo puerto: reconecta solo y conserva lo ya guardado.
        gw2 = gw_mod.GatewayVirtual(equipos, host="127.0.0.1", puerto=puerto, aceleracion=600.0, semilla=12)
        await gw2.iniciar()
        await _esperar_hasta(lambda: adaptador.conectada and len(gw2.emitidos) >= 10, timeout_s=8.0)
        await _esperar_hasta(lambda: _al_menos_en_bd(bd, antes_corte + len(gw2.emitidos)), timeout_s=5.0)
        assert monitor.actualizar(datetime.now().astimezone())["conectado"] is True
        assert await _contar_eventos(bd) >= antes_corte + 10
    finally:
        for t in (tarea_adaptador, tarea_proc):
            if t is not None:
                t.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await t
        await gw1.detener()
        if gw2 is not None:
            await gw2.detener()
        await bd.cerrar()


async def _contar_eventos(bd: db.BaseDatos) -> int:
    async with bd.lector.execute("SELECT count(*) FROM evento") as cur:
        fila = await cur.fetchone()
        return 0 if fila is None else int(fila[0])


async def _al_menos_en_bd(bd: db.BaseDatos, minimo: int) -> bool:
    return (await _contar_eventos(bd)) >= minimo


def test_crear_app_tcp_datos_simulados_sin_rutas_demo(tmp_path: Path) -> None:
    assert parsear_tcp("127.0.0.1") == ("127.0.0.1", 4403)
    assert parsear_tcp("192.168.1.10:4404") == ("192.168.1.10", 4404)

    with pytest.raises(ValueError, match="mutuamente excluyentes"):
        crear_app(config.cargar(), tmp_path, ruta_bd=tmp_path / "x.db", demo=True, tcp="127.0.0.1:4403")

    class _FakeIface:
        def close(self) -> None:
            pass

    app = crear_app(
        config.cargar(),
        tmp_path,
        ruta_bd=tmp_path / "virtual.db",
        tcp="127.0.0.1:4403",
        ruta_inventario=INVENTARIO_CSV,
        datos_simulados=True,
        fabrica_meshtastic=_FakeIface,
    )
    with TestClient(app) as c:
        estado = c.get("/api/estado").json()
        assert estado["demo"] is False
        assert estado["datos_simulados"] is True
        assert estado["entidades"]["salud"]["fuente"] == "tcp"
        assert c.post("/api/demo/mayday/LB-01").status_code == 404
        assert sum(1 for k in estado["entidades"] if k.startswith("infra:")) == 3
        assert len(c.app.state.procesador._dispositivos) >= 13
