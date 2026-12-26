"""Pruebas integradas de las decisiones y fixes D97–D101 (Ola 1)."""

from __future__ import annotations

import asyncio
import csv
import io
import json
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lora_beacon import config, db, privacidad
from lora_beacon.db import alarmas, eventos, incidentes, padron, personal
from lora_beacon.db.cuerpo_xlsx import generar_plantilla_xlsx
from lora_beacon.db.modelos import ConfirmadoPor, TipoDispositivo, TipoEvento, TipoIncidente
from lora_beacon.engine.foto import componer
from lora_beacon.engine.motor import Estado, EstadoAlarma, ParamsMotor, aplicar
from lora_beacon.export import a_csv
from lora_beacon.ingest.modelo import EventoRadio
from lora_beacon.ingest.procesador import Procesador
from lora_beacon.ingest.puerto_privado import EstadoLocal, Modo
from lora_beacon.ingest.serial_meshtastic import normalizar_paquete
from lora_beacon.main import crear_app

TZ = timezone(timedelta(hours=-3))


def _t(seg: int) -> datetime:
    return datetime(2026, 12, 16, 12, 0, 0, tzinfo=TZ) + timedelta(seconds=seg)


def test_a2_04_telemetry_app_no_borra_lo_que_trajo_el_latido() -> None:
    p = ParamsMotor.desde(config.cargar())
    n = aplicar(
        None,
        EventoRadio(
            node_id=0x1111,
            tipo=TipoEvento.LATIDO,
            ts_rx=_t(0),
            modo=Modo.WEARABLE,
            estado_local=EstadoLocal.MOVIMIENTO,
            contador=1,
            tiene_clave_gw=True,
            bat_pct=75,
        ),
        p,
    )
    tel_pkt = {
        "from": 0x1111,
        "decoded": {
            "portnum": "TELEMETRY_APP",
            "telemetry": {
                "deviceMetrics": {"batteryLevel": 74, "channelUtilization": 9.5, "airUtilTx": 1.2},
                "environmentMetrics": {"temperature": 22.0, "barometricPressure": 1012.3},
            },
        },
    }
    ev_tel = normalizar_paquete(tel_pkt, ts_rx=_t(30))
    assert ev_tel is not None
    assert ev_tel.temp_c is None
    assert ev_tel.temp_ambiente_c == 22.0

    n2 = aplicar(n, ev_tel, p)
    assert n2.temp_c is None  # D125: la temperatura no viaja por radio
    assert n2.temp_ambiente_c == 22.0
    assert n2.bat_pct == 74


def test_d100_mayday_ultima_pos_sin_ts_tx_reemplaza_posicion_obsoleta() -> None:
    p = ParamsMotor.desde(config.cargar())
    # Posición inicial fresca
    n = aplicar(
        None,
        EventoRadio(node_id=0x2222, tipo=TipoEvento.POS, ts_rx=_t(0), lat=-33.01, lon=-71.50, alt_m=100),
        p,
    )
    # Mayday con ts_tx=0 cuando la posición previa sigue fresca (< 135 s): se conserva la posición fresca
    n_fresco = aplicar(
        n,
        EventoRadio(
            node_id=0x2222,
            tipo=TipoEvento.MAYDAY,
            ts_rx=_t(40),
            ts_tx=None,
            mayday_id=0xABCDEF01,
            n_envio=0,
            lat=-33.02,
            lon=-71.51,
            alt_m=105,
        ),
        p,
    )
    assert n_fresco.posicion is not None and n_fresco.posicion.lat == pytest.approx(-33.01)

    # Mayday con ts_tx=0 cuando la posición previa superó umbral SIN REPORTE (>= 135 s): sí actualiza
    n_viejo = aplicar(
        n,
        EventoRadio(
            node_id=0x2222,
            tipo=TipoEvento.MAYDAY,
            ts_rx=_t(p.umbral_sin_reporte_s + 5),
            ts_tx=None,
            mayday_id=0xABCDEF02,
            n_envio=0,
            lat=-33.03,
            lon=-71.52,
            alt_m=110,
        ),
        p,
    )
    assert n_viejo.posicion is not None
    assert n_viejo.posicion.lat == pytest.approx(-33.03)
    assert n_viejo.posicion.ts is None


