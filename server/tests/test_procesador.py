"""Procesador: cola → tabla evento → alarmas (D50) → motor → foto. Reloj inyectado, sin sleep.

Transiciones de punta a punta de SIS-CON-01, 02, 03, 06, 07, 10 y 11, más D47, D48, D50 y D51.
"""

from __future__ import annotations

import asyncio
from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from conftest import T0

from lora_beacon import config
from lora_beacon.db import alarmas, cuadrillas, eventos, incidentes, personal
from lora_beacon.db.modelos import TipoEvento
from lora_beacon.engine.foto import Foto, Transicion
from lora_beacon.engine.motor import Estado, EstadoAlarma, ParamsMotor
from lora_beacon.ingest.modelo import EventoRadio
from lora_beacon.ingest.procesador import Procesador
from lora_beacon.ingest.puerto_privado import EstadoLocal, Modo

pytestmark = pytest.mark.anyio

P = ParamsMotor.desde(config.cargar())
PERIODO = config.cargar().servidor.periodo_evaluacion_s
ROJAS, SOTO, TARDIO, REP = 0x1B00_0001, 0x1B00_0006, 0x1B00_0015, 0x1B00_0101
AJENO = 0x0BAD_CAFE
LAT, LON = -33.3205, -70.6452
MAYDAY_A, MAYDAY_B = 0x0A0A_0A0A, 0x0B0B_0B0B


class Reloj:
    def __init__(self, t: datetime) -> None:
        self.t = t

    def __call__(self) -> datetime:
        return self.t

    def avanzar(self, segundos: float) -> datetime:
        self.t += timedelta(seconds=segundos)
        return self.t


class Registro:
    """Lo que el procesador avisa a P3 (aquí, a la prueba)."""

    def __init__(self) -> None:
        self.cambios: list[Transicion] = []

    def __call__(self, foto: Foto, cambios: list[Transicion]) -> None:
        self.cambios += cambios

    def de(self, clave_parcial: str) -> list[tuple[str | None, str | None]]:
        return [(c.antes, c.despues) for c in self.cambios if clave_parcial in c.clave]


def ev(node_id: int, tipo: str, t: datetime, **campos) -> EventoRadio:
    return EventoRadio(node_id=node_id, tipo=TipoEvento(tipo), ts_rx=t, **campos)


async def preparar(bd, *, con_incidente: bool = True) -> dict[str, int]:
    """Incidente con P. Rojas (LB-01) y J. Soto (LB-06) en la cuadrilla C2; LB-21 registrado y sin
    enlazar; REP-01 de infraestructura."""
    ids: dict[str, int] = {}
    async with bd.escribir() as tx:
        for etiqueta, nodo, tipo in (("LB-01", ROJAS, "wearable"), ("LB-06", SOTO, "wearable"),
                                     ("LB-21", TARDIO, "wearable"), ("REP-01", REP, "repetidor")):
            await personal.registrar_dispositivo(tx, etiqueta, tipo, T0, node_id=nodo)
        if not con_incidente:
            return ids
        ids["inc"] = await incidentes.abrir(
            tx, nombre="Forestal · Sector cerro norte", tipo="forestal", modo_sombra=True,
            t_zona_min=180, t_rastro="30m", ts=T0, perfil="ci",
        )
        for nombre, etiqueta in (("P. Rojas", "LB-01"), ("J. Soto", "LB-06")):
            ids[etiqueta] = await personal.crear_bombero(tx, nombre)
            await incidentes.asignar(tx, incidente_id=ids["inc"], bombero_id=ids[etiqueta], dispositivo_id=etiqueta,
                                     ts=T0, perfil="ci")
        ids["C2"] = await cuadrillas.crear(
            tx, incidente_id=ids["inc"], nombre="C2", miembros=[ids["LB-01"], ids["LB-06"]],
            lider_bombero_id=ids["LB-06"], tarea="Liquidación quebrada este", ts=T0, perfil="ci",
        )
    return ids


@pytest.fixture
def reloj() -> Reloj:
    return Reloj(T0 + timedelta(minutes=1))


@pytest.fixture
def registro() -> Registro:
    return Registro()


