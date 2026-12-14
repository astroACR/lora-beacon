"""API REST (contrato B4): acciones con X-Perfil y bitácora, foto con seq, D31, D47, D49, D56–D59.

El servidor corre con TestClient sobre una BD sembrada con equipos registrados. Los paquetes de
radio se entregan al procesador por el portal del cliente (sin cola ni esperas). El SSE de punta a
punta está en test_sse_e2e.py.
"""

from __future__ import annotations

from datetime import datetime

import anyio
import pytest
from fastapi.testclient import TestClient

from lora_beacon import config, db
from lora_beacon.db import personal
from lora_beacon.db.modelos import TipoBitacora, TipoEvento
from lora_beacon.ingest.modelo import EventoRadio
from lora_beacon.main import crear_app

CI = {"X-Perfil": "ci"}
AYUDANTE = {"X-Perfil": "ayudante_general"}
RF = {"X-Perfil": "operador_rf"}
NODOS = {"LB-01": 0x1B00_0001, "LB-02": 0x1B00_0002, "LB-03": 0x1B00_0003, "LB-04": 0x1B00_0004}
REP = 0x1B00_0101
AJENO = 0x0BAD_CAFE
LAT, LON = -33.3205, -70.6452


def ahora() -> datetime:
    return datetime.now().astimezone()


@pytest.fixture
def cliente(tmp_path):
    ruta = tmp_path / "api.db"

    async def sembrar() -> None:
        bd = await db.abrir(ruta)
        async with bd.escribir() as tx:
            for etiqueta, nodo in NODOS.items():
                await personal.registrar_dispositivo(tx, etiqueta, "wearable", ahora(), node_id=nodo)
            await personal.registrar_dispositivo(tx, "REP-01", "repetidor", ahora(), node_id=REP)
        await bd.cerrar()

    anyio.run(sembrar)
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=ruta)) as c:
        yield c


def radio(c: TestClient, *eventos: EventoRadio) -> None:
    """Paquetes recibidos por el gateway, directo al procesador."""
    c.portal.call(c.app.state.procesador.procesar, list(eventos))


def ev(node_id: int, tipo: str, **kw) -> EventoRadio:
    return EventoRadio(node_id=node_id, tipo=TipoEvento(tipo), ts_rx=ahora(), **kw)


def entidades(c: TestClient) -> dict:
    return c.get("/api/estado").json()["entidades"]


def de_tipo(c: TestClient, tipo: str) -> list[dict]:
    return [e for e in entidades(c).values() if e["tipo"] == tipo]


def ok(r, status: int = 200) -> dict:
    assert r.status_code == status, r.text
    return r.json()


def falla(r, status: int, codigo: str) -> dict:
    assert r.status_code == status, r.text
    detalle = r.json()["detail"]
    assert detalle["codigo"] == codigo, detalle
    return detalle


def abrir(c: TestClient, **kw) -> int:
    cuerpo = {"nombre": "Forestal · Sector cerro norte", "modo_sombra": True, "t_zona_min": 180, **kw}
    return ok(c.post("/api/incidentes", json=cuerpo, headers=CI), 201)["id"]


def enlazar(c: TestClient, etiqueta: str, nombre: str, headers=CI) -> dict:
    return ok(c.post("/api/enlaces", json={"dispositivo_id": etiqueta, "nombre": nombre}, headers=headers), 201)


def bitacora(c: TestClient, incidente_id: int | None = None) -> list[dict]:
    params = {} if incidente_id is None else {"incidente_id": incidente_id}
    return ok(c.get("/api/bitacora", params=params))


# --- Perfil ----------------------------------------------------------------------------------

ACCIONES = [
    ("post", "/api/incidentes", {"nombre": "X", "modo_sombra": True, "t_zona_min": 60}),
    ("patch", "/api/incidentes/1", {"t_zona_min": 90}),
    ("post", "/api/incidentes/1/cerrar", None),
    ("post", "/api/enlaces", {"dispositivo_id": "LB-01", "nombre": "P. Rojas"}),
    ("post", "/api/enlaces/LB-01/desenlazar", {"motivo": "sale_del_incidente"}),
    ("post", "/api/enlaces/LB-01/cambiar", {"nuevo_dispositivo_id": "LB-02"}),
    ("post", "/api/cuadrillas", {"nombre": "C1"}),
    ("patch", "/api/cuadrillas/1", {"tarea": "x"}),
    ("put", "/api/cuadrillas/orden", {"cuadrillas": [1]}),
    ("post", "/api/cuadrillas/1/desplegar", None),
    ("post", "/api/cuadrillas/1/replegar", None),
    ("post", "/api/alarmas/1/reconocer", None),
    ("post", "/api/alarmas/1/cerrar", {"confirmado_por": "visual"}),
    ("post", "/api/nodos/!0badcafe/identificar", {"dispositivo_id": "LB-09", "tipo": "wearable"}),
    ("post", "/api/cuadrillas/1/disolver", None),  # P5
    ("post", "/api/nodos/!0badcafe/ajeno", {"ajeno": True}),  # P5 (D77)
]


