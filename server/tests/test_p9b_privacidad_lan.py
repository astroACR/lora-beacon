"""P9b: datos personales y acceso LAN (D106, D113, D115, D116, D117; C-004, C-014..C-017, C-021, C-022, C-051)."""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sqlite3
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lora_beacon import config, db, privacidad
from lora_beacon.api.rutas import _mientras_token_vigente
from lora_beacon.auth_lan import GestorTokenPM, OcultarToken
from lora_beacon.db import incidentes, padron, personal, tiempo
from lora_beacon.db.modelos import MotivoDesenlace, TipoDispositivo, TipoIncidente
from lora_beacon.main import crear_app

TZ = timezone(timedelta(hours=-3))
NOMBRE = "Voluntario 77"
TEXTO_LIBRE = "lo relevó Juanita Pérez de la 2ª"


def _t(seg: int) -> datetime:
    return datetime(2026, 12, 16, 12, 0, 0, tzinfo=TZ) + timedelta(seconds=seg)


async def _bd_con_desenlace(ruta_bd: Path) -> None:
    bd = await db.abrir(ruta_bd)
    try:
        async with bd.escribir() as tx:
            await tx.execute(
                "INSERT INTO companias (id, codigo, nombre, nombre_corto, color_hex, rango_inicio, rango_fin) "
                "VALUES (1, '1', 'Primera Cía', '1ª', '#1D4ED8', 0, 0)"
            )
            await padron.importar_csv_texto(
                tx, f"numero_servicio,nombre,compania_id,rango,especialidades\n777,{NOMBRE},1,Bombero,\n"
            )
            await personal.registrar_dispositivo(tx, "LB-77", TipoDispositivo.WEARABLE, _t(0), node_id=0xCC0077)
            inc = await incidentes.abrir(
                tx, nombre="Inc", tipo=TipoIncidente.FORESTAL, modo_sombra=True, t_zona_min=120, t_rastro="30m",
                ts=_t(0), perfil="ci",
            )
            await padron.caracterizar_nodo(tx, incidente_id=inc, dispositivo_id="LB-77", ts=_t(5), perfil="ci", numero_servicio=777)
            await incidentes.desenlazar(
                tx, inc, "LB-77", motivo=MotivoDesenlace.SALE_DEL_INCIDENTE, ts=_t(10), perfil="ci", detalle=TEXTO_LIBRE
            )
            await incidentes.cerrar(tx, inc, ts=_t(60), perfil="ci")
    finally:
        await bd.cerrar()


@pytest.mark.anyio
async def test_c004_d106_paquete_anonimo_sin_texto_libre_y_llave_aparte(tmp_path: Path) -> None:
    ruta_bd = tmp_path / "priv.db"
    await _bd_con_desenlace(ruta_bd)
    pkg, llave = tmp_path / "paquete", tmp_path / "data" / "llave_pareo.local.json"

    with pytest.raises(ValueError, match="dentro del paquete"):
        privacidad.exportar_anonimo(ruta_bd, pkg, pkg / "llave.json")

    privacidad.exportar_anonimo(ruta_bd, pkg, llave)
    todo = "".join(p.read_text(encoding="utf-8-sig") for p in pkg.iterdir())
    assert NOMBRE not in todo and "Juanita" not in todo and "777" not in todo
    assert sorted(p.name for p in pkg.iterdir()) == [
        "alarmas.csv", "asignaciones.csv", "bitacora.csv", "eventos_rf.csv", "incidentes.csv",
    ]
    assert json.loads(llave.read_text(encoding="utf-8"))["VOL-001"]["numero_servicio"] == 777
    # De la bitácora quedan los ids (el bombero seudonimizado) y los códigos fijos
    assert '"vol_codigo": "VOL-001"' in todo.replace('""', '"')
    assert "sale_del_incidente" in todo


def test_c004_detalle_anidado_se_seudonimiza_o_se_descarta() -> None:
    det = {
        "bombero_id": 5, "lider_bombero_id": 9, "cuadrilla_id": 3, "dispositivo_id": "LB-02",
        "motivo": "error_de_enlace", "detalle": "texto", "antes": {"nombre": "x"}, "numero_servicio": 501,
        "motivo_libre": "el líder salió", "tipo": "Juan Pérez",
    }
    assert privacidad._detalle_sin_texto(det, {5: "VOL-001"}) == {
        "vol_codigo": "VOL-001", "lider_vol_codigo": "VOL-B9", "cuadrilla_id": 3, "dispositivo_id": "LB-02",
        "motivo": "error_de_enlace",
    }


@pytest.mark.anyio
async def test_c014_d116_purgar_borra_eventos_sin_incidente_y_no_corre_con_servidor(tmp_path: Path) -> None:
    ruta_bd = tmp_path / "purga.db"
    await _bd_con_desenlace(ruta_bd)
    con = sqlite3.connect(ruta_bd)
    with con:
        for seg in (0, 100 * 86400):
            con.execute(
                "INSERT INTO evento (incidente_id, node_id, tipo, ts_rx) VALUES (NULL, 7, 'latido', ?)",
                (tiempo.a_texto(_t(seg)),),
            )
    con.close()

    with privacidad.candado_servidor(ruta_bd), pytest.raises(privacidad.ServidorEnUso):
        privacidad.purgar_antiguos(ruta_bd, 30, ahora=_t(0) + timedelta(days=45))

    res = privacidad.purgar_antiguos(ruta_bd, 30, ahora=_t(0) + timedelta(days=45))
    assert res["incidentes_purgados"] == 1
    con = sqlite3.connect(ruta_bd)
    restantes = con.execute("SELECT ts_rx FROM evento WHERE incidente_id IS NULL").fetchall()
    con.close()
    assert restantes == [(tiempo.a_texto(_t(100 * 86400)),)]  # el posterior al corte se queda