async def procesador(bd, reloj, registro=None) -> Procesador:
    pr = Procesador(bd, P, reloj, periodo_evaluacion_s=PERIODO, al_cambiar=registro)
    await pr.iniciar()
    return pr


def fila(foto: Foto, nombre: str):
    return next(b for b in foto.bomberos if b.nombre == nombre)


async def latidos(pr: Procesador, reloj: Reloj) -> Foto:
    """Un latido de cada equipo en la hora actual."""
    return await pr.procesar([ev(n, "latido", reloj(), modo=Modo.WEARABLE) for n in (ROJAS, SOTO)])


# --- SIS-DAT-03 y la foto ------------------------------------------------------------------


async def test_sis_dat_03_guarda_cada_paquete_con_sus_campos(bd, reloj):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    e = ev(SOTO, "latido", reloj(), ts_tx=reloj() - timedelta(seconds=1.25), rssi=-94, snr=3.5, hops=2,
           modo=Modo.WEARABLE, estado_local=EstadoLocal.MOVIMIENTO, contador=7, tiene_clave_gw=True)
    await pr.procesar([e])
    (g,) = await eventos.listar(bd.lector)
    assert (g.dispositivo_id, g.incidente_id, g.ts_rx, g.ts_tx, g.rssi, g.snr, g.hops) == (
        "LB-06", 1, e.ts_rx, e.ts_tx, -94, 3.5, 2)
    assert EventoRadio.desde_evento(g) == e


async def test_sw_ui_06_bomberos_agrupados_por_cuadrilla_con_el_lider_primero(bd, reloj):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    foto = await latidos(pr, reloj)
    assert [(b.nombre, b.cuadrilla, b.tarea, b.lider) for b in foto.bomberos] == [
        ("J. Soto", "C2", "Liquidación quebrada este", True),
        ("P. Rojas", "C2", "Liquidación quebrada este", False),
    ]
    assert foto.incidente is not None and foto.incidente.modo_sombra


# --- SIS-CON-01 (D42, D54) -------------------------------------------------------------------


async def test_sis_con_01_sin_reporte_aparece_en_la_evaluacion_periodica(bd, reloj, registro):
    await preparar(bd)
    pr = await procesador(bd, reloj, registro)
    t_latido = reloj()
    await latidos(pr, reloj)
    registro.cambios.clear()
    # El procesador evalúa cada `periodo_evaluacion_s` (≤ 5 s) aunque no llegue nada.
    assert PERIODO <= config.PLAZO_SIS_CON_01_S
    while reloj() < t_latido + timedelta(seconds=P.umbral_sin_reporte_s - PERIODO):
        reloj.avanzar(PERIODO)
        pr.evaluar()
    assert registro.cambios == []
    reloj.avanzar(PERIODO)
    foto = pr.evaluar()
    assert reloj() - t_latido == timedelta(seconds=P.umbral_sin_reporte_s)
    assert fila(foto, "J. Soto").calculado.estado is Estado.SIN_REPORTE
    assert registro.de("bombero:") == [("ok", "sin_reporte"), ("ok", "sin_reporte")]


async def test_sis_con_01_vuelve_a_ok_al_reportar(bd, reloj, registro):
    await preparar(bd)
    pr = await procesador(bd, reloj, registro)
    await latidos(pr, reloj)
    reloj.avanzar(600)
    assert fila(pr.evaluar(), "P. Rojas").calculado.estado is Estado.SIN_REPORTE
    foto = await pr.procesar([ev(ROJAS, "pos", reloj(), lat=LAT, lon=LON)])
    assert fila(foto, "P. Rojas").calculado.estado is Estado.OK
    assert fila(foto, "P. Rojas").calculado.edad_contacto_s == 0


async def test_d54_asignado_que_nunca_reporto_esta_sin_reporte(bd, reloj):
    await preparar(bd)
    foto = (await procesador(bd, reloj)).foto
    assert {b.calculado.estado for b in foto.bomberos} == {Estado.SIN_REPORTE}
    assert all(b.calculado.edad_contacto_s is None for b in foto.bomberos)


# --- SIS-CON-02, 09, 10 y 11 (D31, D50, D51) --------------------------------------------------