@pytest.mark.parametrize("metodo, ruta, cuerpo", ACCIONES)
def test_sis_con_09_sw_asg_04_toda_accion_exige_el_perfil(cliente, metodo, ruta, cuerpo):
    kw = {} if cuerpo is None else {"json": cuerpo}
    falla(cliente.request(metodo, ruta, **kw), 400, "sin_perfil")
    falla(cliente.request(metodo, ruta, headers={"X-Perfil": "jefe"}, **kw), 400, "perfil_desconocido")
    assert cliente.get("/api/estado").json()["seq"] == 1  # nada cambió


# --- Lectura ---------------------------------------------------------------------------------


def test_b4_estado_con_seq_parametros_y_sin_incidente(cliente):
    e = cliente.get("/api/estado").json()
    assert e["seq"] == 1 and e["instancia"] and e["demo"] is False
    assert e["parametros"]["umbral_sin_reporte_s"] == 135  # D42
    assert set(e["entidades"]) == {"salud", "infra:REP-01"}
    assert e["entidades"]["salud"] == {"tipo": "salud", "fuente": None, "conectado": False, "desde": e["ahora"]}


def test_sis_int_03_salud_sin_fuente(cliente):
    s = ok(cliente.get("/api/salud"))
    assert (s["fuente"], s["conectado"], s["ultimo_paquete"]) == (None, False, None)
    assert s["segundos_sin_enlace"] >= 0
    radio(cliente, ev(REP, "latido"))
    s = ok(cliente.get("/api/salud"))
    assert s["ultimo_paquete"] is not None and 0 <= s["segundos_desde_ultimo_paquete"] < 5


# --- Incidente -------------------------------------------------------------------------------


def test_a3_abrir_incidente_valida_y_fija_el_modo_sombra(cliente):
    cuerpo = {"nombre": "Forestal", "t_zona_min": 180}
    assert cliente.post("/api/incidentes", json=cuerpo, headers=CI).status_code == 422  # falta modo_sombra
    assert cliente.post("/api/incidentes", json={**cuerpo, "modo_sombra": "sí"}, headers=CI).status_code == 422
    falla(cliente.post("/api/incidentes", json={**cuerpo, "modo_sombra": True, "t_rastro": "2h"}, headers=CI), 422, "t_rastro_invalido")
    inc = abrir(cliente)
    falla(cliente.post("/api/incidentes", json={**cuerpo, "modo_sombra": False}, headers=CI), 409, "incidente_abierto")
    i = entidades(cliente)["incidente"]
    assert (i["id"], i["modo_sombra"], i["t_zona_min"], i["t_rastro"]) == (inc, True, 180, "30m")

    seq = cliente.get("/api/estado").json()["seq"]
    r = ok(cliente.patch(f"/api/incidentes/{inc}", json={"t_zona_min": 120, "t_rastro": "1h"}, headers=AYUDANTE))
    assert r["seq"] == seq + 1
    i = entidades(cliente)["incidente"]
    assert (i["t_zona_min"], i["t_rastro"], i["modo_sombra"]) == (120, "1h", True)
    falla(cliente.patch("/api/incidentes/99", json={"t_zona_min": 1}, headers=CI), 404, "incidente_desconocido")
    e = [x for x in bitacora(cliente) if x["tipo"] == TipoBitacora.INCIDENTE_PARAMETROS]
    assert e[0]["perfil"] == "ayudante_general" and e[0]["detalle"]["despues"] == {"t_zona_min": 120, "t_rastro": "1h"}


