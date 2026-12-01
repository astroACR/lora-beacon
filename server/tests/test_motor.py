"""Motor de estados puro (SW-CON-03; plan, sección 5; D42–D43, D53–D55). Reloj inyectado, sin sleep.

Cada prueba nombra el requisito o la decisión que verifica. Las transiciones de punta a punta
(cola → BD → motor → foto) están en test_procesador.py.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from lora_beacon import config
from lora_beacon.db.modelos import Alarma, TipoEvento
from lora_beacon.engine.motor import (
    PRIORIDAD,
    Estado,
    EstadoAlarma,
    ParamsMotor,
    aplicar,
    calcular,
    estado_alarma,
    reconstruir,
)
from lora_beacon.ingest.modelo import EventoRadio
from lora_beacon.ingest.puerto_privado import EstadoLocal, Modo

T0 = datetime(2026, 11, 30, 14, 30, tzinfo=timezone(timedelta(hours=-3)))
NODO = 0x1B00_0006
P = ParamsMotor.desde(config.cargar())
LAT, LON = -33.3205, -70.6452


def s(segundos: float) -> datetime:
    return T0 + timedelta(seconds=segundos)


def ev(tipo: TipoEvento | str, t: float, **campos) -> EventoRadio:
    return EventoRadio(node_id=NODO, tipo=TipoEvento(tipo), ts_rx=s(t), **campos)


def latido(t: float, **campos) -> EventoRadio:
    return ev("latido", t, modo=Modo.WEARABLE, **campos)


def pos(t: float, norte_m: float = 0.0) -> EventoRadio:
    # 1° de latitud ≈ 111.195 m: desplaza la posición `norte_m` metros al norte.
    return ev("pos", t, lat=LAT + norte_m / 111_195, lon=LON)


def nodo(*eventos: EventoRadio):
    return reconstruir(eventos, P).get(NODO)


def estado(*eventos: EventoRadio, ahora: float, alarmas=()):
    return calcular(nodo(*eventos), alarmas, P, s(ahora))


def alarma(*, ack: float | None = None, cancelada: float | None = None, cerrada: float | None = None) -> Alarma:
    return Alarma(
        id=1,
        incidente_id=1,
        node_id=NODO,
        mayday_id=0x5EED_0001,
        dispositivo_id="LB-06",
        tipo="mayday",
        ts_inicio=s(0),
        ts_ack=None if ack is None else s(ack),
        ack_por=None if ack is None else "ci",
        ts_cancelacion=None if cancelada is None else s(cancelada),
        cancelado_por=None if cancelada is None else NODO,
        ts_cierre=None if cerrada is None else s(cerrada),
        cierre_por=None if cerrada is None else "ci",
        confirmado_por=None if cerrada is None else "radiofrecuencia",
        confirmado_texto=None,
    )


# --- SIS-CON-01: sin reporte (E1, E2, D42, D54) --------------------------------------------


def test_d42_umbral_es_k_latido_por_t_latido_mas_gracia():
    assert P.umbral_sin_reporte_s == 2 * 60 + 15
    p3 = ParamsMotor(t_latido_s=60, k_latido=3, t_gracia_s=15, d_mov_m=12, u_term_c=60, b_baja_pct=20)
    assert p3.umbral_sin_reporte_s == 195


def test_sis_con_01_ok_hasta_justo_antes_del_umbral():
    e = estado(latido(0), ahora=134.999)
    assert e.estado is Estado.OK
    assert e.condiciones == frozenset()


def test_sis_con_01_sin_reporte_al_cumplir_el_umbral():
    assert estado(latido(0), ahora=135).estado is Estado.SIN_REPORTE
    assert estado(latido(0), ahora=600).estado is Estado.SIN_REPORTE


def test_sis_con_01_umbral_sale_de_los_parametros():
    p3 = ParamsMotor(t_latido_s=60, k_latido=3, t_gracia_s=15, d_mov_m=12, u_term_c=60, b_baja_pct=20)
    n = nodo(latido(0))
    assert calcular(n, [], p3, s(194)).estado is Estado.OK
    assert calcular(n, [], p3, s(195)).estado is Estado.SIN_REPORTE


def test_sis_con_01_edad_del_contacto_desde_el_primer_segundo():
    assert estado(latido(0), ahora=0).edad_contacto_s == 0
    assert estado(latido(0), ahora=1).edad_contacto_s == 1
    assert estado(latido(0), ahora=47.5).edad_contacto_s == 47.5


@pytest.mark.parametrize("tipo, campos", [
    ("pos", {"lat": LAT, "lon": LON}),
    ("telemetria", {"bat_pct": 80}),
    ("latido", {}),
    ("inmovil", {}),
    ("termica", {"temp_c": 30}),
    ("mayday", {"mayday_id": 7}),
    ("cancelacion", {"mayday_id": 7}),
])
def test_sis_con_01_e1_cualquier_paquete_renueva_el_contacto(tipo, campos):
    e = estado(latido(0), ev(tipo, 100, **campos), ahora=200)
    assert e.edad_contacto_s == 100
    assert Estado.SIN_REPORTE not in e.condiciones


def test_sis_con_01_vuelve_a_ok_al_llegar_un_paquete():
    eventos = [latido(0)]
    assert estado(*eventos, ahora=300).estado is Estado.SIN_REPORTE
    eventos.append(latido(300))
    assert estado(*eventos, ahora=300).estado is Estado.OK


def test_d54_sin_ningun_paquete_esta_sin_reporte_de_inmediato():
    e = calcular(None, [], P, T0)
    assert e.estado is Estado.SIN_REPORTE
    assert e.edad_contacto_s is None


def test_sis_con_01_un_paquete_atrasado_no_retrocede_el_contacto():
    # Llega con ts_rx menor (por ejemplo, al reconstruir): el último contacto no retrocede.
    n = aplicar(nodo(latido(100)), latido(10), P)
    assert n.ultimo_contacto == s(100)
    assert n.primer_contacto == s(10)


# --- SIS-CON-03: inmovilidad (E4, D55) ------------------------------------------------------


def test_sis_con_03_aviso_de_inmovilidad_marca_inmovil():
    e = estado(pos(0), ev("inmovil", 10), ahora=11)
    assert e.estado is Estado.INMOVIL


def test_sis_con_03_e4_termina_con_latido_en_movimiento():
    eventos = [pos(0), ev("inmovil", 10), latido(60, estado_local=EstadoLocal.MOVIMIENTO)]
    assert estado(*eventos, ahora=61).estado is Estado.OK


def test_sis_con_03_e4_latido_quieto_no_la_termina():
    eventos = [pos(0), ev("inmovil", 10), latido(60, estado_local=EstadoLocal.QUIETO)]
    assert estado(*eventos, ahora=61).estado is Estado.INMOVIL


def test_sis_con_03_e4_termina_con_posicion_a_mas_de_d_mov():
    assert estado(pos(0), ev("inmovil", 10), pos(50, norte_m=12.5), ahora=51).estado is Estado.OK


def test_sis_con_03_e4_posicion_dentro_de_d_mov_no_la_termina():
    assert estado(pos(0), ev("inmovil", 10), pos(50, norte_m=11.5), ahora=51).estado is Estado.INMOVIL


def test_sis_con_03_e4_sin_posicion_previa_la_primera_es_la_referencia():
    eventos = [ev("inmovil", 10), pos(50)]
    assert estado(*eventos, ahora=51).estado is Estado.INMOVIL
    assert estado(*eventos, pos(100, norte_m=13), ahora=101).estado is Estado.OK


def test_sis_con_03_e4_la_posicion_del_mayday_no_termina_la_inmovilidad():
    eventos = [pos(0), ev("inmovil", 10), ev("mayday", 20, mayday_id=7, lat=LAT + 0.01, lon=LON)]
    assert Estado.INMOVIL in estado(*eventos, ahora=21).condiciones


def test_d55_latido_inmovil_inicia_la_inmovilidad_como_respaldo():
    n = nodo(pos(0), latido(60, estado_local=EstadoLocal.INMOVIL))
    assert n.inmovil_desde == s(60)
    assert calcular(n, [], P, s(61)).estado is Estado.INMOVIL


def test_d55_latido_inmovil_no_reinicia_una_inmovilidad_vigente():
    n = nodo(pos(0), ev("inmovil", 10), latido(60, estado_local=EstadoLocal.INMOVIL))
    assert n.inmovil_desde == s(10)


def test_sis_con_03_copia_del_aviso_no_reinicia_la_hora():
    assert nodo(ev("inmovil", 10), ev("inmovil", 70)).inmovil_desde == s(10)


# --- SIS-CON-06: térmica (D53) --------------------------------------------------------------


def test_sis_con_06_alerta_termica_sobre_u_term():
    assert estado(ev("termica", 0, temp_c=63), ahora=1).estado is Estado.TERMICA


def test_sis_con_06_igual_a_u_term_no_alerta():
    assert estado(ev("telemetria", 0, temp_c=60), ahora=1).estado is Estado.OK


def test_sis_con_06_desde_la_telemetria():
    assert estado(ev("telemetria", 0, temp_c=60.5), ahora=1).estado is Estado.TERMICA


def test_d53_termina_con_una_lectura_posterior_no_superior_a_u_term():
    eventos = [ev("termica", 0, temp_c=63), ev("telemetria", 300, temp_c=58)]
    assert estado(*eventos, ahora=301).estado is Estado.OK


def test_d53_un_paquete_sin_temperatura_no_la_termina():
    assert estado(ev("termica", 0, temp_c=63), latido(60), ahora=61).estado is Estado.TERMICA


# --- SIS-CON-07: batería baja ----------------------------------------------------------------


def test_sis_con_07_bajo_b_baja():
    assert estado(ev("telemetria", 0, bat_pct=19), ahora=1).estado is Estado.BATERIA_BAJA


def test_sis_con_07_igual_a_b_baja_no_avisa():
    assert estado(ev("telemetria", 0, bat_pct=20), ahora=1).estado is Estado.OK


def test_sis_con_07_se_recupera_al_cargar():
    eventos = [ev("telemetria", 0, bat_pct=15), ev("telemetria", 300, bat_pct=60)]
    assert estado(*eventos, ahora=301).estado is Estado.OK


def test_sis_con_07_101_es_alimentacion_externa_y_no_bateria_baja():
    e = estado(ev("telemetria", 0, bat_pct=101), ahora=1)
    assert e.estado is Estado.OK
    assert e.alimentacion_externa


# --- SIS-CON-02, 10 y 11: mayday y su ciclo (E5, D31) --------------------------------------


def test_sis_con_02_alarma_abierta_es_mayday():
    assert estado(latido(0), ahora=1, alarmas=[alarma()]).estado is Estado.MAYDAY


def test_sis_con_09_reconocer_no_quita_el_mayday():
    a = alarma(ack=5)
    assert estado_alarma(a) is EstadoAlarma.RECONOCIDA
    assert estado(latido(0), ahora=6, alarmas=[a]).estado is Estado.MAYDAY


def test_sis_con_10_cancelado_por_bombero():
    a = alarma(cancelada=20)
    assert estado_alarma(a) is EstadoAlarma.CANCELADA
    assert estado(latido(0), ahora=21, alarmas=[a]).estado is Estado.CANCELADO_BOMBERO


def test_sis_con_10_cancelado_despues_de_reconocido():
    a = alarma(ack=5, cancelada=20)
    assert estado_alarma(a) is EstadoAlarma.CANCELADA
    assert estado(latido(0), ahora=21, alarmas=[a]).estado is Estado.CANCELADO_BOMBERO


@pytest.mark.parametrize("a", [alarma(cerrada=30), alarma(ack=5, cerrada=30), alarma(cancelada=20, cerrada=30)])
def test_sis_con_11_alarma_cerrada_ya_no_cuenta(a):
    assert estado_alarma(a) is EstadoAlarma.CERRADA
    assert estado(latido(0), ahora=31, alarmas=[a]).estado is Estado.OK


def test_e5_el_mayday_no_cambia_con_el_tiempo():
    # Sin paquetes durante un día: sigue en mayday, con "sin reporte" como insignia.
    e = estado(latido(0), ahora=86_400, alarmas=[alarma()])
    assert e.estado is Estado.MAYDAY
    assert e.insignias == (Estado.SIN_REPORTE,)


def test_d43_mayday_activo_gana_a_uno_cancelado_del_mismo_equipo():
    e = estado(latido(0), ahora=1, alarmas=[alarma(cancelada=0.5), alarma()])
    assert e.estado is Estado.MAYDAY
    assert e.insignias == (Estado.CANCELADO_BOMBERO,)


# --- D43: prioridad e insignias -------------------------------------------------------------


def test_d43_orden_de_prioridad():
    assert PRIORIDAD == (
        Estado.MAYDAY,
        Estado.CANCELADO_BOMBERO,
        Estado.INMOVIL,
        Estado.TERMICA,
        Estado.SIN_REPORTE,
        Estado.BATERIA_BAJA,
    )


def test_d43_todas_las_condiciones_a_la_vez():
    eventos = [ev("telemetria", 0, bat_pct=10, temp_c=70), ev("inmovil", 1)]
    e = estado(*eventos, ahora=1000, alarmas=[alarma(), alarma(cancelada=2)])
    assert e.estado is Estado.MAYDAY
    assert e.insignias == PRIORIDAD[1:]


@pytest.mark.parametrize(
    "eventos, ahora, alarmas, esperado, insignias",
    [
        ([ev("telemetria", 0, bat_pct=10)], 200, [], Estado.SIN_REPORTE, (Estado.BATERIA_BAJA,)),
        ([ev("telemetria", 0, temp_c=70)], 200, [], Estado.TERMICA, (Estado.SIN_REPORTE,)),
        ([ev("inmovil", 0), ev("telemetria", 0, temp_c=70)], 1, [], Estado.INMOVIL, (Estado.TERMICA,)),
        ([ev("inmovil", 0)], 1, [alarma(cancelada=0.5)], Estado.CANCELADO_BOMBERO, (Estado.INMOVIL,)),
    ],
)
def test_d43_estado_mostrado_e_insignias(eventos, ahora, alarmas, esperado, insignias):
    e = estado(*eventos, ahora=ahora, alarmas=alarmas)
    assert e.estado is esperado
    assert e.insignias == insignias


# --- A8 y SIS-UBI-02: antigüedad de la posición, aparte del contacto ------------------------


def test_a8_edad_de_la_posicion_separada_del_contacto():
    e = estado(pos(0), latido(100), ahora=110)
    assert e.edad_contacto_s == 10
    assert e.edad_posicion_s == 110


def test_posicion_del_mayday_sin_hora_del_fix_solo_si_no_hay_otra():
    # Sin la hora del fix (0 en el formato 1, D62), la antigüedad es desconocida (D67; ver
    # test_formato_d62.py para el caso con hora).
    n = nodo(ev("mayday", 0, mayday_id=7, lat=LAT, lon=LON))
    assert n.posicion is not None and n.posicion.ts is None
    assert calcular(n, [], P, s(1)).edad_posicion_s is None
    n = nodo(pos(0), ev("mayday", 10, mayday_id=7, lat=LAT + 0.01, lon=LON))
    assert n.posicion.lat == pytest.approx(LAT)


# --- Reconstrucción y datos del latido ------------------------------------------------------


def test_reconstruir_equivale_a_aplicar_en_orden():
    eventos = [latido(0, contador=1), pos(5), ev("telemetria", 10, bat_pct=50, rssi=-90, snr=4.5, hops=2)]
    n = None
    for e in eventos:
        n = aplicar(n, e, P)
    assert reconstruir(eventos, P) == {NODO: n}


def test_sis_con_08_el_latido_trae_el_modo_y_la_clave_del_gateway():
    n = nodo(ev("latido", 0, modo=Modo.REPETIDOR, contador=41, tiene_clave_gw=True))
    assert (n.modo, n.contador, n.tiene_clave_gw) == (Modo.REPETIDOR, 41, True)


def test_aplicar_rechaza_un_evento_de_otro_nodo():
    with pytest.raises(ValueError):
        aplicar(nodo(latido(0)), EventoRadio(node_id=1, tipo=TipoEvento.LATIDO, ts_rx=T0), P)


def test_calcular_exige_hora_con_zona():
    with pytest.raises(ValueError):
        calcular(None, [], P, datetime(2026, 11, 30, 14, 30))