async def test_sis_con_02_mayday_con_nombre_cuadrilla_y_ultima_posicion(bd, reloj, registro):
    await preparar(bd)
    pr = await procesador(bd, reloj, registro)
    await pr.procesar([ev(SOTO, "pos", reloj(), lat=LAT, lon=LON)])
    reloj.avanzar(30)
    t_mayday = reloj()
    foto = await pr.procesar([ev(SOTO, "mayday", t_mayday, mayday_id=MAYDAY_A, lat=LAT, lon=LON)])

    (v,) = foto.alarmas
    assert (v.nombre, v.cuadrilla, v.estado) == ("J. Soto", "C2", EstadoAlarma.ACTIVA)
    assert (v.posicion.lat, v.posicion.lon) == (LAT, LON)
    assert v.alarma.ts_inicio == t_mayday
    # Visible en la misma evaluación que recibe el paquete: el plazo de 10 s (SIS-CON-02) queda para
    # la radio y la interfaz, que se miden en T2.2.
    assert foto.ahora - t_mayday == timedelta(0)
    assert fila(foto, "J. Soto").calculado.estado is Estado.MAYDAY
    assert ("ok", "mayday") in registro.de("bombero:")
    assert (None, "activa") in registro.de("alarma:")


async def test_d50_copias_del_mayday_no_duplican_la_alarma(bd, reloj):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    t = reloj()
    foto = await pr.procesar([
        ev(SOTO, "mayday", t, mayday_id=MAYDAY_A, hops=1),
        ev(SOTO, "mayday", t + timedelta(seconds=1.5), mayday_id=MAYDAY_A, hops=2),  # difusión de respaldo (D28)
        ev(SOTO, "latido", t + timedelta(seconds=60), mayday_id=MAYDAY_A),  # D51
    ])
    assert len(foto.alarmas) == 1
    assert len(await eventos.listar(bd.lector)) == 3  # las copias quedan registradas (SIS-DAT-03)


async def test_d51_latido_con_un_mayday_desconocido_crea_la_alarma(bd, reloj):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    foto = await pr.procesar([ev(SOTO, "latido", reloj(), mayday_id=MAYDAY_A)])
    assert [(v.nombre, v.alarma.mayday_id) for v in foto.alarmas] == [("J. Soto", MAYDAY_A)]
    assert fila(foto, "J. Soto").calculado.estado is Estado.MAYDAY


async def test_sis_con_09_reconocer_no_cierra_el_mayday(bd, reloj, registro):
    await preparar(bd)
    pr = await procesador(bd, reloj, registro)
    foto = await pr.procesar([ev(SOTO, "mayday", reloj(), mayday_id=MAYDAY_A)])
    async with bd.escribir() as tx:
        await alarmas.reconocer(tx, foto.alarmas[0].alarma.id, ts=reloj(), perfil="ayudante_general")
    foto = await pr.refrescar()
    assert foto.alarmas[0].estado is EstadoAlarma.RECONOCIDA
    assert foto.alarmas[0].alarma.ack_por == "ayudante_general"
    assert fila(foto, "J. Soto").calculado.estado is Estado.MAYDAY
    assert ("activa", "reconocida") in registro.de("alarma:")


async def test_sis_con_10_cancelacion_lo_deja_cancelado_por_bombero_sin_retirarlo(bd, reloj, registro):
    await preparar(bd)
    pr = await procesador(bd, reloj, registro)
    await pr.procesar([ev(SOTO, "mayday", reloj(), mayday_id=MAYDAY_A)])
    t_cancel = reloj.avanzar(20)
    foto = await pr.procesar([ev(SOTO, "cancelacion", t_cancel, mayday_id=MAYDAY_A, lat=LAT, lon=LON)])
    (v,) = foto.alarmas
    assert v.estado is EstadoAlarma.CANCELADA
    assert (v.alarma.ts_cancelacion, v.alarma.cancelado_por) == (t_cancel, SOTO)  # hora y equipo
    assert v.alarma.abierta
    assert fila(foto, "J. Soto").calculado.estado is Estado.CANCELADO_BOMBERO
    assert ("mayday", "cancelado_bombero") in registro.de("bombero:")