def test_nombre_incidente_pendiente_se_asigna_una_sola_vez(cliente):
    r = ok(cliente.post("/api/incidentes", json={"modo_sombra": True, "t_zona_min": 180}, headers=CI), 201)
    inc = r["id"]
    assert entidades(cliente)["incidente"]["nombre"] == ""

    r = ok(cliente.patch(f"/api/incidentes/{inc}", json={"nombre": "  Forestal Peñaflor  "}, headers=CI))
    assert r["seq"] > 0
    assert entidades(cliente)["incidente"]["nombre"] == "Forestal Peñaflor"
    falla(cliente.patch(f"/api/incidentes/{inc}", json={"nombre": "Otro nombre"}, headers=CI), 409, "conflicto")
    assert entidades(cliente)["incidente"]["nombre"] == "Forestal Peñaflor"


# --- Enlaces ---------------------------------------------------------------------------------


def test_sis_con_07_sw_int_03_enlace_avisa_sin_impedirlo(cliente):
    falla(cliente.post("/api/enlaces", json={"dispositivo_id": "LB-01", "nombre": "P. Rojas"}, headers=CI), 409, "sin_incidente")
    abrir(cliente)
    radio(cliente, ev(NODOS["LB-02"], "telemetria", bat_pct=14), ev(NODOS["LB-02"], "latido", tiene_clave_gw=False))
    radio(cliente, ev(NODOS["LB-03"], "latido", tiene_clave_gw=True))
    assert enlazar(cliente, "LB-01", "P. Rojas")["avisos"] == ["sin_reporte", "clave_gateway_sin_informar"]  # D54
    assert enlazar(cliente, "LB-02", "M. Díaz")["avisos"] == ["bateria_baja", "sin_clave_gateway"]
    assert enlazar(cliente, "LB-03", "F. Muñoz")["avisos"] == []
    nombres = sorted(b["nombre"] for b in de_tipo(cliente, "bombero"))
    assert nombres == ["F. Muñoz", "M. Díaz", "P. Rojas"]


def test_sw_ui_07_cada_bombero_trae_sus_avisos_de_enlace(cliente):
    # P4: la pantalla de enlace previo muestra los avisos sin derivarlos; son los mismos que
    # responde el enlace y cambian por SSE cuando el equipo reporta.
    abrir(cliente)
    radio(cliente, ev(NODOS["LB-02"], "telemetria", bat_pct=14), ev(NODOS["LB-02"], "latido", tiene_clave_gw=False))
    respuesta = enlazar(cliente, "LB-02", "M. Díaz")["avisos"]
    enlazar(cliente, "LB-01", "P. Rojas")
    avisos = {b["dispositivo_id"]: b["avisos_enlace"] for b in de_tipo(cliente, "bombero")}
    assert avisos == {"LB-02": respuesta, "LB-01": ["sin_reporte", "clave_gateway_sin_informar"]}
    radio(cliente, ev(NODOS["LB-01"], "latido", tiene_clave_gw=True))
    avisos = {b["dispositivo_id"]: b["avisos_enlace"] for b in de_tipo(cliente, "bombero")}
    assert avisos["LB-01"] == []


def test_p4_parametros_de_la_interfaz_con_las_opciones_de_t_zona(cliente):
    p = cliente.get("/api/estado").json()["parametros"]
    assert p["t_zona_opciones_min"] == [120, 180, 240]
    assert (p["pulso_sse_s"], p["zona_utm"], p["hemisferio"]) == (2, 19, "S")


def test_sw_asg_05_enlaces_rechazados_y_reasignacion_confirmada(cliente):
    abrir(cliente)
    falla(cliente.post("/api/enlaces", json={"dispositivo_id": "LB-99", "nombre": "X"}, headers=CI), 404, "equipo_desconocido")
    falla(cliente.post("/api/enlaces", json={"dispositivo_id": "REP-01", "nombre": "X"}, headers=CI), 409, "no_es_wearable")
    rojas = enlazar(cliente, "LB-01", "P. Rojas")["bombero_id"]
    d = falla(cliente.post("/api/enlaces", json={"dispositivo_id": "LB-01", "nombre": "A. Pérez"}, headers=CI), 409, "equipo_asignado")
    assert d["bombero_id"] == rojas and "P. Rojas" in d["mensaje"]
    ok(cliente.post("/api/enlaces", json={"dispositivo_id": "LB-01", "nombre": "A. Pérez", "reasignar": True}, headers=CI), 201)
    assert [b["nombre"] for b in de_tipo(cliente, "bombero")] == ["A. Pérez"]
    cerrada = next(e for e in bitacora(cliente) if e["tipo"] == TipoBitacora.ASIGNACION_CERRADA)
    assert cerrada["detalle"]["motivo"] == "error_de_enlace"  # D63

    radio(cliente, ev(NODOS["LB-01"], "latido"))  # reporta: sin aviso que confirmar
    ok(cliente.post("/api/enlaces/LB-01/desenlazar", json={"motivo": "sale_del_incidente"}, headers=RF))
    assert de_tipo(cliente, "bombero") == []
    falla(cliente.post("/api/enlaces/LB-01/desenlazar", json={"motivo": "sale_del_incidente"}, headers=CI), 404, "sin_enlace")
    tipos = [(e["tipo"], e["perfil"]) for e in bitacora(cliente)]
    assert tipos[-1] == (TipoBitacora.ASIGNACION_CERRADA, "operador_rf")
    abierta = next(e for e in bitacora(cliente) if e["tipo"] == TipoBitacora.ASIGNACION_ABIERTA)
    assert abierta["detalle"]["nombre"] == "P. Rojas"


