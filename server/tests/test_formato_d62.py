"""Formato 1 de los mensajes propios (D60–D62) en el modelo y el simulador, y antigüedad de la
última posición del mayday por desfase medido en el reloj del nodo (D67). Sin sleep."""

from __future__ import annotations

from datetime import timedelta

import pytest
from conftest import T0
from test_motor import LAT, LON, NODO, P, ev, nodo, s
from test_simulador import E, PARAMS, T_FOTO, demo, avanzar

from lora_beacon.db import eventos
from lora_beacon.db.modelos import TipoEvento
from lora_beacon.engine.motor import Estado, calcular, hora_del_fix
from lora_beacon.ingest import escenario_maqueta as esc
from lora_beacon.ingest.modelo import ErrorEvento, EventoRadio
from lora_beacon.ingest.puerto_privado import FORMATO, PUERTO, EstadoLocal, Modo
from lora_beacon.ingest.simulador import Simulador


def test_d60_d62_puerto_y_formato():
    assert (PUERTO, FORMATO) == (300, 3)  # D125
    assert {m.value for m in Modo} == {"desconocido", "wearable", "repetidor", "gateway"}
    assert {e.value for e in EstadoLocal} == {"sin_dato", "movimiento", "quieto", "inmovil"}


# --- D67: antigüedad de la última posición del mayday ----------------------------------------

RELOJ_NODO_ADELANTADO = timedelta(minutes=7)  # el GNSS y la laptop no coinciden


def mayday(t: float, *, antiguedad_al_enviar: float | None, ts_tx: bool = True, **kw) -> EventoRadio:
    """Mayday recibido en s(t). La hora de envío y la del fix están en el reloj del nodo, desfasado."""
    envio = s(t - 1) + RELOJ_NODO_ADELANTADO
    fix = None if antiguedad_al_enviar is None else envio - timedelta(seconds=antiguedad_al_enviar)
    return ev("mayday", t, mayday_id=7, lat=kw.pop("lat", LAT), lon=LON, ts_tx=envio if ts_tx else None, ts_fix=fix, **kw)


def test_d67_la_antiguedad_no_depende_del_desfase_entre_relojes():
    e = mayday(100, antiguedad_al_enviar=20)
    assert hora_del_fix(e) == s(80)  # 100 − 20: el desfase de 7 min no aparece
    n = nodo(e)
    assert n.posicion.ts == s(80)
    assert calcular(n, [], P, s(130)).edad_posicion_s == 50


@pytest.mark.parametrize("kw", [{"antiguedad_al_enviar": None}, {"antiguedad_al_enviar": 20, "ts_tx": False}])
def test_d67_sin_alguna_hora_del_nodo_la_antiguedad_es_desconocida(kw):
    n = nodo(mayday(100, **kw))
    assert n.posicion is not None and n.posicion.ts is None
    assert calcular(n, [], P, s(130)).edad_posicion_s is None


def test_d67_un_fix_posterior_al_envio_es_inconsistente():
    assert hora_del_fix(mayday(100, antiguedad_al_enviar=-5)) is None


def test_d67_con_hora_reemplaza_una_posicion_mas_antigua_y_no_una_mas_nueva():
    pos = ev("pos", 0, lat=LAT, lon=LON)
    n = nodo(pos, mayday(100, antiguedad_al_enviar=20, lat=LAT + 0.01))  # fix en s(80) > s(0)
    assert n.posicion.lat == pytest.approx(LAT + 0.01) and n.posicion.ts == s(80)
    n = nodo(ev("pos", 90, lat=LAT, lon=LON), mayday(100, antiguedad_al_enviar=20, lat=LAT + 0.01))
    assert n.posicion.lat == pytest.approx(LAT) and n.posicion.ts == s(90)  # la de s(90) es más nueva


def test_d67_la_posicion_del_mayday_no_termina_la_inmovilidad():
    n = nodo(ev("inmovil", 0), mayday(100, antiguedad_al_enviar=1, lat=LAT + 0.01))
    assert n.inmovil_desde == s(0)


# --- Modelo: ida y vuelta por la tabla evento ------------------------------------------------


