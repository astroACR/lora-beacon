"""Pruebas del Pivote Nacional (D92) y Coexistencia Wearable/Sin Wearable (D93)."""

from __future__ import annotations

import io
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from lora_beacon import config
from lora_beacon.db import cuadrillas, cuerpo_xlsx, incidentes, padron, personal
from lora_beacon.db.modelos import TipoDispositivo, TipoEvento
from lora_beacon.engine.motor import Estado, ParamsMotor
from lora_beacon.export.sci204 import datos_sci204
from lora_beacon.export.sci211 import datos_sci211
from lora_beacon.geo.utm import a_utm
from lora_beacon.ingest.modelo import EventoRadio
from lora_beacon.ingest.procesador import Procesador
from lora_beacon.main import crear_app

pytestmark = pytest.mark.anyio

T0 = datetime(2026, 12, 5, 10, 0, 0, tzinfo=timezone(timedelta(hours=-3)))
HDR_CI = {"X-Perfil": "ci"}


def _t(seg: float) -> datetime:
    return T0 + timedelta(seconds=seg)


def _xlsx_bytes(
    *,
    cuerpo_rows: list[list],
    companias_rows: list[list],
    oficialidad_rows: list[list] | None = None,
    especialidades_rows: list[list] | None = None,
    padron_rows: list[list],
) -> bytes:
    wb = Workbook()
    h1 = wb.active
    assert h1 is not None
    h1.title = "Cuerpo"
    h1.append(["nombre", "sigla", "comuna", "region", "color_institucional", "zona_utm"])
    for r in cuerpo_rows:
        h1.append(r)

    h2 = wb.create_sheet("Companias")
    h2.append(["numero", "nombre", "nombre_corto", "color_hex", "rango_wearable_inicio", "rango_wearable_fin"])
    for r in companias_rows:
        h2.append(r)

    if oficialidad_rows is not None:
        h3 = wb.create_sheet("Oficialidad")
        h3.append(["cargo", "ambito", "tipo", "orden_mando", "patron_clave_radial"])
        for r in oficialidad_rows:
            h3.append(r)

    h4 = wb.create_sheet("Especialidades")
    h4.append(["nombre", "abreviatura", "mostrar_en_filtro"])
    for r in (especialidades_rows or []):
        h4.append(r)

    h5 = wb.create_sheet("Padron")
    h5.append(["numero_servicio", "nombre", "compania", "cargo", "clave_radial", "especialidades"])
    for r in padron_rows:
        h5.append(r)

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


async def test_instalacion_nueva_arranca_limpia_y_utm_auto(bd) -> None:
    assert await padron.obtener_cuerpo(bd.lector) is None
    assert await padron.companias(bd.lector) == []
    assert await padron.especialidades(bd.lector) == []
    # Plantilla base chilena de Oficialidad viene pre-cargada en 0005.
    ofs = await padron.oficialidad(bd.lector)
    assert any(o.cargo == "1º Comandante" and o.ambito == "comandancia" for o in ofs)
    assert any(o.cargo == "Capitán" and o.patron_clave_radial == "4{cia}" for o in ofs)

    # UTM automático por GPS: Temuco (18S) vs Peñaflor (19S)
    u_temuco = a_utm(-38.7359, -72.5904, None, "S")
    u_penaflor = a_utm(-33.6080, -70.9200, None, "S")
    assert u_temuco.zona == 18
    assert u_penaflor.zona == 19


