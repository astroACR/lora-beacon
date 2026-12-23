"""P7: clima manual (A15), PM y repetidores (D46, D76, D86), exportaciones CSV con BOM/UTM
(A12, A13, D58, D64), cierre (D49, D59) y reproducción desde evento.ts_rx (A21, SW-DAT-04).
"""

from __future__ import annotations

import codecs
import csv
import io
from datetime import datetime, timedelta, timezone

import anyio
import pytest
from fastapi.testclient import TestClient

from lora_beacon import config, db
from lora_beacon.db import personal
from lora_beacon.db.modelos import TipoBitacora, TipoEvento
from lora_beacon.ingest.modelo import EventoRadio
from lora_beacon.main import crear_app

CI = {"X-Perfil": "ci"}
RF = {"X-Perfil": "operador_rf"}
T0 = datetime(2026, 12, 2, 14, 32, tzinfo=timezone(timedelta(hours=-3)))

GW = 0x1B00_0201
REP = 0x1B00_0101
LB1 = 0x1B00_0001
LB2 = 0x1B00_0002
LAT, LON = -33.5520, -70.8700


class RelojFijo:
    def __init__(self, t: datetime = T0) -> None:
        self.t = t

    def __call__(self) -> datetime:
        return self.t

    def avanzar(self, **kw: float) -> datetime:
        self.t = self.t + timedelta(**kw)
        return self.t


@pytest.fixture
def env(tmp_path):
    ruta = tmp_path / "p7.db"
    reloj = RelojFijo()

    async def sembrar() -> None:
        bd = await db.abrir(ruta)
        async with bd.escribir() as tx:
            await personal.registrar_dispositivo(tx, "GW-01", "gateway", reloj.t, node_id=GW)
            await personal.registrar_dispositivo(tx, "REP-01", "repetidor", reloj.t, node_id=REP)
            await personal.registrar_dispositivo(tx, "LB-01", "wearable", reloj.t, node_id=LB1)
            await personal.registrar_dispositivo(tx, "LB-02", "wearable", reloj.t, node_id=LB2)
        await bd.cerrar()

    anyio.run(sembrar)
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=ruta, reloj=reloj)) as c:
        yield c, reloj, ruta


def radio(c: TestClient, *evs: EventoRadio) -> None:
    c.portal.call(c.app.state.procesador.procesar, list(evs))


def _leer_csv_bom(contenido: bytes) -> list[list[str]]:
    assert contenido.startswith(codecs.BOM_UTF8), "el CSV debe incluir BOM UTF-8"
    texto = contenido.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(texto)))


def test_sw_ui_11_a15_clima_manual_y_bitacora(env):
    c, reloj, _ = env
    assert c.put("/api/clima", json={"temp_c": 26}).status_code == 400
    assert c.put("/api/clima", json={}, headers=CI).status_code == 422

    r = c.post(
        "/api/incidentes",
        json={"nombre": "Forestal · Quebrada", "modo_sombra": True, "t_zona_min": 180},
        headers=CI,
    )
    assert r.status_code == 201
    reloj.avanzar(minutes=5)

    r = c.put(
        "/api/clima",
        json={
            "temp_c": 29.5,
            "humedad_pct": 24,
            "viento_kmh": 18,
            "viento_dir": "SO",
            "observacion": "Estación portátil PM",
        },
        headers=RF,
    )
    assert r.status_code == 200
    entidades = c.get("/api/estado").json()["entidades"]
    cl = entidades["clima"]
    assert cl["temp_c"] == 29.5
    assert cl["humedad_pct"] == 24
    assert cl["viento_kmh"] == 18
    assert cl["viento_dir"] == "SO"
    assert cl["fuente"] == "manual"
    assert cl["perfil"] == "operador_rf"

    bit = c.get("/api/bitacora").json()
    assert bit[-1]["tipo"] == TipoBitacora.CLIMA_ACTUALIZADO.value
    assert bit[-1]["perfil"] == "operador_rf"


