"""Difusión por SSE con seq (B4): cambios, Last-Event-ID, pulso y salud del enlace (SIS-INT-03).

El procesador y el simulador corren con un reloj falso. Solo las pruebas del pulso esperan de
verdad, unas décimas de segundo, porque el pulso depende del reloj del bucle de asyncio.
"""

from __future__ import annotations

import asyncio
import json
from datetime import timedelta

import pytest
from conftest import T0
from test_procesador import Reloj
from test_simulador import PARAMS, P, T_FOTO

from lora_beacon.api.difusion import Difusor, MonitorEnlace
from lora_beacon.api.entidades import Serializador
from lora_beacon.db import eventos
from lora_beacon.ingest.procesador import Procesador
from lora_beacon.ingest.simulador import Simulador

pytestmark = pytest.mark.anyio


def ent(**kw):
    return {"salud": {"tipo": "salud"}, **{k: {"tipo": "x", "v": v} for k, v in kw.items()}}


def leer(texto: str) -> tuple[str | None, str | None, dict | None]:
    """(id, evento, datos) de un mensaje SSE."""
    campos = dict(linea.split(": ", 1) for linea in texto.strip().split("\n"))
    datos = json.loads(campos["data"]) if "data" in campos else None
    return campos.get("id"), campos.get("event"), datos


# --- Difusor ---------------------------------------------------------------------------------


def test_b4_publica_solo_lo_que_cambia_con_seq_monotonico():
    d = Difusor(instancia="abc")
    m1 = d.publicar(ent(a=1, b=2), T0)
    assert m1 is not None and m1.seq == 1 and set(m1.datos["upsert"]) == {"salud", "a", "b"}
    assert d.publicar(ent(a=1, b=2), T0 + timedelta(seconds=1)) is None  # nada cambió: sin mensaje
    m2 = d.publicar(ent(a=1, c=3), T0 + timedelta(seconds=2))
    assert m2.seq == 2 and m2.datos["upsert"] == {"c": {"tipo": "x", "v": 3}} and m2.datos["quitar"] == ["b"]
    assert d.foto()["seq"] == 2 and set(d.foto()["entidades"]) == {"salud", "a", "c"}
    assert d.foto()["ahora"] == "2026-11-30T11:20:02.000-03:00"


def test_sw_ui_08_last_event_id_devuelve_lo_pendiente_o_pide_la_foto():
    d = Difusor(instancia="abc", historial=3)
    for i in range(5):
        d.publicar(ent(a=i), T0)
    assert d.seq == 5
    assert [m.seq for m in d.pendientes("abc:3")] == [4, 5]
    assert d.pendientes("abc:5") == []
    assert d.pendientes("abc:2") == [m for m in d._historial]  # el historial (3, 4, 5) aún cubre
    assert d.pendientes("abc:1") is None  # falta el 2: el historial no lo cubre
    assert d.pendientes("otra:4") is None  # otra instancia: el servidor se reinició
    assert d.pendientes("abc:9") is None  # un seq que esta instancia no ha emitido
    assert d.pendientes(None) is None and d.pendientes("basura") is None


async def _primeros(flujo, n):
    return [leer(await anext(flujo)) for _ in range(n)]


async def test_sse_sin_id_envia_retry_foto_y_pulso_y_luego_los_cambios():
    d = Difusor(instancia="abc")
    d.publicar(ent(a=1), T0)
    flujo = d.flujo(None, pulso_s=60, pulso=lambda: {"p": 1})
    assert (await anext(flujo)).startswith("retry: ")
    (fid, fev, fdatos), (_, pev, _) = await _primeros(flujo, 2)
    assert (fid, fev, fdatos["seq"]) == ("abc:1", "foto", 1)
    assert pev == "pulso"
    d.publicar(ent(a=2), T0)
    mid, mev, mdatos = leer(await anext(flujo))
    assert (mid, mev, mdatos["upsert"]) == ("abc:2", "cambios", {"a": {"tipo": "x", "v": 2}})
    await flujo.aclose()
    assert d.clientes == 0


