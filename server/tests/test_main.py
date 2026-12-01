"""FastAPI sirve la interfaz compilada (web/dist) desde el servidor local (SW-UI-01)."""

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


def test_sin_rutas_demo_en_p0(tmp_path):
    # Las rutas /api/demo/* existen solo con --demo (A18), que llega en fases posteriores.
    rutas = [getattr(r, "path", "") for r in crear_app(config.cargar(), tmp_path).routes]
    assert not any(r.startswith("/api/demo") for r in rutas)


def test_al_arrancar_abre_y_migra_la_bd(tmp_path):
    # P1: el servidor crea (o migra) la BD al arrancar y la cierra al detenerse.
    ruta = tmp_path / "datos" / "lora_beacon.db"
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=ruta)) as cliente:
        assert cliente.app.state.bd.ruta == ruta
    assert ruta.is_file()