def test_d76_d86_pm_manual_prevalece_sobre_gnss_y_revierte(env):
    c, reloj, _ = env
    c.post(
        "/api/incidentes",
        json={"nombre": "Incendio PM", "modo_sombra": False, "t_zona_min": 120},
        headers=CI,
    )

    # D86: apenas llega el GNSS del gateway, el PM aparece solo en esa posición.
    radio(c, EventoRadio(node_id=GW, tipo=TipoEvento.POS, ts_rx=reloj.t, lat=LAT, lon=LON))
    ent = c.get("/api/estado").json()["entidades"]
    assert ent["pm"]["fuente"] == "gateway_gnss"
    assert pytest.approx(ent["pm"]["posicion"]["lat"], abs=1e-5) == LAT

    # Corrección manual por UTM: manda sobre el GNSS.
    reloj.avanzar(minutes=2)
    r = c.put("/api/pm", json={"modo": "manual", "este": 326800, "norte": 6286200}, headers=RF)
    assert r.status_code == 200
    ent = c.get("/api/estado").json()["entidades"]
    assert ent["pm"]["fuente"] == "manual"
    assert ent["pm"]["posicion"]["utm"]["este"] == 326800
    assert ent["pm"]["posicion"]["utm"]["norte"] == 6286200
    assert ent["infra:GW-01"]["posicion_fuente"] == "manual"
    assert ent["infra:GW-01"]["posicion"]["utm"]["este"] == 326800
    assert pytest.approx(ent["infra:GW-01"]["posicion_gnss"]["lat"], abs=1e-5) == LAT

    # Un nuevo paquete GNSS del gateway NO mueve la posición corregida manualmente.
    reloj.avanzar(minutes=1)
    radio(c, EventoRadio(node_id=GW, tipo=TipoEvento.POS, ts_rx=reloj.t, lat=-33.5600, lon=-70.8800))
    ent = c.get("/api/estado").json()["entidades"]
    assert ent["pm"]["fuente"] == "manual"
    assert ent["pm"]["posicion"]["utm"]["este"] == 326800
    assert pytest.approx(ent["pm"]["posicion_gateway"]["lat"], abs=1e-5) == -33.5600

    # Volver al GNSS del gateway.
    reloj.avanzar(minutes=1)
    r = c.put("/api/pm", json={"modo": "gateway"}, headers=CI)
    assert r.status_code == 200
    ent = c.get("/api/estado").json()["entidades"]
    assert ent["pm"]["fuente"] == "gateway_gnss"
    assert pytest.approx(ent["pm"]["posicion"]["lat"], abs=1e-5) == -33.5600

    cambios_pm = [e for e in c.get("/api/bitacora").json() if e["tipo"] == TipoBitacora.PM_POSICION_CAMBIADA.value]
    assert [e["perfil"] for e in cambios_pm] == ["operador_rf", "ci"]


def test_q11_pm_manual_sin_gnss_del_gateway(env):
    c, reloj, _ = env
    assert "pm" not in c.get("/api/estado").json()["entidades"]
    assert c.put("/api/pm", json={"modo": "manual", "lat": LAT, "lon": LON}, headers=CI).status_code == 200
    ent = c.get("/api/estado").json()["entidades"]
    assert ent["pm"]["fuente"] == "manual"
    assert ent["pm"]["posicion_gateway"] is None

    reloj.avanzar(minutes=1)
    assert c.put("/api/pm", json={"modo": "gateway"}, headers=CI).status_code == 200
    assert "pm" not in c.get("/api/estado").json()["entidades"]


def test_sw_ui_05_d46_infra_posicion_manual_y_reversion(env):
    c, reloj, _ = env
    assert c.put("/api/infra/REP-99/posicion", json={"modo": "manual", "lat": LAT, "lon": LON}, headers=RF).status_code == 404
    assert c.put("/api/infra/LB-01/posicion", json={"modo": "manual", "lat": LAT, "lon": LON}, headers=RF).status_code == 409
    assert c.put("/api/infra/REP-01/posicion", json={"modo": "manual"}, headers=RF).status_code == 422

    radio(c, EventoRadio(node_id=REP, tipo=TipoEvento.POS, ts_rx=reloj.t, lat=LAT, lon=LON))
    reloj.avanzar(minutes=1)
    r = c.put("/api/infra/REP-01/posicion", json={"modo": "manual", "este": 327000, "norte": 6286500}, headers=RF)
    assert r.status_code == 200
    ent = c.get("/api/estado").json()["entidades"]
    assert ent["infra:REP-01"]["posicion_fuente"] == "manual"
    assert ent["infra:REP-01"]["posicion"]["utm"]["este"] == 327000

    reloj.avanzar(minutes=1)
    assert c.put("/api/infra/REP-01/posicion", json={"modo": "gnss"}, headers=RF).status_code == 200
    ent = c.get("/api/estado").json()["entidades"]
    assert ent["infra:REP-01"]["posicion_fuente"] == "gnss"
    assert pytest.approx(ent["infra:REP-01"]["posicion"]["lat"], abs=1e-5) == LAT