def test_c016_d113_con_lan_el_laptop_tambien_presenta_token(tmp_path: Path) -> None:
    app = crear_app(config.cargar(), ruta_bd=tmp_path / "lan.db", lan=True)
    with TestClient(app, client=("127.0.0.1", 50000)) as c:
        assert c.post("/api/token-pm/rotar", headers={"X-Perfil": "ci"}).status_code == 401
        assert c.get("/mapas/x.base.pmtiles").status_code == 401  # C-051: /mapas/ dentro de la guardia
        # La interfaz local recibe el token sola; una página de otro equipo abierta en el laptop, no
        token = c.get("/api/version").json()["token_pm"]
        assert "token_pm" not in c.get("/api/version", headers={"Origin": "http://atacante.local"}).json()
        assert c.get("/api/version", headers={"Origin": "http://localhost:8000"}).json()["token_pm"] == token

        # C-051: rotar queda en la bitácora con el perfil
        c.post("/api/incidentes", headers={"X-Perfil": "ci", "X-Token-PM": token},
               json={"nombre": "Inc", "modo_sombra": True, "t_zona_min": 180})
        r = c.post("/api/token-pm/rotar", headers={"X-Perfil": "ci", "X-Token-PM": token})
        assert r.status_code == 200
        nuevo = r.json()["token_pm"]
        bit = c.get("/api/bitacora", headers={"X-Token-PM": nuevo}).json()
        assert isinstance(bit, list), bit
        assert any(e["tipo"] == "token_pm_rotado" and e["perfil"] == "ci" for e in bit)


def test_c017_c051_token_con_permisos_0600(tmp_path: Path) -> None:
    ruta = tmp_path / "token_pm.local"
    GestorTokenPM(ruta).rotar()
    if os.name != "nt":
        assert ruta.stat().st_mode & 0o777 == 0o600


@pytest.mark.anyio
async def test_c051_sse_se_corta_al_rotar_el_token() -> None:
    gestor = GestorTokenPM(None, token_inicial="viejo")

    async def flujo():
        for i in range(10):
            yield f"m{i}"
            await asyncio.sleep(0)

    recibidos = []
    async for m in _mientras_token_vigente(flujo(), gestor, "viejo"):
        recibidos.append(m)
        if m == "m2":
            gestor.rotar()
    assert recibidos == ["m0", "m1", "m2"]


def test_c015_log_de_acceso_sin_token() -> None:
    reg = logging.LogRecord(
        "uvicorn.access", logging.INFO, __file__, 1, '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:5000", "GET", "/api/eventos?desde=a:1&token_pm=SECRETO123&pantalla=principal", "1.1", 200), None,
    )
    OcultarToken().filter(reg)
    texto = reg.getMessage()
    assert "SECRETO123" not in texto and "token_pm=***&pantalla" in texto


def test_c021_importar_padron_queda_en_bitacora(tmp_path: Path) -> None:
    with TestClient(crear_app(config.cargar(), ruta_bd=tmp_path / "p.db")) as c:
        c.post("/api/incidentes", headers={"X-Perfil": "ci"}, json={"nombre": "Inc", "modo_sombra": True, "t_zona_min": 180})
        csv = "numero_servicio,nombre,compania_id,rango,especialidades\n900,Voluntario 90,,Bombero,\n"
        r = c.post("/api/padron/importar", headers={"X-Perfil": "ayudante_general"}, json={"csv": csv})
        assert r.status_code == 200, r.text
        (e,) = [e for e in c.get("/api/bitacora").json() if e["tipo"] == "padron_importado"]
        assert e["perfil"] == "ayudante_general" and e["detalle"]["voluntarios"] == r.json()["importados"]


def test_c022_la_consola_lleva_ids_y_no_nombres(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="lora_beacon")
    ruta = tmp_path / "c.db"

    async def sembrar() -> None:
        bd = await db.abrir(ruta)
        async with bd.escribir() as tx:
            await personal.registrar_dispositivo(tx, "LB-05", "wearable", _t(0), node_id=5)
        await bd.cerrar()

    asyncio.run(sembrar())
    with TestClient(crear_app(config.cargar(), ruta_bd=ruta)) as c:
        c.post("/api/incidentes", headers={"X-Perfil": "ci"}, json={"nombre": "Inc", "modo_sombra": True, "t_zona_min": 180})
        r = c.post("/api/enlaces", headers={"X-Perfil": "ci"}, json={"dispositivo_id": "LB-05", "nombre": "Nombre Secreto"})
        assert r.status_code == 201, r.text
        bid = r.json()["bombero_id"]
        time.sleep(1.5)  # una evaluación del procesador (periodo 1 s) registra la transición
    assert "Nombre Secreto" not in caplog.text
    assert f"bombero:{bid} (LB-05)" in caplog.text


def test_d117_el_xlsx_real_se_busca_en_data() -> None:
    from lora_beacon import main

    assert main.CARPETA_DATOS == config.RUTA_BD.parent


def test_d115_padron_de_ejemplo_sin_nombres_reales() -> None:
    import openpyxl

    raiz = config.RAIZ_REPO
    wb = openpyxl.load_workbook(raiz / "config" / "ejemplos" / "cbp_penaflor.xlsx", read_only=True)
    nombres = [r[1] for r in wb["Padron"].iter_rows(min_row=2, values_only=True) if r[0] is not None]
    wb.close()
    assert nombres and all(n.startswith("Voluntario ") for n in nombres)
    lineas = (raiz / "config" / "padron_cbp.csv").read_text(encoding="utf-8").splitlines()[1:]
    assert all(ln.split(",")[1].startswith("Voluntario ") for ln in lineas)