async def test_d50_cancelacion_que_llega_antes_que_su_mayday(bd, reloj):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    t = reloj()
    foto = await pr.procesar([ev(SOTO, "cancelacion", t, mayday_id=MAYDAY_A)])  # regla 4
    assert [v.estado for v in foto.alarmas] == [EstadoAlarma.CANCELADA]
    foto = await pr.procesar([ev(SOTO, "mayday", reloj.avanzar(5), mayday_id=MAYDAY_A)])  # copia atrasada: regla 2
    assert [v.estado for v in foto.alarmas] == [EstadoAlarma.CANCELADA]
    assert fila(foto, "J. Soto").calculado.estado is Estado.CANCELADO_BOMBERO


async def test_d50_la_cancelacion_de_un_mayday_anterior_no_cancela_el_nuevo(bd, reloj):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    await pr.procesar([ev(SOTO, "mayday", reloj(), mayday_id=MAYDAY_A),
                       ev(SOTO, "cancelacion", reloj.avanzar(20), mayday_id=MAYDAY_A)])
    await pr.procesar([ev(SOTO, "mayday", reloj.avanzar(60), mayday_id=MAYDAY_B)])
    foto = await pr.procesar([ev(SOTO, "cancelacion", reloj.avanzar(1), mayday_id=MAYDAY_A)])  # copia atrasada de A
    assert {v.alarma.mayday_id: v.estado for v in foto.alarmas} == {
        MAYDAY_A: EstadoAlarma.CANCELADA, MAYDAY_B: EstadoAlarma.ACTIVA}
    assert fila(foto, "J. Soto").calculado.estado is Estado.MAYDAY
    assert fila(foto, "J. Soto").calculado.insignias == (Estado.CANCELADO_BOMBERO,)


@pytest.mark.parametrize("previo", ["activa", "reconocida", "cancelada"])
async def test_sis_con_11_solo_emergencia_superada_lo_cierra(bd, reloj, registro, previo):
    await preparar(bd)
    pr = await procesador(bd, reloj, registro)
    foto = await pr.procesar([ev(SOTO, "mayday", reloj(), mayday_id=MAYDAY_A), ev(SOTO, "latido", reloj())])
    alarma_id = foto.alarmas[0].alarma.id
    if previo == "reconocida":
        async with bd.escribir() as tx:
            await alarmas.reconocer(tx, alarma_id, ts=reloj.avanzar(5), perfil="ci")
    elif previo == "cancelada":
        await pr.procesar([ev(SOTO, "cancelacion", reloj.avanzar(20), mayday_id=MAYDAY_A)])
    async with bd.escribir() as tx:
        await alarmas.cerrar(tx, alarma_id, confirmado_por="otro", confirmado_texto="Lo vio el jefe de C1",
                             ts=reloj.avanzar(10), perfil="operador_rf")
    foto = await pr.refrescar()
    assert foto.alarmas == ()
    assert fila(foto, "J. Soto").calculado.estado is Estado.OK  # E5: vuelve a lo que calcula el motor
    cerrada = await alarmas.obtener(bd.lector, alarma_id)
    assert (cerrada.confirmado_por, cerrada.cierre_por, cerrada.ts_cierre) == ("otro", "operador_rf", reloj())
    # Una copia atrasada del mismo mayday no lo reabre (D50, regla 2).
    foto = await pr.procesar([ev(SOTO, "mayday", reloj.avanzar(1), mayday_id=MAYDAY_A)])
    assert foto.alarmas == ()
    assert fila(foto, "J. Soto").calculado.estado is Estado.OK


# --- SIS-CON-03, 06 y 07 ------------------------------------------------------------------------


async def test_sis_con_03_inmovil_y_su_fin_por_latido_en_movimiento(bd, reloj, registro):
    await preparar(bd)
    pr = await procesador(bd, reloj, registro)
    await latidos(pr, reloj)
    foto = await pr.procesar([ev(ROJAS, "inmovil", reloj.avanzar(10))])
    assert fila(foto, "P. Rojas").calculado.estado is Estado.INMOVIL
    foto = await pr.procesar([ev(ROJAS, "latido", reloj.avanzar(50), estado_local=EstadoLocal.MOVIMIENTO)])
    assert fila(foto, "P. Rojas").calculado.estado is Estado.OK
    assert registro.de("bombero:")[-2:] == [("ok", "inmovil"), ("inmovil", "ok")]