async def test_d92_dry_run_errores_fila_por_fila_y_alta_4_digitos_y_baja_logica(bd) -> None:
    # 1. Archivo con errores: rango solapado, especialidad inválida, oficial operativo sin clave radial
    malo = _xlsx_bytes(
        cuerpo_rows=[["Cuerpo de Bomberos de Temuco", "CBT", "Temuco", "La Araucanía", "#1D4ED8", "18S"]],
        companias_rows=[
            ["10", "10ª Compañía", "10ª Cía", "#1B3A6B", 1010, 1099],
            ["11", "11ª Compañía", "11ª Cía", "#C81E1E", 1050, 1199],  # solapado
        ],
        oficialidad_rows=[
            ["1º Comandante", "comandancia", "operativo", 1, ""],  # sin patrón -> exige clave explícita
            ["Capitán", "compania", "operativo", 10, "4{cia}"],
            ["Voluntario", "compania", "administrativo", 99, ""],
        ],
        especialidades_rows=[["Rescate Agreste", "AGR", "Sí"]],
        padron_rows=[
            [1, "J. Pérez", "10", "1º Comandante", "", ""],  # falta clave_radial obligatoria
            [101, "M. Soto", "10", "Voluntario", "", "Inexistente"],  # especialidad fuera del catálogo
        ],
    )
    res_malo = await cuerpo_xlsx.analizar_xlsx(malo, bd.lector)
    assert res_malo.valido is False
    campos = {(e.hoja, e.campo) for e in res_malo.errores}
    assert ("Companias", "rango_wearable_inicio") in campos
    assert ("Padron", "clave_radial") in campos
    assert ("Padron", "especialidades") in campos

    # 2. Archivo válido con compañía de 4 dígitos (1010–1099), Brigada B1 sin rango y Comandancia
    bueno = _xlsx_bytes(
        cuerpo_rows=[["Cuerpo de Bomberos de Temuco", "CBT", "Temuco", "La Araucanía", "#1D4ED8", "18S"]],
        companias_rows=[
            ["10", "10ª Compañía", "10ª Cía", "#1B3A6B", 1010, 1099],
            ["B1", "Brigada Labranza", "Brig. 1", "#1E5631", "", ""],
        ],
        especialidades_rows=[
            ["Rescate Agreste", "AGR", "Sí"],
            ["Hazmat", "HAZ", "No"],
        ],
        padron_rows=[
            [1, "J. Pérez", "", "1º Comandante", "K1", "Rescate Agreste"],
            [1001, "C. Lagos", "10", "Capitán", "", "Rescate Agreste;Hazmat"],
            [1002, "A. Silva", "B1", "Voluntario", "", ""],
        ],
    )
    res_ok = await cuerpo_xlsx.analizar_xlsx(bueno, bd.lector)
    assert res_ok.valido is True
    assert res_ok.resumen["padron_nuevos"] == 3

    async with bd.escribir() as tx:
        await cuerpo_xlsx.aplicar_xlsx(tx, res_ok, ts=T0, perfil="ci")

    cu = await padron.obtener_cuerpo(bd.lector)
    assert cu is not None and cu.sigla == "CBT" and cu.zona_utm == "18S"
    comps = await padron.companias(bd.lector)
    assert len(comps) == 2
    assert padron.inferir_compania_id("LB-1025", comps) == comps[0].id
    assert padron.inferir_compania_id("LB-99", comps) is None  # pool común -> Sin compañía

    # Oficialidad y clave radial
    ofs = await padron.oficialidad(bd.lector)
    v_cmd = await padron.obtener_voluntario(bd.lector, 1)
    assert v_cmd is not None and v_cmd.clave_radial == "K1"
    assert padron.info_mando_detalle(v_cmd.rango, v_cmd.compania_id, clave_radial=v_cmd.clave_radial, lista_oficialidad=ofs) == (1, "K1", "comandancia")

    # 3. Re-importación quitando al voluntario 1002 -> baja lógica (activo = 0)
    reimp = _xlsx_bytes(
        cuerpo_rows=[["Cuerpo de Bomberos de Temuco", "CBT", "Temuco", "La Araucanía", "#1D4ED8", "18S"]],
        companias_rows=[
            ["10", "10ª Compañía", "10ª Cía", "#1B3A6B", 1010, 1099],
            ["B1", "Brigada Labranza", "Brig. 1", "#1E5631", "", ""],
        ],
        especialidades_rows=[["Rescate Agreste", "AGR", "Sí"]],
        padron_rows=[
            [1, "J. Pérez", "", "1º Comandante", "K1", "Rescate Agreste"],
            [1001, "C. Lagos", "10", "Capitán", "", "Rescate Agreste"],
        ],
    )
    res_re = await cuerpo_xlsx.analizar_xlsx(reimp, bd.lector)
    assert res_re.valido is True
    assert res_re.resumen["padron_bajas_logicas"] == 1
    async with bd.escribir() as tx:
        await cuerpo_xlsx.aplicar_xlsx(tx, res_re, ts=_t(60), perfil="ci")
    v_baja = await padron.obtener_voluntario(bd.lector, 1002)
    assert v_baja is not None and v_baja.activo is False