@pytest.mark.anyio
async def test_d62_campos_nuevos_ida_y_vuelta_por_la_bd(bd):
    originales = [
        mayday(100, antiguedad_al_enviar=20, n_envio=2),
        ev("inmovil", 110, seg_quieto=150, ts_ultimo_movimiento=s(-40)),
        ev("latido", 120, modo=Modo.REPETIDOR, estado_local=EstadoLocal.SIN_DATO, contador=0, bat_pct=101),
    ]
    async with bd.escribir() as tx:
        await eventos.guardar_lote(tx, [e.a_evento_nuevo(None) for e in originales])
    assert [EventoRadio.desde_evento(g) for g in await eventos.listar(bd.lector)] == originales


def test_d62_validaciones_nuevas():
    with pytest.raises(ErrorEvento, match="fix"):
        EventoRadio(node_id=NODO, tipo=TipoEvento.MAYDAY, ts_rx=T0, mayday_id=1, ts_fix=T0)
    with pytest.raises(ErrorEvento, match="negativo"):
        EventoRadio(node_id=NODO, tipo=TipoEvento.MAYDAY, ts_rx=T0, mayday_id=1, n_envio=-1)
    with pytest.raises(ErrorEvento, match="zona horaria"):
        EventoRadio(node_id=NODO, tipo=TipoEvento.INMOVIL, ts_rx=T0, ts_ultimo_movimiento=T0.replace(tzinfo=None))


# --- Simulador -------------------------------------------------------------------------------


def _eventos(minutos: float = 10):
    return Simulador(PARAMS, T_FOTO).eventos_hasta(T_FOTO + timedelta(minutes=minutos))


def test_d125_ningun_paquete_de_radio_trae_temperatura():
    evs = _eventos()
    latidos = [e for e in evs if e.tipo is TipoEvento.LATIDO and e.node_id != esc.node_id_de(esc.SIN_REPORTE)]
    # D123: el gateway solo anuncia su presencia una vez (puede quedar antes de la ventana).
    assert {e.modo for e in latidos} >= {Modo.WEARABLE, Modo.REPETIDOR}
    assert all(e.temp_c is None for e in evs)


def test_d62_latido_contador_desde_0_y_sin_dato_en_la_infraestructura():
    evs = Simulador(PARAMS, T_FOTO).eventos_hasta(T_FOTO)
    rep = [e for e in evs if e.node_id == esc.node_id_de("REP-01") and e.tipo is TipoEvento.LATIDO]
    assert rep[0].contador == 0 and [e.contador for e in rep] == list(range(len(rep)))
    assert {e.estado_local for e in rep} == {EstadoLocal.SIN_DATO}


def test_d62_mayday_con_numero_de_envio_y_hora_del_fix():
    evs = Simulador(PARAMS, T_FOTO).eventos_hasta(T_FOTO)
    maydays = [e for e in evs if e.tipo is TipoEvento.MAYDAY]
    assert maydays and all(e.n_envio == 0 and e.ts_fix is not None and e.ts_fix <= e.ts_tx for e in maydays)
    inm = next(e for e in evs if e.tipo is TipoEvento.INMOVIL)
    assert inm.seg_quieto == E.t_inmovil_s and inm.ts_ultimo_movimiento < inm.ts_rx


@pytest.mark.anyio
async def test_d126_apagado_termico_hasta_que_el_nodo_vuelve_a_encender(bd):
    sim, pr, reloj, _ = await demo(bd)
    sim.apagado_termico("LB-02")
    foto = await avanzar(sim, pr, reloj, 1)
    assert next(b for b in foto.bomberos if b.dispositivo_id == "LB-02").calculado.estado is Estado.APAGADO_TERMICO
    foto = await avanzar(sim, pr, reloj, 3 * E.t_latido_s)  # apagado: no transmite, sigue el aviso
    assert next(b for b in foto.bomberos if b.dispositivo_id == "LB-02").calculado.estado is Estado.APAGADO_TERMICO
    sim.encender("LB-02")
    foto = await avanzar(sim, pr, reloj, E.t_latido_s)
    assert next(b for b in foto.bomberos if b.dispositivo_id == "LB-02").calculado.estado is Estado.OK