def test_sis_con_04_d64_llegada_por_bombero_y_primer_contacto_por_nodo(env):
    c, reloj, _ = env
    inc_id = c.post(
        "/api/incidentes",
        json={"nombre": "Forestal · Ñuble", "modo_sombra": True, "t_zona_min": 180},
        headers=CI,
    ).json()["id"]
    c.post("/api/enlaces", json={"dispositivo_id": "LB-01", "nombre": "Ñ. Muñoz"}, headers=CI)

    t_llegada = reloj.avanzar(minutes=2)
    radio(c, EventoRadio(node_id=LB1, tipo=TipoEvento.POS, ts_rx=t_llegada, lat=LAT, lon=LON))

    # Cambio de equipo (D63): la llegada sigue siendo t_llegada, pero LB-02 tiene su primer_contacto propio (D64).
    t_cambio = reloj.avanzar(minutes=10)
    assert c.post("/api/enlaces/LB-01/cambiar", json={"nuevo_dispositivo_id": "LB-02"}, headers=CI).status_code == 200
    t_lb2 = reloj.avanzar(minutes=1)
    radio(c, EventoRadio(node_id=LB2, tipo=TipoEvento.LATIDO, ts_rx=t_lb2, temp_c=35.0))

    ent = c.get("/api/estado").json()["entidades"]
    bombero = next(e for e in ent.values() if e["tipo"] == "bombero")
    assert bombero["hora_llegada"] == t_llegada.isoformat(timespec="milliseconds")
    assert bombero["primer_contacto"] == t_lb2.isoformat(timespec="milliseconds")
    assert t_cambio > t_llegada

    filas = _leer_csv_bom(c.get(f"/api/export/sci211.csv?incidente_id={inc_id}").content)
    # Encabezado provisorio CONAFOR + fila incidente + cabecera columnas + 1 fila para Ñ. Muñoz.
    assert "PROVISORIO" in filas[0][0]
    assert "CONAFOR" in filas[0][0]
    datos = filas[3:]
    assert len(datos) == 1
    assert datos[0][0] == "Ñ. Muñoz"
    assert "LB-01 -> LB-02" in datos[0][2]
    assert datos[0][5] == t_llegada.isoformat(timespec="milliseconds")