# --- Cuadrillas (SW-ASG-01, 03, 04; D56, D57, D58, D59) --------------------------------------


def test_cuadrillas_armar_editar_desplegar_ordenar_y_cerrar_con_aviso(cliente):
    inc = abrir(cliente)
    b = {n: enlazar(cliente, e, n)["bombero_id"] for e, n in (("LB-01", "P. Rojas"), ("LB-02", "M. Díaz"), ("LB-03", "F. Muñoz"))}
    falla(cliente.post("/api/cuadrillas", json={"nombre": "C1", "miembros": [999]}, headers=CI), 409, "bombero_sin_enlace")
    c1 = ok(cliente.post("/api/cuadrillas", json={
        "nombre": "C1", "miembros": [b["P. Rojas"], b["M. Díaz"]], "lider_bombero_id": b["P. Rojas"],
        "tarea": "Línea de contención norte", "unidad_sci": "Div. A"}, headers=CI), 201)["id"]
    c2 = ok(cliente.post("/api/cuadrillas", json={"nombre": "C2"}, headers=AYUDANTE), 201)["id"]

    ok(cliente.patch(f"/api/cuadrillas/{c1}", json={"agregar": [b["F. Muñoz"]], "lider_bombero_id": None}, headers=CI))
    cu = entidades(cliente)[f"cuadrilla:{c1}"]
    assert (cu["lider_bombero_id"], cu["miembros"], cu["orden"]) == (None, [b["P. Rojas"], b["M. Díaz"], b["F. Muñoz"]], 1)
    ok(cliente.patch(f"/api/cuadrillas/{c1}", json={"lider_bombero_id": b["F. Muñoz"], "retirar": [b["M. Díaz"]],
                                                    "tarea": "Cortafuego sur"}, headers=CI))
    cu = entidades(cliente)[f"cuadrilla:{c1}"]
    assert (cu["miembros"], cu["tarea"], cu["desplegada_desde"]) == ([b["F. Muñoz"], b["P. Rojas"]], "Cortafuego sur", None)
    falla(cliente.patch("/api/cuadrillas/99", json={"tarea": "x"}, headers=CI), 404, "cuadrilla_desconocida")

    # D56: desplegar inicia el tiempo de la cuadrilla y de sus integrantes.
    ok(cliente.post(f"/api/cuadrillas/{c1}/desplegar", headers=CI))
    e = entidades(cliente)
    assert e[f"cuadrilla:{c1}"]["desplegada_desde"] is not None and not e[f"cuadrilla:{c1}"]["alerta_t_zona"]
    filas = {x["nombre"]: x for x in e.values() if x["tipo"] == "bombero"}
    assert filas["F. Muñoz"]["desplegado_desde"] == e[f"cuadrilla:{c1}"]["desplegada_desde"]
    assert filas["F. Muñoz"]["lider"] and filas["F. Muñoz"]["orden"] == 0
    assert filas["M. Díaz"]["desplegado_desde"] is None and filas["M. Díaz"]["cuadrilla_id"] is None
    falla(cliente.post(f"/api/cuadrillas/{c1}/desplegar", headers=CI), 409, "conflicto")
    falla(cliente.post(f"/api/cuadrillas/{c2}/replegar", headers=CI), 409, "conflicto")

    # D57: el CI reordena.
    falla(cliente.put("/api/cuadrillas/orden", json={"cuadrillas": [c2]}, headers=CI), 409, "conflicto")
    ok(cliente.put("/api/cuadrillas/orden", json={"cuadrillas": [c2, c1]}, headers=CI))
    e = entidades(cliente)
    assert (e[f"cuadrilla:{c2}"]["orden"], e[f"cuadrilla:{c1}"]["orden"]) == (1, 2)

    # D59: cerrar con una cuadrilla desplegada avisa con hora, integrantes, tarea y zona aproximada.
    radio(cliente, ev(NODOS["LB-01"], "pos", lat=LAT, lon=LON), ev(NODOS["LB-03"], "pos", lat=LAT + 0.001, lon=LON))
    d = falla(cliente.post(f"/api/incidentes/{inc}/cerrar", headers=CI), 409, "cuadrillas_desplegadas")
    (aviso,) = d["cuadrillas"]
    assert (aviso["id"], aviso["nombre"], aviso["tarea"]) == (c1, "C1", "Cortafuego sur")
    assert aviso["desplegada_desde"] == e[f"cuadrilla:{c1}"]["desplegada_desde"]
    assert [i["nombre"] for i in aviso["integrantes"]] == ["F. Muñoz", "P. Rojas"]
    zona = aviso["zona_aproximada"]
    assert zona["posiciones"] == 2 and zona["utm"]["zona"] == 19 and zona["utm"]["letra"] == "H"
    assert "incidente" in entidades(cliente)  # nada cambió

    ok(cliente.post(f"/api/incidentes/{inc}/cerrar", json={"replegar": [c1]}, headers=AYUDANTE))
    e = entidades(cliente)
    assert "incidente" not in e and not [x for x in e.values() if x["tipo"] in ("bombero", "cuadrilla")]
    registro = bitacora(cliente, inc)
    replegada = next(x for x in registro if x["tipo"] == TipoBitacora.CUADRILLA_REPLEGADA)
    assert (replegada["perfil"], replegada["detalle"]["motivo"]) == ("ayudante_general", "cierre del incidente")
    # SW-ASG-04: cada cambio de cuadrilla, líder o tarea con hora y perfil.
    tipos = {x["tipo"] for x in registro}
    assert {TipoBitacora.CUADRILLA_CREADA, TipoBitacora.MIEMBRO_AGREGADO, TipoBitacora.MIEMBRO_RETIRADO,
            TipoBitacora.LIDER_CAMBIADO, TipoBitacora.TAREA_CAMBIADA, TipoBitacora.CUADRILLA_DESPLEGADA,
            TipoBitacora.CUADRILLAS_ORDENADAS, TipoBitacora.INCIDENTE_CERRADO} <= tipos
    assert all(x["perfil"] in ("ci", "ayudante_general", "operador_rf") and x["ts"] for x in registro)