def test_d100_posible_reinicio_nodo_si_llega_latido_sin_mayday() -> None:
    p = ParamsMotor.desde(config.cargar())
    nid = 0x3333
    n = aplicar(
        None,
        EventoRadio(
            node_id=nid,
            tipo=TipoEvento.MAYDAY,
            ts_rx=_t(10),
            mayday_id=0xDEAD1234,
            n_envio=0,
        ),
        p,
    )
    # Llega latido con mayday_activo=0 posterior al inicio de la alarma
    n = aplicar(
        n,
        EventoRadio(
            node_id=nid,
            tipo=TipoEvento.LATIDO,
            ts_rx=_t(70),
            modo=Modo.WEARABLE,
            estado_local=EstadoLocal.SIN_DATO,
            contador=0,
            tiene_clave_gw=True,
            mayday_id=None,
        ),
        p,
    )
    al = alarmas.Alarma(
        id=1,
        incidente_id=1,
        node_id=nid,
        mayday_id=0xDEAD1234,
        dispositivo_id="LB-01",
        tipo="mayday",
        ts_inicio=_t(10),
        ts_ack=None,
        ack_por=None,
        ts_cancelacion=None,
        cancelado_por=None,
        ts_cierre=None,
        cierre_por=None,
        confirmado_por=None,
        confirmado_texto=None,
    )
    foto = componer(
        ahora=_t(75),
        p=p,
        incidente=None,
        bomberos={},
        dispositivos=[],
        asignaciones=[],
        cuadrillas=[],
        alarmas=[al],
        nodos={nid: n},
        node_ids_registrados=[nid],
    )
    assert len(foto.alarmas) == 1
    assert foto.alarmas[0].estado is EstadoAlarma.ACTIVA
    assert foto.alarmas[0].posible_reinicio_nodo is True


@pytest.mark.anyio
async def test_x06_caracterizar_promueve_nominal_sin_duplicar_y_restaura_ultimo_paquete(tmp_path: Path) -> None:
    ruta_bd = tmp_path / "test_x06.db"
    bd = await db.abrir(ruta_bd)
    try:
        async with bd.escribir() as tx:
            await tx.execute(
                "INSERT INTO companias (id, codigo, nombre, nombre_corto, color_hex, rango_inicio, rango_fin) "
                "VALUES (1, '1', 'Primera Cía', '1ª', '#1D4ED8', 0, 0)"
            )
            await padron.importar_csv_texto(
                tx,
                "numero_servicio,nombre,compania_id,rango,especialidades\n319,J. Perez,1,Voluntario,GTO Forestal\n",
            )
            await personal.registrar_dispositivo(tx, "LB-10", TipoDispositivo.WEARABLE, _t(0), node_id=0xAA0010)
            inc_id = await incidentes.abrir(
                tx, nombre="Inc X06", tipo=TipoIncidente.FORESTAL, modo_sombra=True, t_zona_min=120, t_rastro="30m", ts=_t(0), perfil="ci"
            )
            nom_bid, _ = await padron.agregar_nominal(tx, incidente_id=inc_id, ts=_t(5), perfil="ci", numero_servicio=319)

        proc = Procesador(bd, ParamsMotor.desde(config.cargar()), lambda: _t(15), periodo_evaluacion_s=1)
        await proc.iniciar()
        # Llega un latido del wearable LB-10 con numero_servicio=319 (mismo voluntario ya incorporado nominal!)
        ev = EventoRadio(
            node_id=0xAA0010,
            tipo=TipoEvento.LATIDO,
            ts_rx=_t(12),
            modo=Modo.WEARABLE,
            estado_local=EstadoLocal.MOVIMIENTO,
            contador=1,
            tiene_clave_gw=True,
            numero_servicio=319,
            bat_pct=92,
        )
        foto = await proc.procesar([ev])
        # Solo debe quedar 1 bombero enlazado con LB-10 y CONSERVANDO su bombero_id nominal
        activos_319 = [b for b in foto.bomberos if b.numero_servicio == 319]
        assert len(activos_319) == 1
        assert activos_319[0].bombero_id == nom_bid
        assert activos_319[0].dispositivo_id == "LB-10"
        assert activos_319[0].calculado.estado is not Estado.SIN_EQUIPO

        # Al reiniciar el procesador, ultimo_paquete se restaura desde la BD
        proc2 = Procesador(bd, ParamsMotor.desde(config.cargar()), lambda: _t(20), periodo_evaluacion_s=1)
        await proc2.iniciar()
        assert proc2.ultimo_paquete == _t(12)
    finally:
        await bd.cerrar()