async def test_sw_ui_08_reconexion_recibe_lo_pendiente_sin_duplicados():
    d = Difusor(instancia="abc")
    for i in range(4):
        d.publicar(ent(a=i), T0)
    flujo = d.flujo("abc:2", pulso_s=60, pulso=lambda: {})
    await anext(flujo)  # retry
    assert [x[0] for x in await _primeros(flujo, 3)] == ["abc:3", "abc:4", None]  # pendientes y pulso
    d.publicar(ent(a=9), T0)
    assert leer(await anext(flujo))[0] == "abc:5"
    await flujo.aclose()


async def test_sis_int_04_pulso_periodico_aunque_no_haya_cambios():
    d = Difusor(instancia="abc")
    d.publicar(ent(a=1), T0)
    n = 0

    def pulso():
        nonlocal n
        n += 1
        return {"n": n}

    flujo = d.flujo("abc:1", pulso_s=0.05, pulso=pulso)
    await anext(flujo)  # retry
    eventos_ = [leer(await asyncio.wait_for(anext(flujo), 1)) for _ in range(3)]
    assert [(e[1], e[2]["n"]) for e in eventos_] == [("pulso", 1), ("pulso", 2), ("pulso", 3)]
    await flujo.aclose()


async def test_un_cliente_que_no_lee_se_desconecta_y_al_volver_recibe_la_foto(monkeypatch):
    monkeypatch.setattr("lora_beacon.api.difusion.COLA_POR_CLIENTE", 2)
    d = Difusor(instancia="abc", historial=2)
    d.publicar(ent(a=0), T0)
    flujo = d.flujo("abc:1", pulso_s=60, pulso=lambda: {})
    await _primeros(flujo, 2)  # retry y pulso
    for i in range(1, 6):
        d.publicar(ent(a=i), T0)  # la cola de 2 se desborda
    assert d.clientes == 0
    assert [leer(await anext(flujo))[0] for _ in range(2)] == ["abc:2", "abc:3"]
    with pytest.raises(StopAsyncIteration):
        await anext(flujo)  # termina: el navegador se reconecta con Last-Event-ID abc:3
    assert d.pendientes("abc:3") is None  # el historial (5, 6) ya no cubre el 4: recibirá la foto


# --- SIS-INT-03: enlace gateway–servidor, con el procesador y el simulador -------------------


class Publicador:
    """Lo que main.py conecta: cada foto del procesador se publica con la salud del enlace."""

    def __init__(self, sim: Simulador) -> None:
        self.monitor = MonitorEnlace("simulador", lambda: sim.conectada)
        self.difusor = Difusor(instancia="abc")
        self.ser = Serializador(PARAMS)

    def __call__(self, foto) -> None:
        self.difusor.publicar(self.ser.entidades(foto, self.monitor.actualizar(foto.ahora)), foto.ahora)


async def _demo(bd):
    sim = Simulador(PARAMS, T_FOTO)
    await sim.sembrar(bd)
    reloj = Reloj(T_FOTO)
    pr = Procesador(bd, P, reloj, periodo_evaluacion_s=PARAMS.servidor.periodo_evaluacion_s)
    await pr.iniciar()
    await pr.procesar(sim.eventos_hasta(T_FOTO))
    pub = Publicador(sim)
    pr.observadores.append(pub)
    pr.evaluar()
    return sim, pr, reloj, pub


async def _avanzar(sim, pr, reloj, segundos):
    """Lo que hace el bucle del procesador: cada periodo, los paquetes que llegaron o, si no llegó
    ninguno, una evaluación (sin esperas: el reloj es falso)."""
    periodo = PARAMS.servidor.periodo_evaluacion_s
    for _ in range(int(segundos / periodo)):
        reloj.avanzar(periodo)
        lote = sim.eventos_hasta(reloj())
        if lote:
            await pr.procesar(lote)
        else:
            pr.evaluar()