def test_d92_y_d93_api_completa_dry_run_nominal_promocion_y_sci(tmp_path) -> None:
    app = crear_app(config.cargar(), ruta_bd=tmp_path / "pivote.db", reloj=lambda: T0)
    with TestClient(app) as client:
        # 1. Descargar plantilla y ejemplo
        r_tpl = client.get("/api/cuerpo/plantilla.xlsx")
        assert r_tpl.status_code == 200
        assert len(r_tpl.content) > 500

        r_ej = client.get("/api/cuerpo/plantilla.xlsx?ejemplo=true")
        assert r_ej.status_code == 200

        # 2. Dry-run + importar ejemplo CBP Peñaflor
        r_dry = client.post("/api/cuerpo/importar?dry_run=true", content=r_ej.content, headers=HDR_CI)
        assert r_dry.status_code == 200
        assert r_dry.json()["valido"] is True
        assert client.get("/api/cuerpo").json()["configurado"] is False  # dry-run no modificó BD

        r_imp = client.post("/api/cuerpo/importar?dry_run=false", content=r_ej.content, headers=HDR_CI)
        assert r_imp.status_code == 200
        assert r_imp.json()["aplicado"] is True
        est = client.get("/api/estado").json()
        assert est["cuerpo"]["sigla"] == "CBP"
        assert len(est["companias"]) == 6
        assert len(est["especialidades"]) == 4

        # Búsqueda en padrón por nombre, número de bombero y clave de cargo ("43" -> Capitán 3ª)
        pad_cargo = client.get("/api/padron?q=43").json()
        assert pad_cargo["voluntarios"]
        assert pad_cargo["voluntarios"][0]["codigo_oficial"] == "43"
        assert pad_cargo["voluntarios"][0]["numero_servicio"] == 301
        pad_num = client.get("/api/padron?q=301").json()
        assert pad_num["voluntarios"][0]["numero_servicio"] == 301
        pad_nom = client.get("/api/padron?q=voluntario 11").json()
        assert any(v["numero_servicio"] == 301 for v in pad_nom["voluntarios"])

        # 3. Abrir incidente y crear cuadrilla con 0 wearables (Sin tracking RF) + personal nominal + sin_nominar
        r_inc = client.post(
            "/api/incidentes",
            json={"nombre": "Forestal Masivo", "tipo": "forestal", "modo_sombra": True, "t_zona_min": 60, "t_rastro": "30m"},
            headers=HDR_CI,
        )
        assert r_inc.status_code == 201

        r_cu = client.post("/api/cuadrillas", json={"nombre": "Cuadrilla Sur", "sin_nominar": 3}, headers=HDR_CI)
        assert r_cu.status_code == 201
        cu_id = r_cu.json()["id"]

        # Agregar 2 nominales sin wearable desde el padrón (Nº 301 Capitán y Nº 319 Voluntario)
        r_n1 = client.post("/api/personal/nominal", json={"numero_servicio": 301, "cuadrilla_id": cu_id}, headers=HDR_CI)
        assert r_n1.status_code == 201
        b1_id = r_n1.json()["bombero_id"]

        r_n2 = client.post("/api/personal/nominal", json={"numero_servicio": 319, "cuadrilla_id": cu_id}, headers=HDR_CI)
        assert r_n2.status_code == 201

        est = client.get("/api/estado").json()
        cu_ent = est["entidades"][f"cuadrilla:{cu_id}"]
        assert cu_ent["sin_tracking_rf"] is True
        assert cu_ent["con_wearable"] == 0
        assert cu_ent["sin_wearable"] == 5  # 2 nominales + 3 sin nominar
        assert cu_ent["dotacion_total"] == 5

        b1_ent = est["entidades"][f"bombero:{b1_id}"]
        assert b1_ent["dispositivo_id"] is None
        assert b1_ent["estado"] == Estado.SIN_EQUIPO.value  # Nunca OK RF

        # Desplegar cuadrilla de 5 integrantes (2 nominales + 3 sin nominar) -> cumple n_min_cuadrilla = 5!
        r_desp = client.post(f"/api/cuadrillas/{cu_id}/desplegar", headers=HDR_CI)
        assert r_desp.status_code == 200
        assert r_desp.json()["aviso_minimo"] is None

        # Registrar wearable en BD y promover al Capitán b1_id sin perder cuadrilla ni despliegue
        import anyio

        async def _reg() -> None:
            async with app.state.bd.escribir() as tx:
                await personal.registrar_dispositivo(tx, "LB-310", TipoDispositivo.WEARABLE, T0, node_id=0x310)
            await app.state.procesador.refrescar()

        anyio.from_thread.run(_reg) if False else None
        import sqlite3

        with sqlite3.connect(tmp_path / "pivote.db") as conn:
            conn.execute(
                "INSERT INTO dispositivo (id, node_id, tipo, hw_version) VALUES (?, ?, ?, ?)",
                ("LB-310", 0x310, "wearable", "rev-a"),
            )
            conn.commit()
        r_prom = client.post(f"/api/personal/{b1_id}/enlazar-equipo", json={"dispositivo_id": "LB-310"}, headers=HDR_CI)
        assert r_prom.status_code == 200

        est2 = client.get("/api/estado").json()
        cu_ent2 = est2["entidades"][f"cuadrilla:{cu_id}"]
        assert cu_ent2["sin_tracking_rf"] is False
        assert cu_ent2["con_wearable"] == 1
        assert cu_ent2["sin_wearable"] == 4
        assert cu_ent2["dotacion_total"] == 5
        assert est2["entidades"][f"bombero:{b1_id}"]["dispositivo_id"] == "LB-310"
        assert est2["entidades"][f"bombero:{b1_id}"]["cuadrilla_id"] == cu_id

        # Verificar resumen SCI 211 y SCI 204
        inc_id = est2["entidades"]["incidente"]["id"]
        resumen = client.get(f"/api/incidentes/{inc_id}/resumen").json()
        sci211_por_id = {x["bombero_id"]: x for x in resumen["sci211"]}
        assert sci211_por_id[b1_id]["equipos"] == "LB-310"
        b2_id = r_n2.json()["bombero_id"]
        assert sci211_por_id[b2_id]["equipos"] == "Sin dispositivo"

        sci204_cu = next(x for x in resumen["sci204"] if x["cuadrilla_id"] == cu_id)
        assert sci204_cu["cantidad_integrantes"] == 5
        assert "+3 sin nominar" in sci204_cu["integrantes"]
        assert "(Sin dispositivo)" in sci204_cu["integrantes"]
