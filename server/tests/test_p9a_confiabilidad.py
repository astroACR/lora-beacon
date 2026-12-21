"""P9a: confiabilidad del procesador (C-001, C-005, C-006, C-007, C-056; D104, D111, D112).

Criterio de aceptación en docs/plan-prototipo-ci.md, sección 8, P9a.
"""

from __future__ import annotations

import asyncio
import sqlite3
import threading
from datetime import timedelta

import pytest
from conftest import T0
from fastapi.testclient import TestClient
from test_procesador import MAYDAY_A, ROJAS, SOTO, Reloj, ev, preparar

from lora_beacon import config
from lora_beacon.api.entidades import Serializador
from lora_beacon.db import alarmas, eventos
from lora_beacon.db.modelos import TipoEvento
from lora_beacon.engine.motor import ParamsMotor
from lora_beacon.ingest import _lorabeacon_pb2 as pb
from lora_beacon.ingest import procesador as modulo_procesador
from lora_beacon.ingest import puerto_privado
from lora_beacon.ingest.procesador import Procesador
from lora_beacon.ingest.puerto_privado import Modo
from lora_beacon.ingest.serial_meshtastic import AdaptadorMeshtastic
from lora_beacon.main import crear_app

pytestmark = pytest.mark.anyio

P = ParamsMotor.desde(config.cargar())


@pytest.fixture
def reloj() -> Reloj:
    return Reloj(T0 + timedelta(minutes=1))


async def nuevo(bd, reloj, *, periodo: float = 1.0, **kw) -> Procesador:
    pr = Procesador(bd, P, reloj, periodo_evaluacion_s=periodo, **kw)
    await pr.iniciar()
    return pr


def fallar_guardado(monkeypatch, veces: int) -> list[int]:
    """Las próximas `veces` llamadas a eventos.guardar_lote fallan como un SQLite bloqueado."""
    original = eventos.guardar_lote
    llamadas = [0]

    async def guardar_lote(tx, filas):
        llamadas[0] += 1
        if llamadas[0] <= veces:
            raise sqlite3.OperationalError("database is locked")
        return await original(tx, filas)

    monkeypatch.setattr(eventos, "guardar_lote", guardar_lote)
    return llamadas


async def esperar(condicion, *, segundos: float = 5.0) -> None:
    limite = asyncio.get_running_loop().time() + segundos
    while not condicion():
        if asyncio.get_running_loop().time() > limite:
            raise AssertionError("no se cumplió a tiempo")
        await asyncio.sleep(0.02)


# --- C-001: un error de la BD no detiene el procesador ni pierde el mayday ---------------------


async def test_c001_operational_error_deja_el_mayday_pendiente_y_luego_lo_guarda(bd, reloj, monkeypatch):
    await preparar(bd)
    pr = await nuevo(bd, reloj)
    fallar_guardado(monkeypatch, veces=2)  # el lote y su reintento uno por uno

    await pr.procesar([ev(ROJAS, "mayday", reloj(), mayday_id=MAYDAY_A)])  # no lanza
    assert pr.estado_salud()["pendientes"] == 1
    assert pr.errores >= 1 and "database is locked" in (pr.ultimo_error or "")
    assert await alarmas.abiertas(bd.lector) == []

    await pr.procesar([])  # vuelta siguiente: la BD ya responde
    assert pr.estado_salud()["pendientes"] == 0
    (a,) = await alarmas.abiertas(bd.lector)
    assert (a.node_id, a.mayday_id) == (ROJAS, MAYDAY_A)


async def test_c001_evento_que_siempre_falla_se_descarta_sin_frenar_a_los_demas(bd, reloj, monkeypatch):
    await preparar(bd)
    pr = await nuevo(bd, reloj)
    monkeypatch.setattr(modulo_procesador, "REINTENTOS_MAXIMOS", 2)
    original = eventos.guardar_lote

    async def guardar_lote(tx, filas):
        if any(f.node_id == SOTO for f in filas):
            raise RuntimeError("error de programa con este evento")
        return await original(tx, filas)

    monkeypatch.setattr(eventos, "guardar_lote", guardar_lote)
    malo = ev(SOTO, "latido", reloj(), modo=Modo.WEARABLE)
    await pr.procesar([malo, ev(ROJAS, "mayday", reloj(), mayday_id=MAYDAY_A)])
    assert len(await alarmas.abiertas(bd.lector)) == 1  # el mayday no espera al evento malo
    await pr.procesar([])
    assert pr.estado_salud()["pendientes"] == 0 and pr.descartados_bd == 1