# --- Alarmas (D31) y cierre con maydays (D49) ------------------------------------------------


def test_sis_con_09_10_11_ciclo_del_mayday_por_la_api(cliente):
    inc = abrir(cliente)
    enlazar(cliente, "LB-01", "J. Soto")
    seq = cliente.get("/api/estado").json()["seq"]
    radio(cliente, ev(NODOS["LB-01"], "mayday", mayday_id=0x5EED0001, lat=LAT, lon=LON))
    (a,) = de_tipo(cliente, "alarma")
    assert (a["estado"], a["nombre"], a["posicion"]["utm"]["zona"]) == ("activa", "J. Soto", 19)
    assert cliente.get("/api/estado").json()["seq"] > seq

    falla(cliente.post(f"/api/incidentes/{inc}/cerrar", headers=CI), 409, "maydays_sin_cerrar")  # D49
    assert ok(cliente.post(f"/api/alarmas/{a['id']}/reconocer", headers=RF))["reconocida"] is True
    assert ok(cliente.post(f"/api/alarmas/{a['id']}/reconocer", headers=CI))["reconocida"] is False
    (a,) = de_tipo(cliente, "alarma")
    assert (a["estado"], a["ack_por"]) == ("reconocida", "operador_rf")  # reconocer no cierra

    radio(cliente, ev(NODOS["LB-01"], "cancelacion", mayday_id=0x5EED0001))  # SIS-CON-10
    (a,) = de_tipo(cliente, "alarma")
    assert (a["estado"], a["cancelado_por"]) == ("cancelada", "!1b000001")

    url = f"/api/alarmas/{a['id']}/cerrar"
    assert cliente.post(url, json={}, headers=CI).status_code == 422  # sin "Confirmado por"
    assert cliente.post(url, json={"confirmado_por": "radio"}, headers=CI).status_code == 422
    falla(cliente.post(url, json={"confirmado_por": "otro", "confirmado_texto": "  "}, headers=CI), 422, "confirmado_texto_requerido")
    ok(cliente.post(url, json={"confirmado_por": "companero"}, headers=AYUDANTE))
    assert de_tipo(cliente, "alarma") == []
    falla(cliente.post(url, json={"confirmado_por": "visual"}, headers=CI), 409, "alarma_cerrada")
    falla(cliente.post("/api/alarmas/99/reconocer", headers=CI), 404, "alarma_desconocida")

    registro = bitacora(cliente)
    reconocida = next(x for x in registro if x["tipo"] == TipoBitacora.ALARMA_RECONOCIDA)
    cerrada = next(x for x in registro if x["tipo"] == TipoBitacora.ALARMA_CERRADA)
    assert reconocida["perfil"] == "operador_rf"
    assert (cerrada["perfil"], cerrada["detalle"]["confirmado_por"], cerrada["detalle"]["cancelada_por_bombero"]) == (
        "ayudante_general", "companero", True)
    ok(cliente.post(f"/api/incidentes/{inc}/cerrar", headers=CI))


