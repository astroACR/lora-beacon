"""Simulador: escenario de la maqueta, tiempos de la tabla 4.1 e inyecciones (A18). Sin sleep: el
simulador entrega los paquetes hasta una hora dada y el reloj del procesador es falso."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import timedelta

import pytest
from conftest import T0
from test_procesador import Reloj

from lora_beacon import config
from lora_beacon.db import bitacora, cuadrillas
from lora_beacon.db.modelos import TipoEvento
from lora_beacon.engine.motor import Estado, EstadoAlarma, ParamsMotor
from lora_beacon.geo.distancia import distancia_m
from lora_beacon.ingest import escenario_maqueta as esc
from lora_beacon.ingest.procesador import Procesador
from lora_beacon.ingest.puerto_privado import EstadoLocal, Modo
from lora_beacon.ingest.simulador import T_USB_GW_S, Simulador

pytestmark = pytest.mark.anyio

PARAMS = config.cargar()
P = ParamsMotor.desde(PARAMS)
E = PARAMS.estados
T_FOTO = T0 + timedelta(seconds=esc.TRANSCURRIDO_S)  # 14:32 de la maqueta


async def demo(bd, **kw):
    sim = Simulador(PARAMS, T_FOTO, **kw)
    inc = await sim.sembrar(bd)
    reloj = Reloj(T_FOTO)
    pr = Procesador(bd, P, reloj, periodo_evaluacion_s=PARAMS.servidor.periodo_evaluacion_s)
    await pr.iniciar()
    await pr.procesar(sim.eventos_hasta(T_FOTO))
    pr.observadores.append(sim.sincronizar_foto)
    return sim, pr, reloj, inc


async def avanzar(sim, pr, reloj, segundos: float):
    reloj.avanzar(segundos)
    return await pr.procesar(sim.eventos_hasta(reloj()))


def estados(foto) -> dict[str, Estado]:
    return {b.dispositivo_id: b.calculado.estado for b in foto.bomberos}


# --- El escenario -------------------------------------------------------------------------------


def test_escenario_20_bomberos_2_repetidores_y_el_gateway():
    assert len(esc.BOMBEROS) == PARAMS.incidente.n_bomberos == 20
    assert Counter(i.tipo for i in esc.INFRAESTRUCTURA) == {"repetidor": 2, "gateway": 1}
    assert Counter(b.cuadrilla for b in esc.BOMBEROS) == {"C1": 4, "C2": 4, "C3": 4, "C4": 3, None: 5}
    assert sum(1 for c in esc.CUADRILLAS if c.desplegada_s is not None) == 2
    assert sum(1 for c in esc.CUADRILLAS if c.desplegada_s is None) == 2
    nombres = [b.nombre for b in esc.BOMBEROS]
    assert len(set(nombres)) == 20
    ids = [esc.node_id_de(b.etiqueta) for b in (*esc.BOMBEROS, esc.TARDIO, *esc.INFRAESTRUCTURA)]
    assert len(set(ids)) == len(ids) and esc.NO_IDENTIFICADO_NODE_ID not in ids


async def test_reproduce_la_foto_de_la_maqueta(bd):
    sim, pr, reloj, inc = await demo(bd)
    foto = pr.foto
    assert foto.incidente is not None and foto.incidente.id == inc
    assert foto.incidente.modo_sombra
    assert T_FOTO - foto.incidente.inicio == timedelta(hours=3, minutes=12)

    esperado = {b.etiqueta: Estado.OK for b in esc.BOMBEROS}
    esperado.update({"LB-04": Estado.BATERIA_BAJA, "LB-06": Estado.MAYDAY, "LB-11": Estado.INMOVIL,
                     "LB-12": Estado.SIN_REPORTE})
    assert estados(foto) == esperado

    (v,) = foto.alarmas
    assert (v.nombre, v.cuadrilla, v.estado) == ("J. Soto", "C2", EstadoAlarma.ACTIVA)
    assert T_FOTO - v.alarma.ts_inicio == timedelta(seconds=esc.MAYDAY[1])
    assert v.posicion is not None

    # Edad del último contacto: a lo más la del último latido de la maqueta (otros paquetes la renuevan).
    hace = {b.etiqueta: b.latido_hace_s for b in esc.BOMBEROS}
    for b in foto.bomberos:
        assert b.calculado.edad_contacto_s <= hace[b.dispositivo_id]
    assert next(b for b in foto.bomberos if b.dispositivo_id == "LB-12").calculado.edad_contacto_s == 240

    # Cuadrillas en el orden de la maqueta (D57), con el líder primero (SW-UI-06) y los 5 del PM al
    # final, sin cuadrilla.
    orden = [(b.cuadrilla, b.dispositivo_id, b.lider) for b in foto.bomberos]
    assert orden[0] == ("C1", "LB-01", True)
    assert [o[1] for o in orden if o[2]] == ["LB-01", "LB-06", "LB-10", "LB-15"]
    assert [o[:2] for o in orden[-5:]] == [
        (None, "LB-05"),
        (None, "LB-14"),
        (None, "LB-18"),
        (None, "LB-19"),
        (None, "LB-20"),
    ]

    # Despliegues iniciales del demo: 2 desplegadas (C2 y C3), 2 replegadas en PM (C1 y C4).
    # C3 lleva 3 h 05 y pasó T_zona (3 h): "Rotar" en la cuadrilla y alerta en cada integrante.
    assert [c.cuadrilla.nombre for c in foto.cuadrillas] == ["C1", "C2", "C3", "C4"]
    for c, cs in zip(foto.cuadrillas, esc.CUADRILLAS, strict=True):
        if cs.desplegada_s is None:
            assert c.desplegada_desde is None
        else:
            assert c.desplegada_desde is not None
            assert T_FOTO - c.desplegada_desde == timedelta(seconds=cs.desplegada_s)
        assert c.alerta_t_zona == (cs.codigo == "C3")
    desplegadas_cod = {c.codigo for c in esc.CUADRILLAS if c.desplegada_s is not None}
    for b in foto.bomberos:
        if b.cuadrilla not in desplegadas_cod:
            assert b.desplegado_desde is None and not b.alerta_t_zona
        else:
            assert b.desplegado_desde is not None
            assert b.alerta_t_zona == (b.cuadrilla == "C3")

    infra = {n.dispositivo_id: n for n in foto.infraestructura}
    assert set(infra) == {"GW-01", "REP-01", "REP-02"}
    assert infra["REP-01"].calculado.alimentacion_externa
    assert infra["REP-02"].nodo.bat_pct == 84
    assert infra["GW-01"].nodo.modo is Modo.GATEWAY
    assert foto.sin_enlazar == () and foto.no_identificados == ()

    # Las acciones del escenario quedan en la bitácora con perfil, como las de un operador.
    assert {e.perfil for e in await bitacora.listar(bd.lector, inc)} == {"ci"}


def test_determinista_con_la_misma_semilla():
    a = Simulador(PARAMS, T_FOTO).eventos_hasta(T_FOTO + timedelta(minutes=5))
    b = Simulador(PARAMS, T_FOTO).eventos_hasta(T_FOTO + timedelta(minutes=5))
    c = Simulador(PARAMS, T_FOTO, semilla=2).eventos_hasta(T_FOTO + timedelta(minutes=5))
    assert a == b
    assert a != c


def test_tiempos_de_la_tabla_4_1():
    eventos = Simulador(PARAMS, T_FOTO).eventos_hasta(T_FOTO + timedelta(minutes=30))
    por_nodo: dict[tuple[int, str], list] = defaultdict(list)
    for e in eventos:
        por_nodo[(e.node_id, e.tipo.value)].append(e.ts_rx)
    assert [e.ts_rx for e in eventos] == sorted(e.ts_rx for e in eventos)
    silencioso = esc.node_id_de(esc.SIN_REPORTE)
    for (nodo, tipo), horas in por_nodo.items():
        pasos = [(b - a).total_seconds() for a, b in zip(horas, horas[1:])]
        if tipo == "latido" and nodo != silencioso and nodo != esc.node_id_de("GW-01"):
            assert set(pasos) == {E.t_latido_s}
        elif tipo == "pos":
            # SIS-UBI-01: nunca antes de T_mín; quieto, cada T_reposo (redondeado al chequeo siguiente).
            assert all(E.t_min_s <= p <= E.t_reposo_s + E.t_min_s for p in pasos)
        elif tipo == "telemetria":
            # D123: sin T_tel; solo el gateway entrega métricas locales por USB.
            assert nodo == esc.node_id_de("GW-01") and set(pasos) == {T_USB_GW_S}
    assert not [e for e in eventos if e.node_id == silencioso and e.ts_rx > T_FOTO - timedelta(seconds=239)]


def test_el_inmovil_informa_su_estado_local_y_no_se_mueve():
    eventos = Simulador(PARAMS, T_FOTO).eventos_hasta(T_FOTO)
    nodo = esc.node_id_de(esc.INMOVIL[0])
    latidos = [e for e in eventos if e.node_id == nodo and e.tipo is TipoEvento.LATIDO]
    assert latidos[-1].estado_local is EstadoLocal.INMOVIL
    aviso = next(e for e in eventos if e.node_id == nodo and e.tipo is TipoEvento.INMOVIL)
    assert T_FOTO - aviso.ts_rx == timedelta(seconds=esc.INMOVIL[1])
    posiciones = {(e.lat, e.lon) for e in eventos if e.node_id == nodo and e.tipo is TipoEvento.POS and e.ts_rx > aviso.ts_rx}
    assert len(posiciones) <= 1


def test_mayday_directo_y_de_respaldo_con_el_mismo_id():
    eventos = Simulador(PARAMS, T_FOTO).eventos_hasta(T_FOTO)
    nodo = esc.node_id_de(esc.MAYDAY[0])
    maydays = [e for e in eventos if e.node_id == nodo and e.tipo is TipoEvento.MAYDAY]
    assert len(maydays) == 2 and maydays[0].mayday_id == maydays[1].mayday_id
    assert maydays[1].hops == maydays[0].hops + 1  # difusión de respaldo (D28)
    latidos = [e for e in eventos if e.node_id == nodo and e.tipo is TipoEvento.LATIDO and e.ts_rx > maydays[0].ts_rx]
    assert latidos and all(e.mayday_id == maydays[0].mayday_id for e in latidos)  # D51


# --- Inyecciones -------------------------------------------------------------------------------


async def test_inyeccion_mayday_y_cancelacion(bd):
    sim, pr, reloj, _ = await demo(bd)
    mayday_id = sim.mayday("LB-02")
    foto = await avanzar(sim, pr, reloj, 1)
    assert estados(foto)["LB-02"] is Estado.MAYDAY
    assert len(foto.alarmas) == 2
    await avanzar(sim, pr, reloj, 10)
    assert sim.cancelar("LB-02") == mayday_id
    foto = await avanzar(sim, pr, reloj, 2)
    assert estados(foto)["LB-02"] is Estado.CANCELADO_BOMBERO
    assert {v.nombre: v.estado for v in foto.alarmas}["M. Díaz"] is EstadoAlarma.CANCELADA
    with pytest.raises(ValueError):
        sim.cancelar("LB-02")


async def test_inyeccion_inmovil_y_fin_e4(bd):
    sim, pr, reloj, _ = await demo(bd)
    sim.inmovil("LB-03")
    foto = await avanzar(sim, pr, reloj, 1)
    assert estados(foto)["LB-03"] is Estado.INMOVIL
    sim.mover("LB-03")
    foto = await avanzar(sim, pr, reloj, E.t_latido_s)  # el próximo latido informa "en movimiento"
    assert estados(foto)["LB-03"] is Estado.OK


async def test_inyeccion_apagado_termico_y_encendido_d126(bd):
    sim, pr, reloj, _ = await demo(bd)
    sim.apagado_termico("LB-08")
    foto = await avanzar(sim, pr, reloj, 1)
    assert estados(foto)["LB-08"] is Estado.APAGADO_TERMICO
    sim.encender("LB-08")
    foto = await avanzar(sim, pr, reloj, E.t_latido_s)  # el primer latido tras encender termina el aviso
    assert estados(foto)["LB-08"] is Estado.OK


async def test_inyeccion_nodo_tardio_sin_enlazar_con_bateria_baja(bd):
    sim, pr, reloj, _ = await demo(bd)
    assert sim.nodo_tardio() == "LB-21"
    foto = await avanzar(sim, pr, reloj, E.t_latido_s)  # la batería llega en el latido (D99)
    (n,) = foto.sin_enlazar
    assert (n.dispositivo_id, n.calculado.estado) == ("LB-21", Estado.BATERIA_BAJA)  # SIS-CON-07, SW-ASG-05


async def test_inyeccion_nodo_no_identificado_con_mayday_d47(bd):
    sim, pr, reloj, _ = await demo(bd)
    sim.nodo_no_identificado()
    sim.mayday_no_identificado()
    foto = await avanzar(sim, pr, reloj, 2)
    (n,) = foto.no_identificados
    assert (n.node_id, n.calculado.estado) == (esc.NO_IDENTIFICADO_NODE_ID, Estado.MAYDAY)
    assert [v.nombre for v in foto.alarmas if v.alarma.node_id == esc.NO_IDENTIFICADO_NODE_ID] == [None]


async def test_inyeccion_cancelacion_antes_que_su_mayday_d50(bd):
    sim, pr, reloj, _ = await demo(bd)
    sim.cancelacion_antes_que_mayday("LB-05")
    foto = await avanzar(sim, pr, reloj, 1)
    assert estados(foto)["LB-05"] is Estado.CANCELADO_BOMBERO
    foto = await avanzar(sim, pr, reloj, 10)  # llega la copia atrasada del mayday
    assert estados(foto)["LB-05"] is Estado.CANCELADO_BOMBERO
    assert [v.estado for v in foto.alarmas if v.nombre == "A. Pérez"] == [EstadoAlarma.CANCELADA]


async def test_corte_del_gateway_sis_int_03(bd):
    sim, pr, reloj, _ = await demo(bd)
    sim.cortar_gateway()
    assert not sim.conectada
    reloj.avanzar(P.umbral_sin_reporte_s)
    assert sim.eventos_hasta(reloj()) == []
    foto = pr.evaluar()
    assert all(Estado.SIN_REPORTE in b.calculado.condiciones for b in foto.bomberos)
    sim.reconectar_gateway()
    foto = await avanzar(sim, pr, reloj, E.t_latido_s)
    assert estados(foto)["LB-01"] is Estado.OK


async def test_d48_escenario_sin_incidente(bd):
    sim, pr, reloj, inc = await demo(bd, con_incidente=False)
    assert inc is None and pr.foto.incidente is None
    (v,) = pr.foto.alarmas
    assert v.alarma.incidente_id is None and v.alarma.dispositivo_id == "LB-06"


async def test_escena_penaflor_ubica_pm_y_bomberos_en_pelvin(bd):
    sim, pr, reloj, _ = await demo(bd, escena="penaflor")
    foto = pr.foto
    assert foto.incidente is not None
    assert foto.incidente.nombre == "Forestal · Sector Pelvín, Peñaflor"
    gw = next(n for n in foto.infraestructura if n.dispositivo_id == "GW-01")
    assert gw.nodo is not None and gw.nodo.posicion is not None
    # Dentro del recuadro de Peñaflor (-70.96, -33.66, -70.82, -33.56), sector Pelvín (~-33.608, -70.920)
    assert -33.62 <= gw.nodo.posicion.lat <= -33.59
    assert -70.94 <= gw.nodo.posicion.lon <= -70.90


def test_escena_desconocida_falla():
    with pytest.raises(ValueError, match="escena"):
        Simulador(PARAMS, T_FOTO, escena="no-existe")


async def test_desplegar_mueve_hacia_incidente_y_replegar_hacia_pm(bd):
    sim, pr, reloj, _ = await demo(bd)
    gw = next(n for n in pr.foto.infraestructura if n.dispositivo_id == "GW-01")
    assert gw.nodo is not None and gw.nodo.posicion is not None
    pm_lat, pm_lon = gw.nodo.posicion.lat, gw.nodo.posicion.lon

    def pos_de(foto, etq: str) -> tuple[float, float]:
        b = next(x for x in foto.bomberos if x.dispositivo_id == etq)
        assert b.nodo is not None and b.nodo.posicion is not None
        return b.nodo.posicion.lat, b.nodo.posicion.lon

    # Al inicio: C1 (LB-01) está replegada en el PM y C2 (LB-07) está desplegada en el incidente.
    dist_c1_ini = distancia_m(pm_lat, pm_lon, *pos_de(pr.foto, "LB-01"))
    dist_c2_ini = distancia_m(pm_lat, pm_lon, *pos_de(pr.foto, "LB-07"))
    assert dist_c1_ini < 60
    assert dist_c2_ini > 250

    # El CI despliega C1 y repliega C2.
    c1_id = next(c.cuadrilla.id for c in pr.foto.cuadrillas if c.cuadrilla.nombre == "C1")
    c2_id = next(c.cuadrilla.id for c in pr.foto.cuadrillas if c.cuadrilla.nombre == "C2")
    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, c1_id, ts=reloj(), perfil="ci")
        await cuadrillas.replegar(tx, c2_id, ts=reloj(), perfil="ci")
    await pr.refrescar()

    # Durante el traslado (tras ~2 min), ambos avanzan hacia sus nuevos destinos.
    foto_mid = await avanzar(sim, pr, reloj, 120)
    dist_c1_mid = distancia_m(pm_lat, pm_lon, *pos_de(foto_mid, "LB-01"))
    dist_c2_mid = distancia_m(pm_lat, pm_lon, *pos_de(foto_mid, "LB-07"))
    assert dist_c1_mid > dist_c1_ini + 60
    assert dist_c2_mid < dist_c2_ini - 60

    # Tras 8 minutos, C1 llegó al incidente y C2 llegó al PM a descansar.
    foto_fin = await avanzar(sim, pr, reloj, 360)
    assert distancia_m(pm_lat, pm_lon, *pos_de(foto_fin, "LB-01")) > 250
    assert distancia_m(pm_lat, pm_lon, *pos_de(foto_fin, "LB-07")) < 60

    # Una vez en destino, ambos siguen realizando pequeños movimientos dinámicos (sin quedar congelados).
    pos_c1_a = pos_de(foto_fin, "LB-01")
    pos_c2_a = pos_de(foto_fin, "LB-07")
    pos_pm_a = pos_de(foto_fin, "LB-19")  # sin cuadrilla, en el PM
    foto_trabajo = await avanzar(sim, pr, reloj, 240)
    assert pos_de(foto_trabajo, "LB-01") != pos_c1_a
    assert pos_de(foto_trabajo, "LB-07") != pos_c2_a
    assert pos_de(foto_trabajo, "LB-19") != pos_pm_a
    # Siguen acotados a su zona (no se alejan del PM quienes descansan).
    assert distancia_m(pm_lat, pm_lon, *pos_de(foto_trabajo, "LB-07")) < 60
    assert distancia_m(pm_lat, pm_lon, *pos_de(foto_trabajo, "LB-19")) < 60


async def test_pm_manual_a_gateway_con_simulador_no_falla(bd):
    from lora_beacon.db import posiciones

    sim, pr, reloj, inc = await demo(bd)
    gw = next(n for n in pr.foto.infraestructura if n.dispositivo_id == "GW-01")
    assert gw.nodo is not None and gw.nodo.posicion is not None
    lat, lon = gw.nodo.posicion.lat, gw.nodo.posicion.lon

    async with bd.escribir() as tx:
        await posiciones.fijar_pm(tx, incidente_id=inc, modo="manual", lat=lat - 0.002, lon=lon + 0.002, ts=reloj(), perfil="ci")
    await pr.refrescar()
    assert pr.foto.pm_manual is not None and pr.foto.pm_manual.modo == "manual"

    # Al volver a modo="gateway" (lat=None, lon=None), sincronizar_foto no debe lanzar TypeError.
    async with bd.escribir() as tx:
        await posiciones.fijar_pm(tx, incidente_id=inc, modo="gateway", ts=reloj(), perfil="ci")
    await pr.refrescar()
    assert pr.foto.pm_manual is not None and pr.foto.pm_manual.modo == "gateway"


def test_d123_formato_2_bateria_en_el_latido_y_gateway_sin_latido_periodico():
    eventos = Simulador(PARAMS, T_FOTO).eventos_hasta(T_FOTO + timedelta(minutes=30))
    gw = esc.node_id_de("GW-01")
    latidos = [e for e in eventos if e.tipo is TipoEvento.LATIDO]
    assert latidos and all(e.bat_pct is not None for e in latidos)
    assert {e.modo for e in latidos} >= {Modo.WEARABLE, Modo.REPETIDOR}
    assert len([e for e in latidos if e.node_id == gw]) <= 1  # solo el anuncio de presencia
    assert {e.node_id for e in eventos if e.tipo is TipoEvento.TELEMETRIA} == {gw}


@pytest.mark.anyio
async def test_d123_la_demo_recibe_la_confirmacion_del_mayday(bd):
    sim, pr, reloj, _ = await demo(bd)
    pr.al_confirmar_mayday = sim.enviar_confirmacion_mayday
    sim.mayday("LB-05")
    await avanzar(sim, pr, reloj, 2)
    assert sim.confirmaciones