@pytest.mark.anyio
async def test_a4_01_refrescar_y_procesar_serializados_con_lock(tmp_path: Path) -> None:
    ruta_bd = tmp_path / "test_lock.db"
    bd = await db.abrir(ruta_bd)
    try:
        async with bd.escribir() as tx:
            await personal.registrar_dispositivo(tx, "LB-20", TipoDispositivo.WEARABLE, _t(0), node_id=0xBB0020)
            await incidentes.abrir(
                tx, nombre="Inc Lock", tipo=TipoIncidente.FORESTAL, modo_sombra=True, t_zona_min=120, t_rastro="30m", ts=_t(0), perfil="ci"
            )
        proc = Procesador(bd, ParamsMotor.desde(config.cargar()), lambda: _t(30), periodo_evaluacion_s=1)
        await proc.iniciar()

        async def _refrescar_loop() -> None:
            for _ in range(15):
                await proc.refrescar()

        async def _procesar_loop() -> None:
            for i in range(15):
                await proc.procesar(
                    [
                        EventoRadio(
                            node_id=0xBB0020,
                            tipo=TipoEvento.LATIDO,
                            ts_rx=_t(10 + i),
                            modo=Modo.WEARABLE,
                            estado_local=EstadoLocal.MOVIMIENTO,
                            contador=i,
                            tiene_clave_gw=True,
                        )
                    ]
                )

        await asyncio.gather(_refrescar_loop(), _procesar_loop())
        assert proc.ultimo_paquete == _t(24)
    finally:
        await bd.cerrar()


def test_d101_token_lan_persistente_y_rotacion(tmp_path: Path) -> None:
    ruta_bd = tmp_path / "lan.db"
    p = config.cargar()

    with TestClient(crear_app(p, ruta_bd=ruta_bd, lan=True), client=("127.0.0.1", 50000)) as c_local:
        v_local = c_local.get("/api/version")
        assert v_local.status_code == 200
        datos_v = v_local.json()
        assert datos_v["requiere_token_pm"] is True
        token = datos_v["token_pm"]
        assert token
        # D113: con --lan también el laptop presenta el token, que recibió en /api/version
        assert c_local.get("/api/estado").status_code == 401
        assert c_local.get("/api/estado", headers={"X-Token-PM": token}).status_code == 200

    # Cliente remoto en LAN con el mismo servidor / BD (el token persiste en token_pm.local)
    app = crear_app(p, ruta_bd=ruta_bd, lan=True)
    with TestClient(app, client=("192.168.1.45", 50001)) as c_remoto:
        # /api/version remoto NO filtra el token pero sí avisa que lo requiere
        v_rem = c_remoto.get("/api/version").json()
        assert v_rem["requiere_token_pm"] is True
        assert "token_pm" not in v_rem
        assert all("token_pm=" not in u for u in v_rem["urls_lan"])

        # Sin token -> 401
        r_401 = c_remoto.get("/api/estado")
        assert r_401.status_code == 401
        assert r_401.json()["detail"]["codigo"] == "token_pm_requerido"

        # Con cabecera X-Token-PM o query ?token_pm= -> 200
        assert c_remoto.get("/api/estado", headers={"X-Token-PM": token}).status_code == 200
        assert c_remoto.get(f"/api/estado?token_pm={token}").status_code == 200

    # Rotar desde local invalida el token antiguo para el cliente remoto
    with TestClient(app, client=("127.0.0.1", 50002)) as c_local2:
        assert c_local2.post("/api/token-pm/rotar", headers={"X-Perfil": "ci"}).status_code == 401
        r_rot = c_local2.post("/api/token-pm/rotar", headers={"X-Perfil": "ci", "X-Token-PM": token})
        assert r_rot.status_code == 200
        token_nuevo = r_rot.json()["token_pm"]
        assert token_nuevo != token

    with TestClient(app, client=("192.168.1.45", 50003)) as c_remoto2:
        assert c_remoto2.get("/api/estado", headers={"X-Token-PM": token}).status_code == 401
        assert c_remoto2.get("/api/estado", headers={"X-Token-PM": token_nuevo}).status_code == 200