async def test_sis_con_06_termica_y_su_fin_con_una_lectura_normal(bd, reloj, registro):
    await preparar(bd)
    pr = await procesador(bd, reloj, registro)
    await latidos(pr, reloj)
    foto = await pr.procesar([ev(SOTO, "termica", reloj.avanzar(5), temp_c=63.0)])
    assert fila(foto, "J. Soto").calculado.estado is Estado.TERMICA
    foto = await pr.procesar([ev(SOTO, "telemetria", reloj.avanzar(300), temp_c=45.0, bat_pct=70)])
    assert fila(foto, "J. Soto").calculado.estado is Estado.OK


async def test_sis_con_07_bateria_baja_antes_del_despliegue_y_durante_el_incidente(bd, reloj):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    await latidos(pr, reloj)
    foto = await pr.procesar([ev(TARDIO, "telemetria", reloj(), bat_pct=14),
                              ev(ROJAS, "telemetria", reloj(), bat_pct=16)])
    (tardio,) = foto.sin_enlazar  # SW-ASG-05: reporta y no tiene asignación
    assert (tardio.dispositivo_id, tardio.calculado.estado) == ("LB-21", Estado.BATERIA_BAJA)
    assert fila(foto, "P. Rojas").calculado.estado is Estado.BATERIA_BAJA


async def test_sis_con_08_infraestructura_con_su_modo_y_bateria(bd, reloj):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    foto = await pr.procesar([ev(REP, "latido", reloj(), modo=Modo.REPETIDOR),
                              ev(REP, "telemetria", reloj(), bat_pct=101, channel_utilization=14.2)])
    (rep,) = foto.infraestructura
    assert (rep.dispositivo_id, rep.nodo.modo, rep.calculado.alimentacion_externa) == ("REP-01", Modo.REPETIDOR, True)
    assert rep.nodo.channel_utilization == 14.2


# --- D47 y D48 --------------------------------------------------------------------------------


async def test_d47_nodo_no_identificado_y_su_mayday(bd, reloj, registro):
    await preparar(bd)
    pr = await procesador(bd, reloj, registro)
    foto = await pr.procesar([ev(AJENO, "pos", reloj(), lat=LAT, lon=LON),
                              ev(AJENO, "mayday", reloj.avanzar(2), mayday_id=MAYDAY_A)])
    (nodo,) = foto.no_identificados
    assert (nodo.node_id, nodo.calculado.estado) == (AJENO, Estado.MAYDAY)
    (v,) = foto.alarmas
    assert (v.nombre, v.alarma.dispositivo_id, v.alarma.node_id) == (None, None, AJENO)
    assert v.posicion is not None and v.posicion.lat == LAT
    assert (None, "mayday") in registro.de("nodo:")

    async with bd.escribir() as tx:
        await personal.identificar_nodo(tx, AJENO, "LB-30", tipo="wearable", ts=reloj(), perfil="ci")
    foto = await pr.refrescar()
    assert foto.no_identificados == ()
    assert foto.alarmas[0].alarma.dispositivo_id == "LB-30"
    assert [n.dispositivo_id for n in foto.sin_enlazar] == ["LB-30"]
    assert foto.sin_enlazar[0].calculado.estado is Estado.MAYDAY


async def test_d47_un_node_id_antiguo_de_un_equipo_registrado_no_es_ajeno(bd, reloj):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    await latidos(pr, reloj)
    async with bd.escribir() as tx:
        await personal.cambiar_node_id(tx, "LB-01", 0x1B00_00AA, reloj())
    foto = await pr.refrescar()
    assert foto.no_identificados == ()
    # El equipo tiene un node_id nuevo del que aún no llega nada: sin reporte (D54).
    assert fila(foto, "P. Rojas").calculado.estado is Estado.SIN_REPORTE


