"""P5: lo que el servidor agrega para las acciones de la interfaz.

* N_mín_cuadrilla (D74) y el aviso sin bloqueo bajo el mínimo, que queda en la bitácora junto con
  el despliegue (D80).
* Armar y desplegar en una sola acción (nodo sin enlazar, SW-ASG-05).
* Disolver una cuadrilla, con el aviso de D59 si está desplegada.
* Nodo no identificado (D77, SW-ASG-06): marca "ajeno" con hora y perfil, que se deshace, y la pista
  automática (función pura y de punta a punta).
"""

from __future__ import annotations

from datetime import datetime, timedelta

from conftest import t
from test_api import (  # noqa: F401
    AJENO,
    CI,
    LAT,
    LON,
    NODOS,
    RF,
    abrir,
    bitacora,
    cliente,
    de_tipo,
    enlazar,
    entidades,
    ev,
    falla,
    ok,
    radio,
)

from lora_beacon import config
from lora_beacon.db.modelos import Dispositivo, TipoBitacora, TipoEvento
from lora_beacon.engine.foto import pistas
from lora_beacon.engine.motor import EstadoNodo, Posicion
from lora_beacon.ingest.modelo import EventoRadio

N_MIN = config.cargar().incidente.n_min_cuadrilla
AYUDANTE = {"X-Perfil": "ayudante_general"}


def _armar(c, nombres: dict[str, str]) -> dict[str, int]:
    """Enlaza los equipos y devuelve etiqueta → bombero_id."""
    return {etiqueta: enlazar(c, etiqueta, nombre)["bombero_id"] for etiqueta, nombre in nombres.items()}


def _entradas(c, tipo: TipoBitacora) -> list[dict]:
    return [e for e in bitacora(c) if e["tipo"] == tipo.value]


# --- D74 y D80: N_mín_cuadrilla -------------------------------------------------------------


def test_d74_n_min_cuadrilla_en_los_parametros_de_la_interfaz(cliente):
    assert N_MIN == 5  # valor inicial (tabla 4.1), PV con el CI
    assert cliente.get("/api/estado").json()["parametros"]["n_min_cuadrilla"] == N_MIN


def test_d80_cuadrilla_bajo_el_minimo_se_arma_y_despliega_con_aviso_en_la_bitacora(cliente):
    abrir(cliente)
    b = _armar(cliente, {"LB-01": "Voluntario 11", "LB-02": "M. Díaz"})
    r = ok(cliente.post("/api/cuadrillas", json={"nombre": "C5", "miembros": list(b.values())}, headers=CI), 201)
    assert r["aviso_minimo"] == {"integrantes": 2, "minimo": N_MIN}  # se arma igual
    d = ok(cliente.post(f"/api/cuadrillas/{r['id']}/desplegar", headers=RF))
    assert d["aviso_minimo"] == {"integrantes": 2, "minimo": N_MIN}  # se despliega igual (sin bloqueo)
    (c,) = de_tipo(cliente, "cuadrilla")
    assert c["desplegada_desde"] is not None
    (e,) = _entradas(cliente, TipoBitacora.CUADRILLA_DESPLEGADA)
    assert e["perfil"] == "operador_rf"
    assert e["detalle"]["integrantes"] == 2
    assert e["detalle"]["bajo_minimo"] == {"integrantes": 2, "minimo": N_MIN}


def test_d80_cuadrilla_con_el_minimo_no_lleva_aviso(cliente):
    abrir(cliente)
    b = _armar(cliente, {"LB-01": "A", "LB-02": "B", "LB-03": "C", "LB-04": "D"})
    miembros = list(b.values())
    # Con 4 integrantes y N_mín = 5 hay aviso; el caso sin aviso se prueba bajando el mínimo.
    cliente.app.state.api.parametros = _con_minimo(cliente.app.state.api.parametros, 4)
    r = ok(cliente.post("/api/cuadrillas", json={"nombre": "C1", "miembros": miembros}, headers=CI), 201)
    assert r["aviso_minimo"] is None
    d = ok(cliente.post(f"/api/cuadrillas/{r['id']}/desplegar", headers=CI))
    assert d["aviso_minimo"] is None
    (e,) = _entradas(cliente, TipoBitacora.CUADRILLA_DESPLEGADA)
    assert e["detalle"]["integrantes"] == 4 and "bajo_minimo" not in e["detalle"]


def _con_minimo(p: config.Parametros, n: int) -> config.Parametros:
    from dataclasses import replace

    return replace(p, incidente=replace(p.incidente, n_min_cuadrilla=n))


