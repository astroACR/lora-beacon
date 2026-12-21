"""Pruebas de presencia multipantalla por SSE y modo --lan (D89)."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from lora_beacon import config
from lora_beacon.api.difusion import Difusor
from lora_beacon.main import crear_app
from lora_beacon.mdns import host_local


@pytest.mark.anyio
async def test_d89_difusor_pantallas_secundarias_y_evento_inmediato():
    d = Difusor(instancia="abcd1234")
    assert d.pantallas_secundarias == 0

    s1 = d.suscribir("principal")
    assert d.pantallas_secundarias == 0
    assert s1.cola.empty()

    # Conectar una pantalla secundaria notifica de inmediato a la principal.
    s2 = d.suscribir("secundaria")
    assert d.pantallas_secundarias == 1
    assert d.clientes == 2

    ev_alta = s1.cola.get_nowait()
    assert ev_alta.seq is None
    assert ev_alta.evento == "pantallas"
    assert ev_alta.datos["pantallas_secundarias"] == 1
    assert ev_alta.datos["clientes_sse"] == 2

    # Desconectar la pantalla secundaria devuelve a 0 de inmediato.
    d.desuscribir(s2)
    assert d.pantallas_secundarias == 0
    ev_baja = s1.cola.get_nowait()
    assert ev_baja.seq is None
    assert ev_baja.evento == "pantallas"
    assert ev_baja.datos["pantallas_secundarias"] == 0
    assert ev_baja.datos["clientes_sse"] == 1

    d.desuscribir(s1)


def test_d89_estado_y_salud_incluyen_pantallas_secundarias(tmp_path):
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=tmp_path / "demo.db", demo=True)) as cliente:
        estado = cliente.get("/api/estado").json()
        salud = cliente.get("/api/salud").json()
        assert estado["pantallas_secundarias"] == 0
        assert salud["pantallas_secundarias"] == 0


@pytest.mark.anyio
async def test_d89_flujo_sse_emite_pantallas_sin_tocar_seq():
    d = Difusor(instancia="test")
    s_principal = d.suscribir("principal")
    # Simular ciclo de suscripción/desuscripción desde flujo secundario.
    gen = d.flujo(None, pulso_s=10.0, pulso=lambda: {"seq": d.seq, "pantallas_secundarias": d.pantallas_secundarias}, pantalla="secundaria")
    primer_chunk = await anext(gen)
    assert "retry:" in primer_chunk
    assert d.pantallas_secundarias == 1

    # El cliente principal recibió el evento inmediato `pantallas`.
    ev = s_principal.cola.get_nowait()
    assert ev.evento == "pantallas"
    assert ev.datos["pantallas_secundarias"] == 1

    # Avanzar hasta el pulso inicial en el stream secundario.
    chunks = [primer_chunk]
    for _ in range(3):
        chunks.append(await anext(gen))
    texto = "".join(chunks)
    assert "event: pulso" in texto
    for linea in texto.splitlines():
        if linea.startswith("data:") and "pantallas_secundarias" in linea:
            datos = json.loads(linea[5:].strip())
            if "salud" in datos or "seq" in datos:
                assert datos["pantallas_secundarias"] == 1

    await gen.aclose()
    assert d.pantallas_secundarias == 0
    ev_fin = s_principal.cola.get_nowait()
    assert ev_fin.evento == "pantallas"
    assert ev_fin.datos["pantallas_secundarias"] == 0
    d.desuscribir(s_principal)


def test_d89_lan_cors_solo_origenes_locales(tmp_path):
    app_lan = crear_app(config.cargar(), tmp_path, lan=True)
    with TestClient(app_lan) as cliente:
        # C-016: la tablet abre la interfaz desde el propio servidor (mismo origen) o desde la app
        # (capacitor://localhost); otra IP o otro *.local de la red no recibe CORS.
        propio = f"http://{host_local().rstrip('.').lower()}:8000"
        for origen in (propio, "capacitor://localhost"):
            r_ok = cliente.options(
                "/api/cuadrillas",
                headers={
                    "Origin": origen,
                    "Access-Control-Request-Method": "PATCH",
                    "Access-Control-Request-Headers": "content-type,x-perfil,x-token-pm",
                },
            )
            assert r_ok.status_code == 200
            assert r_ok.headers.get("access-control-allow-origin") == origen
        for origen in ("http://192.168.1.25:8000", "http://atacante.local"):
            r_no = cliente.options(
                "/api/cuadrillas",
                headers={"Origin": origen, "Access-Control-Request-Method": "PATCH"},
            )
            assert "access-control-allow-origin" not in r_no.headers

        r_local = cliente.options(
            "/api/estado",
            headers={
                "Origin": "http://localhost",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert r_local.status_code == 200
        assert r_local.headers.get("access-control-allow-origin") == "http://localhost"

        r_ext = cliente.options(
            "/api/estado",
            headers={
                "Origin": "https://attacker.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert "access-control-allow-origin" not in r_ext.headers