async def test_c001_d104_bucle_sigue_y_la_salud_lo_muestra(bd, reloj, monkeypatch):
    await preparar(bd)
    pr = await nuevo(bd, reloj, periodo=0.05)
    cola: asyncio.Queue = asyncio.Queue()
    assert pr.estado_salud()["activo"] is False  # sin tarea corriendo
    tarea = asyncio.create_task(pr.ejecutar_supervisado(cola))
    try:
        await esperar(lambda: pr.estado_salud()["activo"])
        llamadas = fallar_guardado(monkeypatch, veces=6)
        cola.put_nowait(ev(ROJAS, "mayday", reloj(), mayday_id=MAYDAY_A))
        await esperar(lambda: pr.estado_salud()["pendientes"] > 0)
        assert pr.estado_salud()["activo"] is False  # contabilidad detenida mientras falla
        await esperar(lambda: llamadas[0] > 6 and pr.estado_salud()["activo"])  # se recupera solo
        assert len(await alarmas.abiertas(bd.lector)) == 1
        assert not tarea.done()
    finally:
        tarea.cancel()
        with pytest.raises(asyncio.CancelledError):
            await tarea
    assert pr.estado_salud()["activo"] is False


async def test_d104_el_supervisor_reinicia_el_bucle(bd, reloj):
    pr = await nuevo(bd, reloj, periodo=0.05)
    original = pr.ejecutar
    veces = [0]

    async def ejecutar(cola):
        veces[0] += 1
        if veces[0] == 1:
            raise RuntimeError("falla inesperada")
        await original(cola)

    pr.ejecutar = ejecutar  # type: ignore[method-assign]
    tarea = asyncio.create_task(pr.ejecutar_supervisado(asyncio.Queue()))
    try:
        await esperar(lambda: pr.estado_salud()["activo"])
        assert pr.reinicios == 1
    finally:
        tarea.cancel()
        with pytest.raises(asyncio.CancelledError):
            await tarea


# --- C-007: la foto se lee en una instantánea y tolera un bombero faltante ---------------------


async def test_c007_leer_ve_una_sola_instantanea(bd):
    async with bd.leer() as c:
        antes = (await (await c.execute("SELECT count(*) FROM bombero")).fetchone())[0]
        async with bd.escribir() as tx:
            await tx.execute("INSERT INTO bombero (nombre) VALUES ('Ficticio')")
        despues = (await (await c.execute("SELECT count(*) FROM bombero")).fetchone())[0]
    assert antes == despues
    fuera = (await (await bd.lector.execute("SELECT count(*) FROM bombero")).fetchone())[0]
    assert fuera == antes + 1


async def test_c007_componer_omite_una_asignacion_sin_su_bombero(bd, reloj):
    ids = await preparar(bd)
    pr = await nuevo(bd, reloj)
    del pr._bomberos[ids["LB-01"]]  # lo que dejaba una lectura a medias
    foto = pr.evaluar()  # antes: KeyError dentro del procesador
    assert [b.nombre for b in foto.bomberos] == ["J. Soto"]


# --- C-056: el lote se guarda en el orden de llegada -------------------------------------------


async def test_c056_conserva_el_orden_de_recepcion(bd, reloj):
    await preparar(bd)
    pr = await nuevo(bd, reloj)
    await pr.procesar([ev(SOTO, "latido", reloj(), modo=Modo.WEARABLE), ev(ROJAS, "mayday", reloj(), mayday_id=MAYDAY_A)])
    assert [e.tipo for e in await eventos.listar(bd.lector)] == [TipoEvento.LATIDO, TipoEvento.MAYDAY]


# --- C-005 / D111: confirmación ante cada copia de un mayday abierto ----------------------------


async def test_d111_confirma_cada_copia_abierta_y_no_la_cerrada(bd, reloj):
    await preparar(bd)
    confirmados: list[int] = []
    pr = await nuevo(bd, reloj, al_confirmar_mayday=confirmados.append)
    for n in range(3):
        await pr.procesar([ev(ROJAS, "mayday", reloj(), mayday_id=MAYDAY_A, n_envio=n)])
    assert confirmados == [MAYDAY_A] * 3
    await pr.procesar([ev(ROJAS, "latido", reloj(), modo=Modo.WEARABLE, mayday_id=MAYDAY_A)])
    assert len(confirmados) == 3  # un latido que solo repite el mayday activo no reconfirma

    (a,) = await alarmas.abiertas(bd.lector)
    async with bd.escribir() as tx:
        await alarmas.cerrar(tx, a.id, confirmado_por="visual", ts=reloj(), perfil="ci")
    await pr.procesar([ev(ROJAS, "mayday", reloj(), mayday_id=MAYDAY_A, n_envio=3)])
    assert len(confirmados) == 3


