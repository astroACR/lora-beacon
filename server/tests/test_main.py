"""FastAPI sirve la interfaz compilada (web/dist) desde el servidor local (SW-UI-01)."""

import pytest
from fastapi.testclient import TestClient

from lora_beacon import config
from lora_beacon.main import crear_app


def test_sw_ui_01_sirve_web_dist(tmp_path):
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<!doctype html><title>LB</title>", encoding="utf-8")
    (tmp_path / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")

    cliente = TestClient(crear_app(config.cargar(), tmp_path))

    r = cliente.get("/")
    assert r.status_code == 200
    assert "<title>LB</title>" in r.text
    assert cliente.get("/assets/app.js").status_code == 200
    assert cliente.get("/no-existe.js").status_code == 404


def test_sin_compilar_avisa(tmp_path):
    cliente = TestClient(crear_app(config.cargar(), tmp_path))
    r = cliente.get("/")
    assert r.status_code == 503
    assert "npm run build" in r.text


def test_a18_bd_del_modo_demo_solo_en_data_y_con_prefijo_demo():
    # --demo borra su BD al arrancar: con --bd solo acepta data/demo.db o data/demo-<nombre>.db
    # (pruebas de la interfaz en paralelo), nunca la BD de operación ni una fuera de data/.
    from lora_beacon.main import es_bd_demo

    data = config.RUTA_BD_DEMO.parent
    assert es_bd_demo(config.RUTA_BD_DEMO)
    assert es_bd_demo(data / "demo-pw-8123.db")
    assert not es_bd_demo(config.RUTA_BD)
    assert not es_bd_demo(data / "demonio.db")
    assert not es_bd_demo(data / "demo-x.sqlite")
    assert not es_bd_demo(data / "sub" / "demo-x.db")
    assert not es_bd_demo(data.parent / "demo-x.db")


def test_sin_rutas_demo_sin_el_modo_demo(tmp_path):
    # Las rutas /api/demo/* existen solo con --demo (A18). app.routes no muestra las rutas de un
    # router incluido (FastAPI 0.165), así que se listan desde OpenAPI (ver también test_api.py).
    rutas = crear_app(config.cargar(), tmp_path).openapi()["paths"]
    assert "/api/estado" in rutas
    assert not any(r.startswith("/api/demo") for r in rutas)


def test_al_arrancar_abre_y_migra_la_bd(tmp_path):
    # P1: el servidor crea (o migra) la BD al arrancar y la cierra al detenerse.
    ruta = tmp_path / "datos" / "lora_beacon.db"
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=ruta)) as cliente:
        assert cliente.app.state.bd.ruta == ruta
    assert ruta.is_file()


def test_p2_sin_demo_el_motor_corre_sin_fuente(tmp_path):
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=tmp_path / "bd.db")) as cliente:
        estado = cliente.app.state
        assert estado.fuente is None
        assert estado.procesador.foto.bomberos == ()


def test_a18_modo_demo_siembra_el_escenario_de_la_maqueta(tmp_path):
    # --demo: el simulador entrega a la misma cola que la ingesta real (A18).
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=tmp_path / "demo.db", demo=True)) as cliente:
        estado = cliente.app.state
        assert estado.fuente.conectada
        foto = estado.procesador.foto
        assert len(foto.bomberos) == 20
        assert [v.nombre for v in foto.alarmas] == ["J. Soto"]
        assert foto.incidente is not None and foto.incidente.modo_sombra


def test_a18_modo_demo_necesita_una_bd(tmp_path):
    with pytest.raises(ValueError, match="demo"):
        crear_app(config.cargar(), tmp_path, demo=True)


def test_escena_penaflor_en_crear_app(tmp_path):
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=tmp_path / "demo.db", demo=True, escena="penaflor")) as cliente:
        foto = cliente.app.state.procesador.foto
        assert foto.incidente is not None
        assert foto.incidente.nombre == "Forestal · Sector Pelvín, Peñaflor"
