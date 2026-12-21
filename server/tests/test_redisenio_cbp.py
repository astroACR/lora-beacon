"""Pruebas del Rediseño Operativo CBP Peñaflor (Fases 1–5).

Cubre:
* Migración 0004 (6 compañías CBP con colores oficiales y rangos X10+, tabla voluntarios sin datos médicos).
* Sincronización CSV del padrón offline (`config/padron_cbp.csv`) y búsqueda `GET /api/padron`.
* Precedencia y códigos radiales de oficiales con voz de mando (`4X`, `X01`–`X03`).
* Auto-incorporación de wearables `X10+` sin caracterizar, elegibles de inmediato para cuadrillas.
* Caracterización automática por telemetría (`Latido.numero_servicio`) y manual (`POST /api/nodos/{id}/caracterizar`).
* Precedencia telemetría vs. manual, detección de reinicio (`contador` cae con `numero_servicio = 0`) y resolución.
* Creación inline de cuadrillas sin payload obligatorio (`Cuadrilla N`, líder automático por mando) y renombrado inline.
* Exportación SCI 211 y SCI 204 con nodos sin caracterizar.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lora_beacon import config
from lora_beacon.db import cuerpo_xlsx, incidentes, padron, personal
from lora_beacon.db.modelos import TipoDispositivo, TipoEvento
from lora_beacon.export.sci204 import datos_sci204
from lora_beacon.export.sci211 import datos_sci211
from lora_beacon.ingest.modelo import EventoRadio
from lora_beacon.ingest.procesador import Procesador
from lora_beacon.ingest.puerto_privado import EstadoLocal, Modo
from lora_beacon.engine.motor import ParamsMotor
from lora_beacon.main import crear_app

pytestmark = pytest.mark.anyio

T0 = datetime(2026, 12, 4, 10, 0, 0, tzinfo=timezone(timedelta(hours=-3)))
HDR_CI = {"X-Perfil": "ci"}


def _t(seg: float) -> datetime:
    return T0 + timedelta(seconds=seg)


async def _cargar_cbp_xlsx(bd) -> None:
    ruta_xlsx = Path(__file__).resolve().parents[2] / "config" / "ejemplos" / "cbp_penaflor.xlsx"
    res = await cuerpo_xlsx.analizar_xlsx(ruta_xlsx.read_bytes(), bd.lector)
    assert res.valido is True
    async with bd.escribir() as tx:
        await cuerpo_xlsx.aplicar_xlsx(tx, res, ts=T0, perfil="ci")


def test_info_mando_precedencia_y_codigos_cbp() -> None:
    assert padron.info_mando("1º Comandante", None) == (1, "K1")
    assert padron.info_mando("Capitán", 3) == (10, "43")
    assert padron.info_mando("Capitan", 1) == (10, "41")
    assert padron.info_mando("Teniente 1º", 3) == (11, "301")
    assert padron.info_mando("Teniente 2º", 3) == (12, "302")
    assert padron.info_mando("Teniente 3º", 2) == (13, "203")
    assert padron.info_mando("Ayudante", 3) == (15, "305")
    # Cargos sin voz de mando en incidente: basta caracterizarlos
    for cargo in ("Director", "Secretario", "Tesorero", "Maquinista", "Intendente", "Voluntario"):
        orden, codigo = padron.info_mando(cargo, 3)
        assert orden >= 90, cargo
        assert codigo is None, cargo


async def test_migracion_0004_companias_y_padron_csv(bd) -> None:
    assert await padron.companias(bd.lector) == []
    await _cargar_cbp_xlsx(bd)

    comps = await padron.companias(bd.lector)
    assert len(comps) == 6
    assert [(c.id, c.color_hex, c.rango_inicio, c.rango_fin) for c in comps] == [
        (1, "#1B3A6B", 110, 199),
        (2, "#C81E1E", 210, 299),
        (3, "#38BDF8", 310, 399),
        (4, "#7A1C3A", 410, 499),
        (5, "#1E5631", 510, 599),
        (6, "#111827", 610, 699),
    ]
    assert padron.inferir_compania_id("314", comps) == 3
    assert padron.inferir_compania_id("LB-612", comps) == 6
    assert padron.inferir_compania_id("LB-01", comps) is None

    ruta_csv = Path(__file__).resolve().parents[2] / "config" / "padron_cbp.csv"
    async with bd.escribir() as tx:
        n = await padron.sincronizar_csv(tx, ruta_csv)
    assert n >= 20

    v = await padron.obtener_voluntario(bd.lector, 301)
    assert v is not None
    assert v.nombre == "Voluntario 11"
    assert v.compania_id == 3
    assert v.rango == "Capitán"
    assert "GTO Forestal" in v.especialidades

    busq = await padron.buscar_voluntarios(bd.lector, "301")
    assert busq and busq[0].numero_servicio == 301


async def test_auto_incorporacion_telemetria_reinicio_y_conflicto(bd) -> None:
    p = ParamsMotor.desde(config.cargar())
    await _cargar_cbp_xlsx(bd)
    ruta_csv = Path(__file__).resolve().parents[2] / "config" / "padron_cbp.csv"
    async with bd.escribir() as tx:
        await padron.sincronizar_csv(tx, ruta_csv)
        await incidentes.abrir(
            tx, nombre="Incendio Peñaflor", tipo="forestal", modo_sombra=True, t_zona_min=60, t_rastro="30m", ts=T0, perfil="ci"
        )
        await personal.registrar_dispositivo(tx, "314", TipoDispositivo.WEARABLE, T0, node_id=0x314)
        await personal.registrar_dispositivo(tx, "312", TipoDispositivo.WEARABLE, T0, node_id=0x312)

    ahora = _t(10)
    proc = Procesador(bd, p, lambda: ahora, periodo_evaluacion_s=5.0)
    await proc.iniciar()

    # 1. Nodo 314 transmite sin numero_servicio -> entra automáticamente como sin caracterizar en 3ª Cía
    foto = await proc.procesar(
        [
            EventoRadio(
                node_id=0x314,
                tipo=TipoEvento.LATIDO,
                ts_rx=_t(10),
                modo=Modo.WEARABLE,
                estado_local=EstadoLocal.MOVIMIENTO,
                contador=1,
                tiene_clave_gw=True,
                temp_c=31.0,
            )
        ]
    )
    f314 = next(b for b in foto.bomberos if b.dispositivo_id == "314")
    assert f314.caracterizado is False
    assert f314.compania_id == 3
    assert f314.compania_color == "#38BDF8"
    assert f314.codigo_oficial is None

    # 2. Nodo 312 llega con numero_servicio=301 por telemetría -> se caracteriza automáticamente como Capitán 43
    foto = await proc.procesar(
        [
            EventoRadio(
                node_id=0x312,
                tipo=TipoEvento.LATIDO,
                ts_rx=_t(15),
                modo=Modo.WEARABLE,
                estado_local=EstadoLocal.MOVIMIENTO,
                contador=5,
                tiene_clave_gw=True,
                temp_c=32.0,
                numero_servicio=301,
            )
        ]
    )
    f312 = next(b for b in foto.bomberos if b.dispositivo_id == "312")
    assert f312.caracterizado is True
    assert f312.nombre == "Voluntario 11"
    assert f312.rango == "Capitán"
    assert f312.codigo_oficial == "43"
    assert f312.orden_mando == 10
    assert f312.origen_caracterizacion == "telemetria"

    # 3. Reinicio de Nodo 312: contador cae (5 -> 0) y numero_servicio llega en 0 (None)
    #    Nunca sobreescribe a Voluntario 11 y genera reinicio_sugerencia
    foto = await proc.procesar(
        [
            EventoRadio(
                node_id=0x312,
                tipo=TipoEvento.LATIDO,
                ts_rx=_t(30),
                modo=Modo.WEARABLE,
                estado_local=EstadoLocal.MOVIMIENTO,
                contador=0,
                tiene_clave_gw=True,
                temp_c=32.0,
                numero_servicio=None,
            )
        ]
    )
    f312 = next(b for b in foto.bomberos if b.dispositivo_id == "312")
    assert f312.nombre == "Voluntario 11"
    assert f312.reinicio_sugerencia == (301, "Voluntario 11")

    # 4. Caracterización manual en Nodo 314 (#305 Voluntario 12, Tte 1º -> 301), luego llega telemetría con #319 -> conflicto
    async with bd.escribir() as tx:
        inc = await incidentes.abierto(tx)
        assert inc is not None
        await padron.caracterizar_nodo(
            tx, incidente_id=inc.id, dispositivo_id="314", ts=_t(40), perfil="ci", origen="manual", numero_servicio=305
        )
    await proc.refrescar()
    foto = await proc.procesar(
        [
            EventoRadio(
                node_id=0x314,
                tipo=TipoEvento.LATIDO,
                ts_rx=_t(50),
                modo=Modo.WEARABLE,
                estado_local=EstadoLocal.MOVIMIENTO,
                contador=2,
                tiene_clave_gw=True,
                numero_servicio=319,
            )
        ]
    )
    f314 = next(b for b in foto.bomberos if b.dispositivo_id == "314")
    assert f314.nombre == "Voluntario 12"  # Manual no se sobreescribe
    assert f314.codigo_oficial == "301"
    assert f314.conflicto_servicio == (319, "Voluntario 14")


def test_api_inline_cuadrillas_caracterizacion_y_export_sci(tmp_path: Path) -> None:
    ruta_bd = tmp_path / "cbp.db"
    reloj = [T0]
    app = crear_app(config.cargar(), ruta_bd=ruta_bd, reloj=lambda: reloj[0])

    with TestClient(app) as cliente:
        # Cargar Cuerpo/Compañías/Padrón ejemplo CBP Peñaflor (D92)
        r_ej = cliente.get("/api/cuerpo/plantilla.xlsx?ejemplo=true")
        assert r_ej.status_code == 200
        r_imp = cliente.post("/api/cuerpo/importar?dry_run=false", content=r_ej.content, headers=HDR_CI)
        assert r_imp.status_code == 200 and r_imp.json()["aplicado"] is True

        # Abrir incidente
        r = cliente.post(
            "/api/incidentes",
            headers=HDR_CI,
            json={"nombre": "Estructural Peñaflor", "tipo": "estructural", "modo_sombra": True, "t_zona_min": 60},
        )
        assert r.status_code == 201
        inc_id = r.json()["id"]

        # Verificar estado trae las 6 compañías CBP
        est = cliente.get("/api/estado").json()
        assert len(est["companias"]) == 6

        # Buscar en padrón
        pad = cliente.get("/api/padron?q=Voluntario 11").json()
        assert any(v["numero_servicio"] == 301 and v["codigo_oficial"] == "43" for v in pad["voluntarios"])

        # Registrar 2 wearables CBP (314 anónimo y 312 caracterizado como Capitán)
        async def _sembrar() -> None:
            async with app.state.bd.escribir() as tx:
                await personal.registrar_dispositivo(tx, "314", TipoDispositivo.WEARABLE, T0, node_id=0x314)
                await personal.registrar_dispositivo(tx, "312", TipoDispositivo.WEARABLE, T0, node_id=0x312)
                await padron.asegurar_operativo(tx, incidente_id=inc_id, dispositivo_id="314", ts=T0, perfil="ci")
                await padron.asegurar_operativo(tx, incidente_id=inc_id, dispositivo_id="312", ts=T0, perfil="ci")
            await app.state.procesador.refrescar()

        import asyncio

        asyncio.run(_sembrar())

        # Caracterizar 312 sin exigir cuadrilla
        rc = cliente.post("/api/nodos/312/caracterizar", headers=HDR_CI, json={"numero_servicio": 301})
        assert rc.status_code == 200

        est = cliente.get("/api/estado").json()
        bomberos_api = [v for v in est["entidades"].values() if v["tipo"] == "bombero"]
        b314 = next(b for b in bomberos_api if b["dispositivo_id"] == "314")
        b312 = next(b for b in bomberos_api if b["dispositivo_id"] == "312")
        assert b314["caracterizado"] is False
        assert b312["caracterizado"] is True and b312["codigo_oficial"] == "43"

        # Crear cuadrilla inline SIN nombre (con anónimo + oficial -> elige al oficial como líder)
        rcu = cliente.post(
            "/api/cuadrillas",
            headers=HDR_CI,
            json={"miembros": [b314["bombero_id"], b312["bombero_id"]], "auto_lider": True},
        )
        assert rcu.status_code == 201
        cu_id = rcu.json()["id"]

        est = cliente.get("/api/estado").json()
        cu = est["entidades"][f"cuadrilla:{cu_id}"]
        assert cu["nombre"] == "Cuadrilla 1"
        assert cu["lider_bombero_id"] == b312["bombero_id"]

        # Edición inline de nombre y tarea
        rp = cliente.patch(
            f"/api/cuadrillas/{cu_id}",
            headers=HDR_CI,
            json={"nombre": "Búsqueda 3ª Cía", "tarea": "Ventilación techo"},
        )
        assert rp.status_code == 200
        est = cliente.get("/api/estado").json()
        assert est["entidades"][f"cuadrilla:{cu_id}"]["nombre"] == "Búsqueda 3ª Cía"
        assert est["entidades"][f"cuadrilla:{cu_id}"]["tarea"] == "Ventilación techo"

        # Exportación SCI 211 y SCI 204 con nodo 314 sin caracterizar
        res = cliente.get(f"/api/incidentes/{inc_id}/resumen").json()
        nombres_211 = [f["nombre"] for f in res["sci211"]]
        assert "Voluntario 11" in nombres_211
        assert "Sin caracterizar (3ª Cía · Nodo 314)" in nombres_211
        assert "Sin caracterizar (3ª Cía · Nodo 314)" in res["sci204"][0]["integrantes"]