async def test_sis_int_03_sin_enlace_se_publica_dentro_de_5_s_y_al_reanudar_no_falta_ningun_evento(bd):
    sim, pr, reloj, pub = await _demo(bd)
    d = pub.difusor
    assert d.foto()["entidades"]["salud"]["conectado"] is True
    await _avanzar(sim, pr, reloj, 10)
    guardados_antes = len(await eventos.listar(bd.lector))
    seq_cliente = d.seq  # un cliente que se desconecta aquí

    corte = reloj()
    sim.cortar_gateway()
    await _avanzar(sim, pr, reloj, PARAMS.servidor.periodo_evaluacion_s)
    salud = d.foto()["entidades"]["salud"]
    assert salud["conectado"] is False
    plazo = (reloj() - corte).total_seconds()
    assert plazo <= 5  # SIS-INT-03: dentro de 5 s (aquí, en la evaluación siguiente: 1 s)
    sin_enlace = [m for m in d._historial if m.datos["upsert"].get("salud", {}).get("conectado") is False]
    assert len(sin_enlace) == 1

    await _avanzar(sim, pr, reloj, 30)  # sin enlace: no llega nada
    assert len(await eventos.listar(bd.lector)) == guardados_antes  # lo almacenado sigue intacto
    sim.reconectar_gateway()
    await _avanzar(sim, pr, reloj, 30)
    assert d.foto()["entidades"]["salud"]["conectado"] is True
    assert pr.ultimo_paquete is not None and pr.ultimo_paquete > reloj() - timedelta(seconds=30)
    assert len(await eventos.listar(bd.lector)) > guardados_antes  # la ingesta se reanudó

    # El cliente que se desconectó antes del corte recibe, al volver, todos los mensajes, sin huecos.
    pendientes = d.pendientes(f"abc:{seq_cliente}")
    assert [m.seq for m in pendientes] == list(range(seq_cliente + 1, d.seq + 1))
    conectado = [m.datos["upsert"]["salud"]["conectado"] for m in pendientes if "salud" in m.datos["upsert"]]
    assert conectado == [False, True]


async def test_sis_int_03_sin_fuente_el_enlace_queda_sin_fuente():
    m = MonitorEnlace(None, lambda: True)
    assert m.actualizar(T0) == {"tipo": "salud", "fuente": None, "conectado": False, "desde": "2026-11-30T11:20:00.000-03:00"}


async def test_la_foto_no_cambia_solo_por_el_paso_del_tiempo(bd):
    """Las entidades llevan horas, no edades: sin paquetes ni transiciones, no hay mensajes."""
    sim, pr, reloj, pub = await _demo(bd)
    sim.cortar_gateway()
    await _avanzar(sim, pr, reloj, 1)
    seq = pub.difusor.seq
    for _ in range(20):  # 20 s sin paquetes y sin cruzar ningún umbral
        reloj.avanzar(1)
        pr.evaluar()
    assert pub.difusor.seq == seq


def test_c023_el_tope_desaloja_la_secundaria_mas_antigua_y_la_principal_al_final(monkeypatch):
    from lora_beacon.api import difusion as dif

    monkeypatch.setattr(dif, "MAX_SUSCRIPCIONES", 3)
    d = dif.Difusor()
    p1 = d.suscribir("principal")
    s1 = d.suscribir("secundaria")
    s2 = d.suscribir("secundaria")
    d.suscribir("principal")  # tope: sale la secundaria más antigua, no la Pantalla 1
    assert s1.desbordada and not p1.desbordada and not s2.desbordada
    d.suscribir("principal")
    assert s2.desbordada and not p1.desbordada
    d.suscribir("principal")  # sin secundarias: sale la principal más antigua
    assert p1.desbordada
    assert d.clientes == 3