async def test_d48_mayday_sin_incidente_abierto(bd, reloj):
    await preparar(bd, con_incidente=False)
    pr = await procesador(bd, reloj)
    foto = await pr.procesar([ev(SOTO, "mayday", reloj(), mayday_id=MAYDAY_A, lat=LAT, lon=LON)])
    assert foto.incidente is None
    (v,) = foto.alarmas
    assert (v.alarma.incidente_id, v.alarma.dispositivo_id, v.nombre) == (None, "LB-06", None)
    assert v.posicion is not None
    assert [(n.dispositivo_id, n.calculado.estado) for n in foto.sin_enlazar] == [("LB-06", Estado.MAYDAY)]


# --- Reinicio, robustez y la cola -------------------------------------------------------------


async def test_reconstruye_el_estado_al_reiniciar(bd, reloj):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    await pr.procesar([ev(ROJAS, "pos", reloj(), lat=LAT, lon=LON), ev(ROJAS, "inmovil", reloj.avanzar(5)),
                       ev(SOTO, "telemetria", reloj.avanzar(1), bat_pct=12, temp_c=61.5),
                       ev(SOTO, "mayday", reloj.avanzar(1), mayday_id=MAYDAY_A)])
    otro = await procesador(bd, reloj)
    assert otro.nodos == pr.nodos
    assert otro.foto.bomberos == pr.evaluar().bomberos
    assert otro.foto.alarmas == pr.foto.alarmas


async def test_reconstruye_desde_el_ultimo_incidente_cerrado(bd, reloj):
    ids = await preparar(bd)
    pr = await procesador(bd, reloj)
    await latidos(pr, reloj)
    async with bd.escribir() as tx:
        await incidentes.cerrar(tx, ids["inc"], ts=reloj.avanzar(60), perfil="ci")
    await pr.procesar([ev(TARDIO, "latido", reloj.avanzar(60))])
    otro = await procesador(bd, reloj)
    assert set(otro.nodos) == {TARDIO}


async def test_sis_int_03_un_evento_rechazado_no_pierde_el_resto_del_lote(bd, reloj, caplog):
    await preparar(bd)
    pr = await procesador(bd, reloj)
    malo = ev(ROJAS, "pos", reloj(), lat=95.0, lon=0.0)  # la BD rechaza una latitud imposible
    foto = await pr.procesar([ev(ROJAS, "latido", reloj()), malo, ev(SOTO, "latido", reloj())])
    assert len(await eventos.listar(bd.lector)) == 2
    assert {b.calculado.estado for b in foto.bomberos} == {Estado.OK}
    assert "rechazó un evento" in caplog.text


async def test_ejecutar_consume_la_cola(bd, reloj):
    await preparar(bd)
    listo = asyncio.Event()
    # La primera foto (al iniciar) ya avisa cambios: se espera el del mayday que trae la cola.
    pr = await procesador(bd, reloj, lambda foto, cambios: any(c.despues == "mayday" for c in cambios) and listo.set())
    cola: asyncio.Queue[EventoRadio] = asyncio.Queue()
    for e in (ev(ROJAS, "latido", reloj()), ev(SOTO, "mayday", reloj(), mayday_id=MAYDAY_A)):
        cola.put_nowait(e)
    tarea = asyncio.create_task(pr.ejecutar(cola))
    try:
        await asyncio.wait_for(listo.wait(), timeout=5)
    finally:
        tarea.cancel()
    assert cola.empty()
    assert fila(pr.foto, "J. Soto").calculado.estado is Estado.MAYDAY
    assert len(await eventos.listar(bd.lector)) == 2


def test_evento_radio_valida_lo_minimo():
    from lora_beacon.ingest.modelo import ErrorEvento

    base = ev(SOTO, "latido", T0)
    for cambio, mensaje in (
        ({"node_id": 2**32}, "node_id"),
        ({"tipo": "acceso"}, "acceso"),
        ({"ts_rx": datetime(2026, 11, 30)}, "zona horaria"),
        ({"lat": LAT}, "juntas"),
        ({"tipo": TipoEvento.MAYDAY}, "mayday_id"),
        ({"tipo": TipoEvento.TERMICA}, "temperatura"),
        ({"mayday_id": -1}, "mayday_id"),
        ({"modo": "satelite"}, "satelite"),
    ):
        with pytest.raises(ErrorEvento, match=mensaje):
            replace(base, **cambio)