class InterfazFalsa:
    def __init__(self) -> None:
        self.isConnected = threading.Event()
        self.isConnected.set()
        self.enviados: list[bytes] = []

    def sendData(self, payload, portNum, wantAck):  # noqa: N802 (API de meshtastic)
        self.enviados.append(payload)


async def test_d111_adaptador_encola_con_gateway_caido_y_envia_al_volver():
    adaptador = AdaptadorMeshtastic(reloj=lambda: T0, fabrica=lambda: None)
    adaptador.enviar_confirmacion_mayday(MAYDAY_A)
    adaptador.enviar_confirmacion_mayday(MAYDAY_A)  # no se duplica en la cola
    assert adaptador.confirmaciones_pendientes == (MAYDAY_A,)

    interfaz = InterfazFalsa()
    adaptador._interfaz, adaptador._conectada = interfaz, True
    adaptador._enviar_confirmaciones_pendientes()
    await esperar(lambda: len(interfaz.enviados) == 1)
    assert adaptador.confirmaciones_pendientes == ()
    p = pb.Paquete.FromString(interfaz.enviados[0])
    assert p.WhichOneof("cuerpo") == "confirmacion" and p.confirmacion.mayday_id == MAYDAY_A


# --- C-006 / D112: mayday dañado → notificación con el bombero, sin alarma ----------------------


def payload_mayday_sin_id() -> bytes:
    p = pb.Paquete(formato=2, ts_tx=1_797_357_600)
    p.mayday.mayday_id = 0
    p.mayday.SetInParent()
    return p.SerializeToString()


async def test_d112_adaptador_avisa_mayday_danado_y_cuenta_el_descarte():
    avisos: list[int] = []
    adaptador = AdaptadorMeshtastic(reloj=lambda: T0, fabrica=lambda: None)
    adaptador.al_mayday_danado = lambda node_id, ts: avisos.append(node_id)
    cola: asyncio.Queue = asyncio.Queue()
    truncado = payload_mayday_sin_id()[:-1] + b"\x1a\x10\x0d"  # cuerpo mayday cortado a la mitad
    for crudo in (payload_mayday_sin_id(), truncado, b"\x08\x02\xff"):
        adaptador._despachar_paquete({"from": ROJAS, "decoded": {"portnum": 300, "payload": crudo}}, cola)
    assert avisos == [ROJAS, ROJAS]  # el tercero no es un mayday: solo se cuenta
    assert adaptador.paquetes_descartados == 3 and cola.empty()


async def test_d112_notificacion_con_nombre_y_sin_alarma(bd, reloj):
    await preparar(bd)
    pr = await nuevo(bd, reloj)
    pr.registrar_mayday_danado(ROJAS, reloj())
    foto = pr.evaluar()
    (m,) = foto.maydays_danados
    assert (m.node_id, m.dispositivo_id, m.nombre) == (ROJAS, "LB-01", "P. Rojas")
    assert foto.alarmas == ()
    ent = Serializador(config.cargar()).entidades(foto, {"tipo": "salud"})
    assert ent[f"mayday_danado:{ROJAS}"]["nombre"] == "P. Rojas"
    assert pr.descartar_mayday_danado(ROJAS) and pr.evaluar().maydays_danados == ()


def test_d104_d112_api_salud_y_descartar(tmp_path):
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=tmp_path / "p9a.db")) as c:
        r = c.post("/api/incidentes", json={"nombre": "Ejercicio", "modo_sombra": True, "t_zona_min": 180},
                   headers={"X-Perfil": "ci"})
        assert r.status_code == 201, r.text
        salud = c.get("/api/salud").json()
        assert set(salud["procesador"]) >= {"activo", "pendientes", "errores", "reinicios", "descartados_bd"}
        assert salud["paquetes_descartados"] == 0
        r = c.post(f"/api/maydays-danados/{ROJAS}/descartar", headers={"X-Perfil": "ci"})
        assert r.status_code == 404
        procesador = c.app.state.procesador
        procesador.registrar_mayday_danado(ROJAS, T0)
        procesador.evaluar()
        assert f"mayday_danado:{ROJAS}" in c.get("/api/estado").json()["entidades"]
        r = c.post(f"/api/maydays-danados/{ROJAS}/descartar", headers={"X-Perfil": "ci"})
        assert r.status_code == 200, r.text
        assert f"mayday_danado:{ROJAS}" not in c.get("/api/estado").json()["entidades"]
        assert any(e["tipo"] == "mayday_danado_descartado" for e in c.get("/api/bitacora").json())