# --- Nodo no identificado (D47) --------------------------------------------------------------


def test_d47_identificar_un_nodo_por_la_api(cliente):
    abrir(cliente)
    radio(cliente, ev(AJENO, "latido"))
    (n,) = de_tipo(cliente, "no_identificado")
    assert n["node_id_texto"] == "!0badcafe"
    falla(cliente.post("/api/nodos/!12345678/identificar", json={"dispositivo_id": "LB-09"}, headers=CI), 404, "nodo_desconocido")
    falla(cliente.post("/api/nodos/xyz/identificar", json={"dispositivo_id": "LB-09"}, headers=CI), 422, "node_id_invalido")
    falla(cliente.post("/api/nodos/!0badcafe/identificar", json={"dispositivo_id": "LB-09"}, headers=CI), 409, "conflicto")
    ok(cliente.post("/api/nodos/!0badcafe/identificar", json={"dispositivo_id": "LB-09", "tipo": "wearable"}, headers=CI))
    e = entidades(cliente)
    assert de_tipo(cliente, "no_identificado") == [] and "sin_enlazar:LB-09" in e
    (x,) = [x for x in bitacora(cliente) if x["tipo"] == TipoBitacora.NODO_IDENTIFICADO]
    assert x["detalle"]["dispositivo_id"] == "LB-09" and x["perfil"] == "ci"


# --- Modo demo (A18) -------------------------------------------------------------------------


def test_a18_rutas_demo_solo_con_demo(tmp_path, cliente):
    # app.routes no muestra las rutas de un router incluido (FastAPI 0.165): se listan desde OpenAPI.
    def rutas(demo):
        kw = {"ruta_bd": tmp_path / "x.db", "demo": True} if demo else {}
        return set(crear_app(config.cargar(), tmp_path, **kw).openapi()["paths"])

    assert "/api/estado" in rutas(False) and not any(r.startswith("/api/demo") for r in rutas(False))
    assert {"/api/demo/mayday/{etiqueta}", "/api/demo/gateway/cortar"} <= rutas(True)
    assert cliente.post("/api/demo/gateway/cortar").status_code in (404, 405)  # sin --demo no existe


def test_a18_demo_inyecta_y_corta_el_gateway(tmp_path):
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=tmp_path / "demo.db", demo=True)) as c:
        e = c.get("/api/estado").json()
        assert e["demo"] is True and e["entidades"]["salud"]["fuente"] == "simulador"
        falla(c.post("/api/demo/mayday/LB-99"), 404, "equipo_desconocido")
        falla(c.post("/api/demo/cancelar/LB-01"), 409, "conflicto")  # no tiene un mayday activo
        assert ok(c.post("/api/demo/mayday/LB-01"))["mayday_id"] >= 0
        assert ok(c.post("/api/demo/gateway/cortar")) == {"conectado": False}
        assert c.get("/api/salud").json()["conectado"] is False
        assert ok(c.post("/api/demo/gateway/reconectar")) == {"conectado": True}
        assert c.get("/api/salud").json()["conectado"] is True