def test_sw_asg_05_armar_y_desplegar_en_una_sola_accion(cliente):
    abrir(cliente)
    b = _armar(cliente, {"LB-01": "Voluntario 05", "LB-02": "M. Díaz"})
    cuerpo = {
        "nombre": "C5",
        "tarea": "Relevo flanco este",
        "miembros": [b["LB-01"], b["LB-02"]],
        "lider_bombero_id": b["LB-02"],
        "desplegar": True,
    }
    r = ok(cliente.post("/api/cuadrillas", json=cuerpo, headers=CI), 201)
    assert r["aviso_minimo"] == {"integrantes": 2, "minimo": N_MIN}
    (c,) = de_tipo(cliente, "cuadrilla")
    assert (c["nombre"], c["tarea"], c["lider_bombero_id"]) == ("C5", "Relevo flanco este", b["LB-02"])
    assert c["desplegada_desde"] is not None
    filas = {e["nombre"]: e for e in de_tipo(cliente, "bombero")}
    assert filas["Voluntario 05"]["desplegado_desde"] == c["desplegada_desde"]  # nadie sale solo
    tipos = [e["tipo"] for e in bitacora(cliente)]
    assert tipos.index("cuadrilla_creada") < tipos.index("cuadrilla_desplegada")


# --- Disolver (D59) --------------------------------------------------------------------------


def test_d59_disolver_cuadrilla_replegada(cliente):
    abrir(cliente)
    b = _armar(cliente, {"LB-01": "Voluntario 11"})
    cid = ok(cliente.post("/api/cuadrillas", json={"nombre": "C1", "miembros": [b["LB-01"]]}, headers=CI), 201)["id"]
    ok(cliente.post(f"/api/cuadrillas/{cid}/disolver", headers=CI))
    assert de_tipo(cliente, "cuadrilla") == []
    (fila,) = de_tipo(cliente, "bombero")
    assert fila["cuadrilla_id"] is None  # queda en el PM, sigue en la lista
    (e,) = _entradas(cliente, TipoBitacora.CUADRILLA_DISUELTA)
    assert e["perfil"] == "ci"


def test_d59_disolver_cuadrilla_desplegada_avisa_y_exige_confirmar(cliente):
    abrir(cliente)
    b = _armar(cliente, {"LB-01": "Voluntario 11", "LB-02": "M. Díaz"})
    radio(cliente, ev(NODOS["LB-01"], "pos", lat=LAT, lon=LON))
    cid = ok(cliente.post("/api/cuadrillas", json={"nombre": "C1", "miembros": list(b.values()), "tarea": "Flanco"}, headers=CI), 201)["id"]
    ok(cliente.post(f"/api/cuadrillas/{cid}/desplegar", headers=CI))
    d = falla(cliente.post(f"/api/cuadrillas/{cid}/disolver", headers=CI), 409, "cuadrillas_desplegadas")
    (aviso,) = d["cuadrillas"]
    assert aviso["id"] == cid and aviso["tarea"] == "Flanco"
    assert {i["nombre"] for i in aviso["integrantes"]} == {"Voluntario 11", "M. Díaz"}
    assert aviso["zona_aproximada"]["posiciones"] == 1
    assert len(de_tipo(cliente, "cuadrilla")) == 1  # nada cambió sin confirmar
    ok(cliente.post(f"/api/cuadrillas/{cid}/disolver", json={"confirmar": True}, headers=AYUDANTE))
    assert de_tipo(cliente, "cuadrilla") == []
    (r,) = _entradas(cliente, TipoBitacora.CUADRILLA_REPLEGADA)
    assert r["perfil"] == "ayudante_general" and r["detalle"]["motivo"] == "cuadrilla disuelta"


def test_disolver_exige_perfil_y_cuadrilla_vigente(cliente):
    abrir(cliente)
    falla(cliente.post("/api/cuadrillas/1/disolver"), 400, "sin_perfil")
    falla(cliente.post("/api/cuadrillas/99/disolver", headers=CI), 404, "cuadrilla_desconocida")


# --- D77: nodo ajeno -------------------------------------------------------------------------


def _no_identificado(c) -> dict:
    (n,) = de_tipo(c, "no_identificado")
    return n


def test_d77_marcar_ajeno_con_hora_y_perfil_y_deshacer(cliente):
    abrir(cliente)
    radio(cliente, ev(AJENO, "latido"))
    assert _no_identificado(cliente)["ajeno"] is False
    r = ok(cliente.post("/api/nodos/!0badcafe/ajeno", json={"ajeno": True}, headers=AYUDANTE))
    assert r["cambio"] is True
    assert _no_identificado(cliente)["ajeno"] is True
    # Repetir la misma marca no agrega otra entrada.
    assert ok(cliente.post("/api/nodos/!0badcafe/ajeno", json={"ajeno": True}, headers=CI))["cambio"] is False
    ok(cliente.post("/api/nodos/!0badcafe/ajeno", json={"ajeno": False}, headers=CI))
    assert _no_identificado(cliente)["ajeno"] is False
    entradas = _entradas(cliente, TipoBitacora.NODO_AJENO)
    assert [(e["perfil"], e["detalle"]) for e in entradas] == [
        ("ayudante_general", {"node_id": AJENO, "ajeno": True}),
        ("ci", {"node_id": AJENO, "ajeno": False}),
    ]


