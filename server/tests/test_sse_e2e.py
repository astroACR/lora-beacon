"""Criterio "Acepta" de P3, de punta a punta: servidor uvicorn real en modo demo, cliente SSE real.

* Al detener la fuente (corte del gateway), /api/salud y el SSE informan "sin enlace" en ≤ 5 s
  (SIS-INT-03).
* Al reanudar no falta ningún evento: un cliente que se reconecta con Last-Event-ID recibe todos
  los mensajes pendientes, con el seq sin huecos, incluidos el corte, la reconexión y una acción de
  un operador hecha mientras estaba desconectado (SW-UI-08).

Corre en tiempo real (unos segundos): el servidor usa el reloj del sistema.
"""

from __future__ import annotations

import json
import queue
import socket
import threading
import time
from contextlib import closing

import httpx2
import pytest
import uvicorn

from lora_beacon import config
from lora_beacon.main import crear_app

PLAZO_S = 5  # SIS-INT-03


def _puerto_libre() -> int:
    with closing(socket.socket()) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def servidor(tmp_path):
    puerto = _puerto_libre()
    app = crear_app(config.cargar(), tmp_path, tmp_path / "demo.db", demo=True)
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="warning"))
    hilo = threading.Thread(target=srv.run, daemon=True)
    hilo.start()
    limite = time.monotonic() + 20
    while not srv.started:
        assert time.monotonic() < limite, "el servidor no arrancó"
        time.sleep(0.05)
    yield f"http://127.0.0.1:{puerto}"
    srv.should_exit = True
    hilo.join(timeout=10)


class ClienteSse:
    """Lee /api/eventos en un hilo y deja cada mensaje (id, evento, datos, hora) en una cola."""

    def __init__(self, base: str, ultimo_id: str | None = None) -> None:
        self.mensajes: queue.Queue[tuple[str | None, str, dict, float]] = queue.Queue()
        self.ultimo_id: str | None = None  # el último id recibido, como el lastEventId del navegador
        self._cliente = httpx2.Client(base_url=base, timeout=httpx2.Timeout(10, read=None))
        cabeceras = {} if ultimo_id is None else {"Last-Event-ID": ultimo_id}
        self._resp = self._cliente.send(self._cliente.build_request("GET", "/api/eventos", headers=cabeceras), stream=True)
        assert self._resp.status_code == 200
        assert self._resp.headers["content-type"].startswith("text/event-stream")
        self._hilo = threading.Thread(target=self._leer, daemon=True)
        self._hilo.start()

    def _leer(self) -> None:
        campos: dict[str, str] = {}
        try:
            for linea in self._resp.iter_lines():
                if linea:
                    clave, _, valor = linea.partition(": ")
                    campos[clave] = valor
                    continue
                if "id" in campos:
                    self.ultimo_id = campos["id"]
                if "event" in campos:
                    self.mensajes.put((campos.get("id"), campos["event"], json.loads(campos["data"]), time.monotonic()))
                campos = {}
        except Exception:
            pass  # se cerró la conexión

    def esperar(self, condicion, plazo: float = 10.0):
        limite = time.monotonic() + plazo
        while True:
            restante = limite - time.monotonic()
            assert restante > 0, "no llegó el mensaje esperado"
            m = self.mensajes.get(timeout=restante)
            if condicion(m):
                return m

    def cerrar(self) -> None:
        self._resp.close()
        self._cliente.close()
        self._hilo.join(timeout=5)


def _seq(id_: str) -> int:
    return int(id_.rpartition(":")[2])


def _salud(m) -> bool | None:
    _, evento, datos, _ = m
    if evento == "cambios" and "salud" in datos["upsert"]:
        return datos["upsert"]["salud"]["conectado"]
    return None


def test_p3_acepta_sin_enlace_en_5_s_y_reconexion_sin_perder_eventos(servidor):
    api = httpx2.Client(base_url=servidor, timeout=10)
    sse = ClienteSse(servidor)
    id_foto, evento, foto, _ = sse.esperar(lambda m: m[1] == "foto")
    assert foto["entidades"]["salud"]["conectado"] is True
    (alarma,) = [e for e in foto["entidades"].values() if e["tipo"] == "alarma"]  # J. Soto (maqueta)

    # 1. Se detiene la fuente: SSE y /api/salud dicen "sin enlace" en ≤ 5 s (SIS-INT-03).
    corte = time.monotonic()
    assert api.post("/api/demo/gateway/cortar").status_code == 200
    _, _, datos, llegada = sse.esperar(lambda m: _salud(m) is False)
    assert llegada - corte <= PLAZO_S
    salud = api.get("/api/salud").json()
    assert salud["conectado"] is False and time.monotonic() - corte <= PLAZO_S
    pulso = sse.esperar(lambda m: m[1] == "pulso")
    assert pulso[2]["salud"]["conectado"] is False

    # 2. El cliente se desconecta. Mientras tanto vuelve el gateway y un operador reconoce el mayday.
    sse.cerrar()
    ultimo = sse.ultimo_id
    assert ultimo is not None
    assert api.post("/api/demo/gateway/reconectar").status_code == 200
    r = api.post(f"/api/alarmas/{alarma['id']}/reconocer", headers={"X-Perfil": "ci"})
    assert r.status_code == 200, r.text
    seq_objetivo = r.json()["seq"]
    time.sleep(2)  # siguen llegando paquetes del simulador

    # 3. Se reconecta con Last-Event-ID: recibe todo lo pendiente, sin huecos.
    seq_objetivo = max(seq_objetivo, api.get("/api/estado").json()["seq"])
    sse = ClienteSse(servidor, ultimo_id=ultimo)
    recibidos = []
    while not recibidos or _seq(recibidos[-1][0]) < seq_objetivo:
        recibidos.append(sse.esperar(lambda m: m[0] is not None))
    sse.cerrar()
    assert all(m[1] == "cambios" for m in recibidos)  # lo pendiente, no la foto completa
    seqs = [_seq(m[0]) for m in recibidos]
    assert seqs == list(range(_seq(ultimo) + 1, seqs[-1] + 1))
    assert True in [_salud(m) for m in recibidos]  # la reconexión del gateway
    alarmas = [m[2]["upsert"][f"alarma:{alarma['id']}"] for m in recibidos if f"alarma:{alarma['id']}" in m[2]["upsert"]]
    assert alarmas and alarmas[-1]["estado"] == "reconocida" and alarmas[-1]["ack_por"] == "ci"
    assert api.get("/api/salud").json()["conectado"] is True
    api.close()