@pytest.mark.anyio
async def test_d101_privacidad_export_anonimo_pareo_xlsx_y_purga(tmp_path: Path) -> None:
    ruta_bd = tmp_path / "priv.db"
    bd = await db.abrir(ruta_bd)
    try:
        async with bd.escribir() as tx:
            await tx.execute(
                "INSERT INTO companias (id, codigo, nombre, nombre_corto, color_hex, rango_inicio, rango_fin) "
                "VALUES (1, '1', 'Primera Cía', '1ª', '#1D4ED8', 0, 0)"
            )
            await padron.importar_csv_texto(
                tx,
                "numero_servicio,nombre,compania_id,rango,especialidades\n501,Voluntario 90,1,Bombero,GTO Forestal\n",
            )
            await personal.registrar_dispositivo(tx, "LB-50", TipoDispositivo.WEARABLE, _t(0), node_id=0xCC0050)
            inc_id = await incidentes.abrir(
                tx, nombre="Inc Viejo", tipo=TipoIncidente.FORESTAL, modo_sombra=True, t_zona_min=120, t_rastro="30m", ts=_t(0), perfil="ci"
            )
            await padron.caracterizar_nodo(
                tx, incidente_id=inc_id, dispositivo_id="LB-50", ts=_t(5), perfil="ci", numero_servicio=501
            )
            await alarmas.registrar_mayday(tx, node_id=0xCC0050, mayday_id=0x11223344, ts=_t(20), incidente_id=inc_id)
            abiertas = await alarmas.abiertas(tx)
            await alarmas.cerrar(
                tx, abiertas[0].id, confirmado_por=ConfirmadoPor.VISUAL, confirmado_texto=None, ts=_t(30), perfil="ci"
            )
            await incidentes.cerrar(tx, inc_id, ts=_t(60), perfil="ci")
    finally:
        await bd.cerrar()

    # Exportar anonimizado
    pkg = tmp_path / "anon_pkg"
    llave = tmp_path / "datos" / "llave_pareo.local.json"
    res = privacidad.exportar_anonimo(ruta_bd, pkg, llave)
    assert not any(p.name.startswith("llave") for p in pkg.iterdir())
    assert res["voluntarios"] == 1
    assert res["incidentes"] == 1
    # El paquete anónimo no contiene el nombre ni el número de servicio en claro
    for nombre_csv in ("incidentes.csv", "asignaciones.csv", "bitacora.csv", "alarmas.csv", "eventos_rf.csv"):
        contenido = (pkg / nombre_csv).read_text(encoding="utf-8-sig")
        assert "Voluntario 90" not in contenido
        assert "501" not in contenido

    # Parear con padrón .xlsx sintético del Cuerpo (generado en memoria con openpyxl)
    xlsx_path = tmp_path / "padron.xlsx"
    xlsx_bytes = generar_plantilla_xlsx()
    # Inyectar voluntario 501 en la hoja Padron usando openpyxl
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes))
    ws_cia = wb["Companias"]
    ws_cia.delete_rows(2, ws_cia.max_row)
    ws_cia.append(["1", "Primera Compañía", "1ª Cía", "#1D4ED8", "", ""])
    ws_pad = wb["Padron"]
    ws_pad.delete_rows(2, ws_pad.max_row)
    ws_pad.append([501, "Voluntario 90", "1", "Bombero", "", "GTO Forestal"])
    wb.save(xlsx_path)

    res_par = privacidad.parear_con_padron(pkg, xlsx_path, ruta_llave=llave)
    assert Path(res_par["salida"]).parent == llave.parent
    assert res_par["pareados"] == 1
    filas_pareo = list(csv.DictReader(Path(res_par["salida"]).open("r", encoding="utf-8-sig")))
    assert filas_pareo[0]["nombre"] == "Voluntario 90"
    assert filas_pareo[0]["numero_servicio"] == "501"

    # Purgar incidentes anteriores a 30 días usando fecha futura
    res_pur = privacidad.purgar_antiguos(ruta_bd, dias=30, ahora=_t(0) + timedelta(days=45))
    assert res_pur["incidentes_purgados"] == 1


def test_a10_06_sanitizacion_csv_preserva_negativos() -> None:
    crudo = a_csv(
        [["valor", "lat", "peligro"], ["-88", "-33.0472", "=CMD('calc')"], ["+1", "@SUM(A1)", "\tX"]]
    ).decode("utf-8-sig")
    assert ",-33.0472," in crudo
    assert "-88," in crudo
    assert "'=CMD('calc')" in crudo
    assert "'@SUM(A1)" in crudo