def test_d77_un_nodo_ajeno_sigue_mostrando_su_mayday(cliente):
    abrir(cliente)
    radio(cliente, ev(AJENO, "latido"))
    ok(cliente.post("/api/nodos/!0badcafe/ajeno", json={"ajeno": True}, headers=CI))
    radio(cliente, ev(AJENO, "mayday", mayday_id=0x1234))
    (a,) = de_tipo(cliente, "alarma")
    assert a["node_id"] == AJENO and a["estado"] == "activa"
    assert _no_identificado(cliente)["ajeno"] is True


def test_d77_la_marca_ajeno_vale_hasta_deshacerla_tambien_en_el_incidente_siguiente(cliente):
    inc = abrir(cliente)
    radio(cliente, ev(AJENO, "latido"))
    ok(cliente.post("/api/nodos/!0badcafe/ajeno", json={"ajeno": True}, headers=CI))
    ok(cliente.post(f"/api/incidentes/{inc}/cerrar", headers=CI))
    abrir(cliente, nombre="Otro incidente")
    radio(cliente, ev(AJENO, "latido"))
    assert _no_identificado(cliente)["ajeno"] is True


def test_d77_no_se_marca_ajeno_un_equipo_registrado_ni_un_nodo_sin_paquetes(cliente):
    abrir(cliente)
    radio(cliente, ev(NODOS["LB-01"], "latido"))
    falla(cliente.post(f"/api/nodos/{NODOS['LB-01']}/ajeno", json={"ajeno": True}, headers=CI), 409, "conflicto")
    falla(cliente.post("/api/nodos/!0000beef/ajeno", json={"ajeno": True}, headers=CI), 404, "nodo_desconocido")
    falla(cliente.post("/api/nodos/!0badcafe/ajeno", json={"ajeno": True}), 400, "sin_perfil")


# --- D77: pista automática ----------------------------------------------------------------


def _nodo(node_id: int, primero, ultimo, lat=None, lon=None) -> EstadoNodo:
    pos = None if lat is None else Posicion(lat, lon, None, ultimo)
    return EstadoNodo(node_id=node_id, primer_contacto=primero, ultimo_contacto=ultimo, posicion=pos)


def test_d77_pista_sugiere_el_equipo_que_dejo_de_reportar_antes_del_desconocido():
    equipos = [Dispositivo(f"LB-0{i}", i, "wearable", None) for i in (6, 7, 8, 9)]
    nodos = {
        6: _nodo(6, t(0), t(10), LAT, LON),  # SIN REPORTE; se calló 40 s antes del desconocido
        7: _nodo(7, t(0), t(11)),  # siguió reportando después: no entra
        8: _nodo(8, t(0), t(10) - timedelta(minutes=20)),  # SIN REPORTE, pero fuera de la ventana
        9: _nodo(9, t(0), t(10) + timedelta(seconds=30)),  # latió antes del desconocido, pero no está callado
    }
    callados = {"LB-06", "LB-07", "LB-08"}
    desconocido = _nodo(AJENO, t(10) + timedelta(seconds=40), t(10) + timedelta(seconds=40), LAT + 0.00027, LON)
    (p,) = pistas(desconocido, equipos, nodos, {"LB-06": "N. Silva"}, callados, ventana_s=600)
    assert (p.dispositivo_id, p.nombre, p.segundos_antes) == ("LB-06", "N. Silva", 40)
    assert 25 < p.distancia_m < 35  # ~30 m al norte
    assert pistas(desconocido, equipos, nodos, {}, callados, ventana_s=None) == ()  # sin ventana, sin pista


def test_d77_pista_de_punta_a_punta_en_la_foto(cliente):
    abrir(cliente)
    _armar(cliente, {"LB-01": "N. Silva", "LB-02": "M. Díaz"})
    # LB-01 se calló hace 300 s (SIN REPORTE, D42); LB-02 latió hace 110 s, antes que el desconocido
    # (hace 100 s), pero no está SIN REPORTE: no es candidato.
    ahora = datetime.now().astimezone()
    radio(cliente, EventoRadio(node_id=NODOS["LB-01"], tipo=TipoEvento.POS, ts_rx=ahora - timedelta(seconds=300), lat=LAT, lon=LON))
    radio(cliente, EventoRadio(node_id=NODOS["LB-02"], tipo=TipoEvento.LATIDO, ts_rx=ahora - timedelta(seconds=110)))
    radio(cliente, EventoRadio(node_id=AJENO, tipo=TipoEvento.LATIDO, ts_rx=ahora - timedelta(seconds=100)))
    (p,) = _no_identificado(cliente)["pistas"]
    assert p == {"dispositivo_id": "LB-01", "nombre": "N. Silva", "segundos_antes": 200, "distancia_m": None}