def test_sis_dat_02_sw_dat_03_a13_d49_d58_d59_cierre_y_exportaciones(env):
    c, reloj, _ = env
    inc_id = c.post(
        "/api/incidentes",
        json={"nombre": "Forestal · Cerro Área", "modo_sombra": True, "t_zona_min": 180},
        headers=CI,
    ).json()["id"]
    b1 = c.post("/api/enlaces", json={"dispositivo_id": "LB-01", "nombre": "Ñ. Muñoz"}, headers=CI).json()["bombero_id"]
    b2 = c.post("/api/enlaces", json={"dispositivo_id": "LB-02", "nombre": "J. Soto"}, headers=CI).json()["bombero_id"]
    cu_id = c.post(
        "/api/cuadrillas",
        json={"nombre": "C1", "miembros": [b1, b2], "lider_bombero_id": b1, "tarea": "Línea de contención norte"},
        headers=CI,
    ).json()["id"]

    reloj.avanzar(minutes=3)
    radio(
        c,
        EventoRadio(node_id=LB1, tipo=TipoEvento.POS, ts_rx=reloj.t, lat=LAT, lon=LON, rssi=-84, snr=7.5, hops=1),
        EventoRadio(
            node_id=LB2,
            tipo=TipoEvento.TELEMETRIA,
            ts_rx=reloj.t,
            bat_pct=76,
            channel_utilization=14.2,
            air_util_tx=1.1,
        ),
    )

    # Primer despliegue y repliegue, luego segundo despliegue abierto al cierre (D58, D59).
    reloj.avanzar(minutes=2)
    c.post(f"/api/cuadrillas/{cu_id}/desplegar", headers=CI)
    reloj.avanzar(minutes=20)
    c.post(f"/api/cuadrillas/{cu_id}/replegar", headers=CI)
    reloj.avanzar(minutes=5)
    c.post(f"/api/cuadrillas/{cu_id}/desplegar", headers=CI)

    # Mayday abierto bloquea el cierre (D49).
    reloj.avanzar(minutes=2)
    radio(c, EventoRadio(node_id=LB2, tipo=TipoEvento.MAYDAY, ts_rx=reloj.t, mayday_id=0xCAFE0001, lat=LAT, lon=LON))
    r_bloqueado = c.post(f"/api/incidentes/{inc_id}/cerrar", json={"replegar": []}, headers=CI)
    assert r_bloqueado.status_code == 409
    assert r_bloqueado.json()["detail"]["codigo"] == "maydays_sin_cerrar"

    # Cerrar mayday con "Confirmado por", luego cierre pide confirmación de D59 por cuadrilla desplegada.
    alarma_id = next(e["id"] for e in c.get("/api/estado").json()["entidades"].values() if e["tipo"] == "alarma")
    c.post(f"/api/alarmas/{alarma_id}/cerrar", json={"confirmado_por": "visual"}, headers=CI)

    r_aviso = c.post(f"/api/incidentes/{inc_id}/cerrar", json={"replegar": []}, headers=CI)
    assert r_aviso.status_code == 409
    det = r_aviso.json()["detail"]
    assert det["codigo"] == "cuadrillas_desplegadas"
    assert det["cuadrillas"][0]["nombre"] == "C1"

    reloj.avanzar(minutes=10)
    r_ok = c.post(f"/api/incidentes/{inc_id}/cerrar", json={"replegar": [cu_id]}, headers=CI)
    assert r_ok.status_code == 200
    assert c.get("/api/estado").json()["entidades"].get("incidente") is None

    # Los 4 CSV se exportan con BOM UTF-8, acentos y UTM WGS-84.
    for fmt in ("sci211", "sci204", "registro", "despliegues"):
        resp = c.get(f"/api/export/{fmt}.csv")
        assert resp.status_code == 200, fmt
        filas = _leer_csv_bom(resp.content)
        assert len(filas) >= 3, fmt
        # D107: las cuatro llevan la marca de modo sombra en la cabecera del incidente.
        cab = next(f for f in filas if "Incidente" in f)
        assert cab[cab.index("Modo sombra") + 1] in ("Sí", "No"), fmt

    sci211 = _leer_csv_bom(c.get("/api/export/sci211.csv").content)
    assert "PROVISORIO" in sci211[0][0]
    assert any("Ñ. Muñoz" in f and "19H" in f for f in sci211[3:])
    assert any("J. Soto" in f for f in sci211[3:])

    sci204 = _leer_csv_bom(c.get("/api/export/sci204.csv").content)
    assert "PROVISORIO" in sci204[0][0]
    assert any("C1" in f and "Línea de contención norte" in f for f in sci204[3:])

    reg = _leer_csv_bom(c.get("/api/export/registro.csv").content)
    assert any("19H" in f and "Ñ. Muñoz" in f for f in reg[2:])
    assert any("14.2" in f for f in reg[2:])

    desp = _leer_csv_bom(c.get("/api/export/despliegues.csv").content)
    assert len(desp) == 4  # cabecera + columnas + 2 despliegues (D58)
    assert desp[2][8] == "1200"  # 20 min primer despliegue
    assert desp[3][8] == "720"  # 12 min segundo despliegue


def test_sw_dat_04_a21_reproduccion_linea_de_tiempo_real(tmp_path):
    ruta = tmp_path / "demo_repro.db"
    p = config.cargar()
    t0 = T0
    with TestClient(crear_app(p, tmp_path, ruta_bd=ruta, demo=True, reloj=lambda: t0)) as c:
        inc_id = c.get("/api/estado").json()["entidades"]["incidente"]["id"]
        resp = c.get(f"/api/incidentes/{inc_id}/reproduccion")
        assert resp.status_code == 200
        datos = resp.json()
        assert datos["incidente"]["id"] == inc_id
        assert datos["duracion_s"] >= 11_000
        assert len(datos["cuadros"]) > 20
        # Cronológico estricto desde ts_rx
        tss = [q["ts"] for q in datos["cuadros"]]
        assert tss == sorted(tss)
        # Al final de la reproducción: los 20 bomberos, J. Soto en mayday, V. Morales inmóvil, N. Silva sin reporte.
        ultimo = datos["cuadros"][-1]
        por_nombre = {b["nombre"]: b for b in ultimo["bomberos"]}
        assert len(por_nombre) == 20
        assert por_nombre["J. Soto"]["estado"] == "mayday"
        assert por_nombre["V. Morales"]["estado"] == "inmovil"
        assert por_nombre["N. Silva"]["estado"] == "sin_reporte"
        assert len(datos["hitos"]) >= 2
        assert len(datos["rastros"]) >= 18
