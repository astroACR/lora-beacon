"""Pruebas de P5b (D40): `GET /api/version`, helper de URLs LAN y ciclo de vida de `AnunciadorMDNS`."""

from __future__ import annotations

import logging
import socket
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from lora_beacon import config, mdns
from lora_beacon.api.version import CONTRATO_B4
from lora_beacon.main import crear_app


class _ZeroconfFalso:
    """Sustituto liviano de AsyncZeroconf para verificar el registro sin tráfico multicast real."""

    def __init__(self, *, fallar_registro: Exception | None = None, fallar_cierre: Exception | None = None) -> None:
        self.fallar_registro = fallar_registro
        self.fallar_cierre = fallar_cierre
        self.registrados: list[Any] = []
        self.desregistrados: list[Any] = []
        self.cerrado = False

    async def async_register_service(self, info: Any) -> None:
        if self.fallar_registro is not None:
            raise self.fallar_registro
        self.registrados.append(info)

    async def async_unregister_service(self, info: Any) -> None:
        self.desregistrados.append(info)

    async def async_close(self) -> None:
        self.cerrado = True
        if self.fallar_cierre is not None:
            raise self.fallar_cierre


def test_get_api_version_devuelve_contrato_y_urls_lan(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mdns, "ips_lan_servidor", lambda: ["192.168.43.10", "10.0.0.5"])
    cliente = TestClient(crear_app(config.cargar(), tmp_path))

    r = cliente.get("/api/version")
    assert r.status_code == 200
    datos = r.json()
    assert datos == {
        "servicio": "lora-beacon",
        "servidor": "0.0.1",
        "contrato_b4": CONTRATO_B4,
        "requiere_token_pm": False,
        "urls_lan": ["http://192.168.43.10:8000", "http://10.0.0.5:8000"],
    }
    assert CONTRATO_B4 == 1


def test_get_api_version_usa_puerto_de_la_peticion(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mdns, "ips_lan_servidor", lambda: ["192.168.1.55"])
    cliente = TestClient(crear_app(config.cargar(), tmp_path), base_url="http://127.0.0.1:8765")

    r = cliente.get("/api/version")
    assert r.status_code == 200
    assert r.json()["urls_lan"] == ["http://192.168.1.55:8765"]


def test_urls_lan_excluye_loopback_y_apipa(monkeypatch: pytest.MonkeyPatch) -> None:
    entradas = [
        (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 0)),
        (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("169.254.10.2", 0)),
        (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("192.168.10.20", 0)),
        (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("192.168.10.20", 0)),
        (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("10.20.30.40", 0)),
    ]
    monkeypatch.setattr(socket, "getaddrinfo", lambda *_args, **_kw: entradas)

    assert mdns.ips_lan_servidor() == ["192.168.10.20", "10.20.30.40"]
    assert mdns.urls_lan_servidor(8000) == ["http://192.168.10.20:8000", "http://10.20.30.40:8000"]


@pytest.mark.anyio
async def test_anunciador_mdns_ciclo_de_vida_y_propiedades_txt() -> None:
    falso = _ZeroconfFalso()
    anunciador = mdns.AnunciadorMDNS(
        puerto=8000,
        ips=["192.168.1.42"],
        nombre="LoRa Beacon PM",
        fabrica_zeroconf=lambda: falso,
    )

    assert not anunciador.activo
    assert await anunciador.iniciar() is True
    assert anunciador.activo
    assert len(falso.registrados) == 1

    info = falso.registrados[0]
    assert info.type == "_lorabeacon._tcp.local."
    assert info.name == "LoRa Beacon PM._lorabeacon._tcp.local."
    assert info.port == 8000
    assert info.parsed_addresses() == ["192.168.1.42"]
    assert info.properties[b"contrato_b4"] == b"1"
    assert info.properties[b"version"] == b"0.0.1"
    assert info.properties[b"ruta"] == b"/api/version"

    # Llamar iniciar de nuevo es idempotente.
    assert await anunciador.iniciar() is True
    assert len(falso.registrados) == 1

    await anunciador.cerrar()
    assert not anunciador.activo
    assert falso.desregistrados == [info]
    assert falso.cerrado is True

    # Cerrar dos veces no falla.
    await anunciador.cerrar()


@pytest.mark.anyio
async def test_anunciador_mdns_tolera_fallo_multicast(caplog: pytest.LogCaptureFixture) -> None:
    falso = _ZeroconfFalso(fallar_registro=OSError("multicast deshabilitado"))
    anunciador = mdns.AnunciadorMDNS(
        puerto=8000,
        ips=["192.168.1.42"],
        fabrica_zeroconf=lambda: falso,
    )

    with caplog.at_level(logging.WARNING, logger="lora_beacon.mdns"):
        ok = await anunciador.iniciar()

    assert ok is False
    assert not anunciador.activo
    assert falso.cerrado is True
    assert any("multicast deshabilitado" in r.message for r in caplog.records)


@pytest.mark.anyio
async def test_anunciador_mdns_sin_ips_no_falla(caplog: pytest.LogCaptureFixture) -> None:
    anunciador = mdns.AnunciadorMDNS(puerto=8000, ips=[])

    with caplog.at_level(logging.WARNING, logger="lora_beacon.mdns"):
        ok = await anunciador.iniciar()

    assert ok is False
    assert not anunciador.activo
    await anunciador.cerrar()


def test_crear_app_con_lan_inicia_y_cierra_anunciador_mdns(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import lora_beacon.main as main_mod

    eventos: list[str] = []

    class _AnunciadorFalso:
        def __init__(self, puerto: int) -> None:
            eventos.append(f"init:{puerto}")

        async def iniciar(self) -> bool:
            eventos.append("iniciar")
            return True

        async def cerrar(self) -> None:
            eventos.append("cerrar")

    monkeypatch.setattr(main_mod, "AnunciadorMDNS", _AnunciadorFalso)
    app = crear_app(config.cargar(), tmp_path, lan=True, puerto_aviso=8123)
    with TestClient(app) as cliente:
        assert cliente.app.state.anunciador is not None
        assert eventos == ["init:8123", "iniciar"]
    assert eventos == ["init:8123", "iniciar", "cerrar"]
