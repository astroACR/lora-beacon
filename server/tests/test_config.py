"""config/parametros.toml contiene la tabla 4.1 de la ERS y se valida al cargar."""

import tomllib
from pathlib import Path

import pytest

from lora_beacon import config


def test_tabla_4_1_valores_iniciales():
    p = config.cargar()
    e = p.estados
    assert (e.t_latido_s, e.t_reposo_s, e.t_min_s) == (60, 300, 23)  # T_mín provisorio para ShortSlow (D122)
    assert (e.k_latido, e.t_gracia_s) == (2, 15)
    assert (e.d_mov_m, e.t_inmovil_s, e.t_mayday_s) == (12, 150, 2)
    assert (e.t_cancel_s, e.t_bloqueo_s) == (5, 5)
    assert not hasattr(e, "t_tel_wearable_s")  # D123: T_tel retirado
    assert e.b_baja_pct == 20 and not hasattr(e, "u_term_c")  # D125
    r = p.radio
    assert (r.u_canal_pct, r.eirp_max_dbm, r.m_desv_db, r.m_obst_db) == (25, 27, 5, [10, 15])
    assert r.rssi_alerta_dbm == -115
    assert p.incidente.n_bomberos == 20
    assert p.incidente.t_rastro_defecto == "30m"
    assert p.incidente.t_rastro_opciones == ["10m", "30m", "1h"]
    assert p.incidente.t_zona_opciones_min == [120, 180, 240]  # opciones de la maqueta (PV con el GTO)
    assert p.incidente.modo_sombra_defecto is True
    assert p.v3.r_uwb_m == 15


def test_d42_umbral_sin_reporte_de_135_s():
    # D42: K_latido × T_latido + T_gracia = 2 × 60 + 15 = 135 s con los valores iniciales.
    e = config.cargar().estados
    assert e.k_latido * e.t_latido_s + e.t_gracia_s == 135


def test_sis_con_01_el_motor_evalua_dentro_de_5_s():
    assert 1 <= config.cargar().servidor.periodo_evaluacion_s <= config.PLAZO_SIS_CON_01_S == 5


def test_sis_int_04_pulso_sse_permite_avisar_dentro_de_5_s():
    # Con un pulso cada 2 s como máximo, la interfaz tolera uno perdido y avisa antes de 5 s.
    assert 1 <= config.cargar().servidor.pulso_sse_s <= config.PULSO_SSE_MAXIMO_S == 2


def test_eirp_no_supera_27_dbm():
    # CLAUDE.md: potencia LoRa ≤ 27 dBm EIRP (SUBTEL, Res. 1985).
    assert config.cargar().radio.eirp_max_dbm <= 27


def _escribir(tmp_path: Path, reemplazo: tuple[str, str]) -> Path:
    texto = config.RUTA_PARAMETROS.read_text(encoding="utf-8")
    viejo, nuevo = reemplazo
    assert viejo in texto
    ruta = tmp_path / "parametros.toml"
    ruta.write_text(texto.replace(viejo, nuevo, 1), encoding="utf-8")
    return ruta


@pytest.mark.parametrize(
    "reemplazo, mensaje",
    [
        (("t_latido_s = 60", "t_latido = 60"), "faltan claves"),
        (("b_baja_pct = 20", "b_baja_pct = 20\nb_alta_pct = 90"), "claves desconocidas"),
        (("t_inmovil_s = 150", 't_inmovil_s = "150"'), "debe ser"),
        (("t_inmovil_s = 150", "t_inmovil_s = true"), "debe ser"),
        (('t_rastro_defecto = "30m"', 't_rastro_defecto = "2h"'), "t_rastro_opciones"),
        (('hemisferio = "S"', 'hemisferio = "sur"'), "hemisferio"),
        (("[v3]", "[v4]"), "secciones desconocidas"),
        (("k_latido = 2", "k_latido = 0"), "k_latido"),
        (("k_latido = 2", "k_latido = 2.5"), "debe ser"),
        (("t_gracia_s = 15", "t_gracia_s = -1"), "t_gracia_s"),
        (("t_gracia_s = 15", "t_gracia = 15"), "faltan claves"),
        (("t_latido_s = 60", "t_latido_s = 0"), "t_latido_s"),
        (("periodo_evaluacion_s = 1", "periodo_evaluacion_s = 6"), "SIS-CON-01"),
        (("periodo_evaluacion_s = 1", "periodo_evaluacion_s = 0"), "SIS-CON-01"),
        (("pulso_sse_s = 2", "pulso_sse_s = 3"), "SIS-INT-04"),
        (("pulso_sse_s = 2", "pulso_sse_s = 0"), "SIS-INT-04"),
        (("t_zona_opciones_min = [120, 180, 240]", "t_zona_opciones_min = []"), "t_zona_opciones_min"),
        (("t_zona_opciones_min = [120, 180, 240]", "t_zona_opciones_min = [120, 0]"), "t_zona_opciones_min"),
        (("t_zona_opciones_min = [120, 180, 240]", "t_zona_opciones_min = [120, 120]"), "t_zona_opciones_min"),
        (("t_zona_opciones_min = [120, 180, 240]", 't_zona_opciones_min = ["2h"]'), "t_zona_opciones_min"),
        (("t_zona_opciones_min = [120, 180, 240]", "t_zona_opciones_min = [1.5]"), "t_zona_opciones_min"),
        (("rssi_alerta_dbm = -115", "rssi_alerta_dbm = -10"), "rssi_alerta_dbm"),
        (("rssi_alerta_dbm = -115", "rssi_alerta_dbm = true"), "debe ser"),
        (("modo_sombra_defecto = true", 'modo_sombra_defecto = "si"'), "debe ser"),
    ],
)
def test_carga_estricta(tmp_path, reemplazo, mensaje):
    with pytest.raises(config.ErrorConfig, match=mensaje):
        config.cargar(_escribir(tmp_path, reemplazo))


def test_d122_t_min_igual_en_parametros_y_en_el_perfil_del_wearable():
    perfil = tomllib.loads((config.RAIZ_REPO / "config" / "nodos" / "wearable.toml").read_text(encoding="utf-8"))
    assert perfil["posicion"]["broadcast_smart_minimum_interval_secs"] == config.cargar().estados.t_min_s
