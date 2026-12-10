"""P6: mapas offline (SW-UI-04, D39), recorridos por T_rastro (SIS-UBI-03) e infraestructura en el
mapa (SW-UI-05, D46).

Los mapas de prueba se escriben con `geo.pmtiles.escribir`: un archivo mínimo, sin descargar datos.
Su formato se verificó con la herramienta oficial (`pmtiles verify` y `pmtiles tile`, v1.31.2).
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import anyio
import pytest
from conftest import T0
from fastapi.testclient import TestClient
from test_procesador import Reloj
from test_simulador import PARAMS, T_FOTO, demo

from lora_beacon import config, db
from lora_beacon.api.mapas import listar
from lora_beacon.db import personal
from lora_beacon.db.modelos import TipoEvento
from lora_beacon.geo.pmtiles import ErrorPmtiles, escribir, id_tesela, leer_cabecera
from lora_beacon.ingest import escenario_maqueta as esc
from lora_beacon.ingest.modelo import EventoRadio
from lora_beacon.ingest.simulador import Simulador
from lora_beacon.main import crear_app

CI = {"X-Perfil": "ci"}
LIMITES = (-70.88, -33.63, -70.72, -33.50)


def mapa(carpeta, zona: str, capa: str, teselas=None, **kw) -> bytes:
    teselas = teselas or {(0, 0, 0): b"cero", (1, 0, 1): b"uno", (2, 1, 2): b"dos"}
    tipo = {"base": "mvt", "terreno": "png", "satelite": "webp"}[capa]
    ruta = carpeta / f"{zona}.{capa}.pmtiles"
    escribir(ruta, teselas, tipo_tesela=tipo, limites=LIMITES, **kw)
    return ruta.read_bytes()


# --- Formato PMTiles ------------------------------------------------------------------------


def test_id_tesela_segun_la_especificacion_v3():
    # Ejemplos de la especificación: zoom 0 → 0; zoom 1 en orden de Hilbert → 1..4; zoom 2 parte en 5.
    assert [id_tesela(*t) for t in [(0, 0, 0), (1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0), (2, 0, 0)]] == [0, 1, 2, 3, 4, 5]
    assert id_tesela(12, 0, 0) == (4**12 - 1) // 3


def test_cabecera_con_limites_zooms_y_tipo(tmp_path):
    mapa(tmp_path, "z", "base")
    c = leer_cabecera(tmp_path / "z.base.pmtiles")
    assert (c.tipo_tesela, c.min_zoom, c.max_zoom) == ("mvt", 0, 2)
    assert (c.oeste, c.sur, c.este, c.norte) == pytest.approx(LIMITES)


def test_cabecera_rechaza_lo_que_no_es_pmtiles(tmp_path):
    ruta = tmp_path / "x.base.pmtiles"
    ruta.write_bytes(b"no es un mapa" * 20)
    with pytest.raises(ErrorPmtiles):
        leer_cabecera(ruta)
    mapa(tmp_path, "v", "base")
    crudo = bytearray((tmp_path / "v.base.pmtiles").read_bytes())
    crudo[7] = 2  # versión 2
    ruta.write_bytes(bytes(crudo))
    with pytest.raises(ErrorPmtiles, match="versión 2"):
        leer_cabecera(ruta)


# --- Lista de zonas -------------------------------------------------------------------------


def test_sw_ui_04_sin_carpeta_ni_archivos_no_hay_zonas(tmp_path):
    assert listar(tmp_path / "no-existe") == []
    assert listar(tmp_path) == []


def test_sw_ui_04_zona_con_base_terreno_y_atribucion(tmp_path):
    mapa(tmp_path, "padre-hurtado", "base")
    mapa(tmp_path, "padre-hurtado", "terreno")
    meta = {"nombre": "Padre Hurtado", "generado": "2026-12-02", "atribucion": ["© OpenStreetMap", "© Mapterhorn"], "terreno": {"codificacion": "terrarium"}}
    (tmp_path / "padre-hurtado.json").write_text(json.dumps(meta), encoding="utf-8")
    mapa(tmp_path, "otra", "base")  # zona sin terreno ni metadatos
    (tmp_path / "LEEME.txt").write_text("se ignora", encoding="utf-8")
    (tmp_path / "Mayus.base.pmtiles").write_bytes(b"nombre fuera del patron")

    zonas = listar(tmp_path)
    assert [z["zona"] for z in zonas] == ["otra", "padre-hurtado"]
    otra, ph = zonas
    assert otra["terreno"] is None and otra["atribucion"] == [] and otra["nombre"] == "otra"
    assert ph["nombre"] == "Padre Hurtado" and ph["atribucion"] == ["© OpenStreetMap", "© Mapterhorn"]
    assert ph["base"] == {"url": "/mapas/padre-hurtado.base.pmtiles", "tipo_tesela": "mvt", "min_zoom": 0, "max_zoom": 2, "limites": pytest.approx(list(LIMITES))}
    assert ph["terreno"]["tipo_tesela"] == "png" and ph["terreno"]["codificacion"] == "terrarium"
    assert ph["terreno"]["tamano_tesela"] == 512


def test_d87_capa_satelital_opcional_en_la_lista(tmp_path):
    mapa(tmp_path, "padre-hurtado", "base")
    mapa(tmp_path, "padre-hurtado", "satelite", {(13, 2483, 4906): b"img", (14, 4966, 9813): b"img2"})
    mapa(tmp_path, "sin-sat", "base")
    zonas = {z["zona"]: z for z in listar(tmp_path)}
    assert zonas["sin-sat"]["satelite"] is None
    sat = zonas["padre-hurtado"]["satelite"]
    assert sat == {
        "url": "/mapas/padre-hurtado.satelite.pmtiles",
        "tipo_tesela": "webp",
        "min_zoom": 13,
        "max_zoom": 14,
        "limites": pytest.approx(list(LIMITES)),
    }


def test_d87_escribir_rechaza_un_directorio_que_no_cabe_en_16_kib(tmp_path):
    muchas = {(14, x, y): f"{x}-{y}".encode() for x in range(100) for y in range(100)}
    with pytest.raises(ErrorPmtiles, match="no caben"):
        escribir(tmp_path / "z.satelite.pmtiles", muchas, tipo_tesela="webp", limites=LIMITES)


def test_sw_ui_04_un_archivo_danado_se_omite_sin_romper_la_lista(tmp_path):
    mapa(tmp_path, "buena", "base")
    (tmp_path / "rota.base.pmtiles").write_bytes(b"PMTiles" + b"\0" * 10)
    (tmp_path / "rota.json").write_text("{no es json", encoding="utf-8")
    assert [z["zona"] for z in listar(tmp_path)] == ["buena"]


# --- Rutas: lista y archivos con Range ------------------------------------------------------


@pytest.fixture
def servidor_mapas(tmp_path):
    carpeta = tmp_path / "maps"
    carpeta.mkdir()
    crudo = mapa(carpeta, "zona", "base")
    secreto = tmp_path / "secreto.base.pmtiles"
    secreto.write_bytes(crudo)
    with TestClient(crear_app(config.cargar(), tmp_path / "sin-web", ruta_mapas=carpeta)) as c:
        yield c, crudo


def test_d39_api_mapas_lista_las_zonas(servidor_mapas):
    c, _ = servidor_mapas
    r = c.get("/api/mapas")
    assert r.status_code == 200
    assert [z["zona"] for z in r.json()["zonas"]] == ["zona"]


def test_d39_el_archivo_se_sirve_con_peticiones_range(servidor_mapas):
    c, crudo = servidor_mapas
    r = c.get("/mapas/zona.base.pmtiles", headers={"Range": "bytes=0-126"})
    assert r.status_code == 206
    assert r.content == crudo[:127]
    assert r.headers["content-range"] == f"bytes 0-126/{len(crudo)}"
    r = c.get("/mapas/zona.base.pmtiles", headers={"Range": f"bytes={len(crudo) - 4}-{len(crudo) - 1}"})
    assert r.status_code == 206 and r.content == crudo[-4:]
    r = c.get("/mapas/zona.base.pmtiles")
    assert r.status_code == 200 and r.content == crudo


@pytest.mark.parametrize("archivo", ["otra.base.pmtiles", "..%2Fsecreto.base.pmtiles", "zona.base.mbtiles", "zona.json", "ZONA.base.pmtiles"])
def test_d39_solo_se_sirven_mapas_de_la_carpeta(servidor_mapas, archivo):
    c, _ = servidor_mapas
    r = c.get(f"/mapas/{archivo}")
    assert r.status_code == 404


def test_sw_ui_04_sin_carpeta_de_mapas_la_lista_queda_vacia(tmp_path):
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_mapas=tmp_path / "no-existe")) as c:
        assert c.get("/api/mapas").json() == {"zonas": []}
        assert c.get("/mapas/x.base.pmtiles").status_code == 404


# --- Recorridos (SIS-UBI-03) ----------------------------------------------------------------


def test_t_rastro_en_segundos():
    assert [config.segundos_t_rastro(v) for v in ["10m", "30m", "1h", "todo"]] == [600, 1800, 3600, None]
    for malo in ["", "m", "0m", "-1h", "2d", "1.5h", "todo "]:
        with pytest.raises(config.ErrorConfig):
            config.segundos_t_rastro(malo)


def test_t_rastro_opcion_ilegible_falla_al_arrancar(tmp_path):
    texto = config.RUTA_PARAMETROS.read_text(encoding="utf-8")
    texto = texto.replace('t_rastro_opciones = ["10m", "30m", "1h"]', 't_rastro_opciones = ["30m", "1 hora", "1h"]')
    ruta = tmp_path / "p.toml"
    ruta.write_text(texto, encoding="utf-8")
    with pytest.raises(config.ErrorConfig, match="1 hora"):
        config.cargar(ruta)


NODOS = {"LB-01": 0x1B00_0001, "LB-02": 0x1B00_0002, "LB-03": 0x1B00_0003}


@pytest.fixture
def con_reloj(tmp_path):
    ruta = tmp_path / "rastros.db"
    reloj = Reloj(T0)

    async def sembrar() -> None:
        bd = await db.abrir(ruta)
        async with bd.escribir() as tx:
            for etiqueta, nodo in NODOS.items():
                await personal.registrar_dispositivo(tx, etiqueta, "wearable", T0, node_id=nodo)
        await bd.cerrar()

    anyio.run(sembrar)
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=ruta, reloj=reloj)) as c:
        yield c, reloj


def _pos(c: TestClient, reloj: Reloj, etiqueta: str, lat: float, tipo: str = "pos", fix_hace_s: float | None = None) -> None:
    kw = {"mayday_id": 7, "n_envio": 0} if tipo == "mayday" else {}
    if fix_hace_s is not None:  # D62: hora de envío y del fix, en el reloj del nodo
        kw |= {"ts_tx": reloj(), "ts_fix": reloj() - timedelta(seconds=fix_hace_s)}
    e = EventoRadio(node_id=NODOS[etiqueta], tipo=TipoEvento(tipo), ts_rx=reloj(), lat=lat, lon=-70.8, **kw)
    c.portal.call(c.app.state.procesador.procesar, [e])


def _ok(r, status=200) -> dict:
    assert r.status_code == status, r.text
    return r.json()


def _lats(rastros: dict, bombero_id: int) -> list[float]:
    return [p[1] for p in rastros["rastros"].get(str(bombero_id), [])]


def test_sis_ubi_03_recorrido_por_t_rastro_y_por_bombero(con_reloj):
    c, reloj = con_reloj
    assert c.get("/api/rastros").json()["detail"]["codigo"] == "sin_incidente"
    inc = _ok(c.post("/api/incidentes", json={"nombre": "Prueba", "modo_sombra": True, "t_zona_min": 180, "t_rastro": "30m"}, headers=CI), 201)["id"]
    ana = _ok(c.post("/api/enlaces", json={"dispositivo_id": "LB-01", "nombre": "A. Uno"}, headers=CI), 201)["bombero_id"]
    carla = _ok(c.post("/api/enlaces", json={"dispositivo_id": "LB-03", "nombre": "C. Tres"}, headers=CI), 201)["bombero_id"]

    # Ana: una posición cada 10 min durante 1 h con LB-01. Carla: una posición y un mayday sin hora de
    # fix (no entra: no se sabe dónde va, E7); el mayday repetido trae la hora del fix (entra en esa hora).
    for i in range(6):
        reloj.avanzar(600)
        _pos(c, reloj, "LB-01", -33.50 - i * 0.001)
    _pos(c, reloj, "LB-03", -33.80)
    _pos(c, reloj, "LB-03", -33.99, tipo="mayday")
    reloj.avanzar(1)
    _pos(c, reloj, "LB-03", -33.81, tipo="mayday", fix_hace_s=0.5)
    # A los 60 min cambia a LB-02 (D63): su recorrido sigue en la misma persona.
    reloj.avanzar(60)
    _ok(c.post("/api/enlaces/LB-01/cambiar", json={"nuevo_dispositivo_id": "LB-02"}, headers=CI))
    reloj.avanzar(60)
    _pos(c, reloj, "LB-02", -33.60)
    # LB-01 pasa a otra persona: su posición nueva es de ella, no de Ana.
    reloj.avanzar(60)
    berta = _ok(c.post("/api/enlaces", json={"dispositivo_id": "LB-01", "nombre": "B. Dos"}, headers=CI), 201)["bombero_id"]
    reloj.avanzar(60)
    _pos(c, reloj, "LB-01", -33.70)

    r = _ok(c.get("/api/rastros"))
    assert r["t_rastro"] == "30m" and r["ahora"] == reloj().isoformat(timespec="milliseconds")
    ventana = datetime.fromisoformat(r["desde"])
    assert reloj() - ventana == timedelta(minutes=30)
    # Últimos 30 min (hasta T0 + 64 min): las posiciones de los min 40, 50 y 60 y la de LB-02.
    assert _lats(r, ana) == pytest.approx([-33.503, -33.504, -33.505, -33.60])
    assert _lats(r, berta) == [-33.70]
    assert _lats(r, carla) == [-33.80, -33.81]
    assert r["rastros"][str(carla)][1][0] == (reloj() - timedelta(seconds=240.5)).isoformat(timespec="milliseconds")
    assert all(datetime.fromisoformat(p[0]) >= ventana for p in r["rastros"][str(ana)])

    # "10m": acota a los últimos 10 min; "1h": incluye desde T0+10 min en adelante (el mayday sin ts_fix nunca entra).
    _ok(c.patch(f"/api/incidentes/{inc}", json={"t_rastro": "10m"}, headers=CI))
    r = _ok(c.get("/api/rastros"))
    assert reloj() - datetime.fromisoformat(r["desde"]) == timedelta(minutes=10)
    assert _lats(r, ana) == pytest.approx([-33.505, -33.60])

    _ok(c.patch(f"/api/incidentes/{inc}", json={"t_rastro": "1h"}, headers=CI))
    r = _ok(c.get("/api/rastros"))
    assert reloj() - datetime.fromisoformat(r["desde"]) == timedelta(minutes=60)
    assert _lats(r, ana) == pytest.approx([-33.50, -33.501, -33.502, -33.503, -33.504, -33.505, -33.60])
    assert _lats(r, carla) == [-33.80, -33.81]


# --- Infraestructura en el mapa (SW-UI-05, D46) ---------------------------------------------


def test_sw_ui_05_d46_la_infraestructura_simulada_emite_su_posicion():
    sim = Simulador(PARAMS, T_FOTO)
    pos = {e.node_id for e in sim.eventos_hasta(T_FOTO) if e.tipo is TipoEvento.POS}
    for i in esc.INFRAESTRUCTURA:
        assert esc.node_id_de(i.etiqueta) in pos, i.etiqueta


@pytest.mark.anyio
async def test_sw_ui_05_d46_repetidores_y_gateway_con_posicion_en_la_foto(bd):
    _, pr, _, _ = await demo(bd)
    infra = {n.dispositivo_id: n for n in pr.foto.infraestructura}
    assert set(infra) == {"REP-01", "REP-02", "GW-01"}
    for etiqueta, n in infra.items():
        assert n.nodo is not None and n.nodo.posicion is not None, etiqueta
