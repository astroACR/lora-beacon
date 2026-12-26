"""Esquema versionado y migraciones sin pérdida de filas (SW-DAT-02; criterio "Acepta" de P1)."""

from __future__ import annotations

import shutil
import sqlite3
import subprocess
from pathlib import Path

import aiosqlite
import pytest
from conftest import TABLAS_ACTUALES, TABLAS_B3, columnas, foto, poblar

from lora_beacon import config, db
from lora_beacon.db import migraciones

pytestmark = pytest.mark.anyio

# Columnas de cada tabla según el Anexo B3 (D41). Las tablas sin PK en B3 llevan un id propio.
# evento y alarma llevan además el node_id de origen (D47, nodo no identificado).
COLUMNAS_B3 = {
    "bombero": [
        "id", "nombre", "rol", "activo",
        "caracterizado", "numero_servicio", "compania_id", "rango", "especialidades", "origen_caracterizacion",
        "clave_radial",
    ],
    "dispositivo": ["id", "node_id", "tipo", "hw_version"],
    "nodo_historial": ["id", "dispositivo_id", "node_id", "desde", "hasta"],
    "incidente": ["id", "nombre", "tipo", "inicio", "fin", "modo_sombra", "t_zona_min", "t_rastro"],
    "asignacion": [
        "id", "incidente_id", "bombero_id", "dispositivo_id", "desde", "hasta",
        "reinicio_sugerido_servicio", "reinicio_sugerido_nombre", "conflicto_servicio", "conflicto_nombre",
    ],
    "evento": [
        "id", "incidente_id", "node_id", "dispositivo_id", "tipo", "ts_rx", "ts_tx", "lat", "lon", "alt_m",
        "presion_hpa", "temp_c", "bat_pct", "rssi", "snr", "hops", "extra",
    ],
    "acceso": ["id", "bombero_id", "acceso", "sentido", "ts", "perfil"],
    "alarma": [
        "id", "incidente_id", "node_id", "mayday_id", "dispositivo_id", "tipo", "ts_inicio", "ts_ack", "ack_por",
        "ts_cancelacion", "cancelado_por", "ts_cierre", "cierre_por", "confirmado_por", "confirmado_texto",
    ],
    "cuadrilla": ["id", "incidente_id", "nombre", "lider_bombero_id", "unidad_sci", "creada", "disuelta", "orden", "sin_nominar"],
    "miembro_cuadrilla": ["id", "cuadrilla_id", "bombero_id", "desde", "hasta"],
    "tarea": ["id", "cuadrilla_id", "texto", "desde", "perfil"],
    "bitacora": ["id", "incidente_id", "ts", "perfil", "tipo", "detalle"],
    "despliegue": ["id", "cuadrilla_id", "desde", "perfil_desde", "hasta", "perfil_hasta"],  # 0002 (D56, D58)
    "clima": [
        "id", "incidente_id", "temp_c", "humedad_pct", "viento_kmh", "viento_dir", "observacion",
        "fuente", "ts_lectura", "ts_registro", "perfil",
    ],  # 0003 (A15)
    "pm_posicion": ["id", "incidente_id", "modo", "lat", "lon", "alt_m", "ts", "perfil"],  # 0003 (D76, D86)
    "infra_posicion": ["id", "dispositivo_id", "modo", "lat", "lon", "alt_m", "ts", "perfil"],  # 0003 (D46)
    "companias": ["id", "nombre", "nombre_corto", "color_hex", "rango_inicio", "rango_fin", "codigo"],  # 0004 + 0005
    "voluntarios": ["numero_servicio", "nombre", "compania_id", "rango", "clave_radial", "especialidades", "activo"],  # 0004 + 0005
    "cuerpo": ["id", "nombre", "sigla", "comuna", "region", "color_institucional", "zona_utm"],  # 0005 (D92)
    "oficialidad": ["id", "cargo", "ambito", "tipo", "orden_mando", "patron_clave_radial"],  # 0005 (D92)
    "especialidades": ["id", "nombre", "abreviatura", "mostrar_en_filtro"],  # 0005 (D92)
}

# Una fila en cada una de las 12 tablas de la versión 1, escrita en SQL: los repositorios actuales ya
# escriben las columnas de versiones posteriores (por ejemplo, cuadrilla.orden), así que no sirven
# para poblar una BD en la versión 1. Tres cuadrillas para comprobar que 0002 conserva su orden.
POBLAR_V1 = """
INSERT INTO incidente (id, nombre, tipo, inicio, modo_sombra, t_zona_min, t_rastro)
    VALUES (1, 'Forestal · Sector cerro norte', 'forestal', '2026-11-30T11:20:00.000-03:00', 1, 180, '30m');
INSERT INTO bombero (id, nombre) VALUES (1, 'P. Rojas'), (2, 'Ñ. Muñoz');
INSERT INTO dispositivo (id, node_id, tipo, hw_version) VALUES ('LB-01', 453050369, 'wearable', 'rev-a');
INSERT INTO nodo_historial (dispositivo_id, node_id, desde) VALUES ('LB-01', 453050369, '2026-11-30T11:20:00.000-03:00');
INSERT INTO asignacion (incidente_id, bombero_id, dispositivo_id, desde) VALUES (1, 1, 'LB-01', '2026-11-30T11:22:00.000-03:00');
INSERT INTO evento (incidente_id, node_id, dispositivo_id, tipo, ts_rx, lat, lon, rssi, snr, hops)
    VALUES (1, 453050369, 'LB-01', 'pos', '2026-11-30T11:40:00.000-03:00', -33.32, -70.64, -84, 7.5, 1);
INSERT INTO acceso (bombero_id, acceso, sentido, ts, perfil) VALUES (2, 'Puerta norte', 'entrada', '2026-11-30T11:40:00.000-03:00', 'ci');
INSERT INTO alarma (incidente_id, node_id, mayday_id, dispositivo_id, tipo, ts_inicio)
    VALUES (1, 453050369, 1592590337, 'LB-01', 'mayday', '2026-11-30T14:30:00.000-03:00');
INSERT INTO cuadrilla (id, incidente_id, nombre, lider_bombero_id, creada)
    VALUES (1, 1, 'C3', 1, '2026-11-30T11:25:00.000-03:00'),
           (2, 1, 'C1', NULL, '2026-11-30T11:30:00.000-03:00'),
           (3, 1, 'C2', NULL, '2026-11-30T11:35:00.000-03:00');
INSERT INTO miembro_cuadrilla (cuadrilla_id, bombero_id, desde) VALUES (1, 1, '2026-11-30T11:25:00.000-03:00');
INSERT INTO tarea (cuadrilla_id, texto, desde, perfil) VALUES (1, 'Cortafuego sur', '2026-11-30T11:25:00.000-03:00', 'ci');
INSERT INTO bitacora (incidente_id, ts, perfil, tipo, detalle)
    VALUES (1, '2026-11-30T11:20:00.000-03:00', 'ci', 'incidente_abierto', '{"nombre": "Forestal"}');
"""
TABLAS_V1 = [t for t in TABLAS_B3 if t != "despliegue"]


async def _contar(c: aiosqlite.Connection, tablas: tuple[str, ...] = TABLAS_ACTUALES) -> dict[str, int]:
    cuentas = {}
    for tabla in tablas:
        async with c.execute(f"SELECT count(*) FROM {tabla}") as cur:
            fila = await cur.fetchone()
            assert fila is not None
            cuentas[tabla] = fila[0]
    return cuentas


async def test_sw_dat_02_bd_desde_cero_crea_las_13_tablas_de_b3(tmp_path):
    bd = await db.abrir(tmp_path / "nueva.db")
    try:
        assert await migraciones.version_actual(bd.lector) == len(migraciones.listar())
        async with bd.lector.execute("SELECT name FROM sqlite_master WHERE type = 'table'") as cur:
            tablas = {f[0] for f in await cur.fetchall()}
        assert tablas == set(TABLAS_ACTUALES) == set(COLUMNAS_B3)
        for tabla, esperadas in COLUMNAS_B3.items():
            assert await columnas(bd.lector, tabla) == esperadas, tabla
    finally:
        await bd.cerrar()


async def test_bd_en_modo_wal_con_claves_foraneas(bd):
    async with bd.lector.execute("PRAGMA journal_mode") as cur:
        assert (await cur.fetchone())[0] == "wal"
    for conn in (bd.lector, bd._escritor):
        async with conn.execute("PRAGMA foreign_keys") as cur:
            assert (await cur.fetchone())[0] == 1


def test_bd_queda_en_data_ignorada_por_git():
    # Criterio de P1: la BD queda en data/. Además, data/ no se sube (datos personales).
    assert config.RUTA_BD.parent == config.RAIZ_REPO / "data"
    if shutil.which("git") is None:
        pytest.skip("git no está en el PATH")
    if not (config.RAIZ_REPO / ".git").exists():
        pytest.skip("la copia no es un repo git (C-025)")
    r = subprocess.run(
        ["git", "check-ignore", "-q", str(config.RUTA_BD)], cwd=config.RAIZ_REPO, capture_output=True
    )
    assert r.returncode == 0, "data/lora_beacon.db debe estar ignorada por git"
    for sufijo in ("-wal", "-shm"):
        r = subprocess.run(
            ["git", "check-ignore", "-q", str(config.RUTA_BD) + sufijo], cwd=config.RAIZ_REPO, capture_output=True
        )
        assert r.returncode == 0


async def test_sw_dat_02_reabrir_en_la_version_actual_no_pierde_filas(tmp_path):
    ruta = tmp_path / "lb.db"
    bd = await db.abrir(ruta)
    await poblar(bd)
    antes = await foto(bd.lector)
    await bd.cerrar()

    bd = await db.abrir(ruta)
    try:
        assert await foto(bd.lector) == antes
        assert all(n > 0 for n in (await _contar(bd.lector)).values())
    finally:
        await bd.cerrar()


async def test_sw_dat_02_migraciones_reales_desde_la_version_1_sin_perder_filas(tmp_path):
    """Cada migración posterior a 0001 (0002 en P3, la de P7 después) pasa por esta prueba: una BD
    poblada en la versión 1 llega a la última sin perder ni alterar filas."""
    ruta = tmp_path / "lb.db"
    await (await db.abrir(ruta, migrar_hasta=1)).cerrar()
    with sqlite3.connect(ruta) as conn:
        conn.executescript(POBLAR_V1)
    conn.close()
    bd = await db.abrir(ruta, migrar_hasta=1)
    columnas_v1 = {tabla: await columnas(bd.lector, tabla) for tabla in TABLAS_V1}
    antes = await foto(bd.lector, columnas_v1)
    assert all(antes[t] for t in TABLAS_V1)
    await bd.cerrar()

    bd = await db.abrir(ruta)
    try:
        assert await migraciones.version_actual(bd.lector) == len(migraciones.listar())
        assert await foto(bd.lector, columnas_v1) == antes
        # 0002: las cuadrillas que ya existían conservan su orden de creación (D57) y ninguna
        # queda desplegada (D56: el despliegue lo marca el CI).
        async with bd.lector.execute("SELECT nombre FROM cuadrilla ORDER BY orden") as cur:
            assert [f[0] for f in await cur.fetchall()] == ["C3", "C1", "C2"]
        async with bd.lector.execute("SELECT count(*) FROM despliegue") as cur:
            assert (await cur.fetchone())[0] == 0
    finally:
        await bd.cerrar()


async def test_sw_dat_02_migraciones_reales_desde_la_version_2_sin_perder_filas(tmp_path):
    """Una BD poblada en la versión 2 llega a la última (0003) sin perder ni alterar filas."""
    ruta = tmp_path / "lb_v2.db"
    await (await db.abrir(ruta, migrar_hasta=2)).cerrar()
    with sqlite3.connect(ruta) as conn:
        conn.executescript(POBLAR_V1)
        conn.execute("UPDATE cuadrilla SET orden = id")
        conn.execute(
            "INSERT INTO despliegue (cuadrilla_id, desde, perfil_desde) VALUES (1, '2026-11-30T11:30:00.000-03:00', 'ci')"
        )
    conn.close()
    bd = await db.abrir(ruta, migrar_hasta=2)
    columnas_v2 = {tabla: await columnas(bd.lector, tabla) for tabla in TABLAS_B3}
    antes = await foto(bd.lector, columnas_v2)
    assert all(antes[t] for t in TABLAS_B3)
    await bd.cerrar()

    bd = await db.abrir(ruta)
    try:
        assert await migraciones.version_actual(bd.lector) == len(migraciones.listar())
        assert await foto(bd.lector, columnas_v2) == antes
        for tabla in ("clima", "pm_posicion", "infra_posicion"):
            assert await columnas(bd.lector, tabla) == COLUMNAS_B3[tabla]
    finally:
        await bd.cerrar()


def _carpeta_con(tmp_path: Path, extras: dict[str, str]) -> Path:
    carpeta = tmp_path / "migrations"
    shutil.copytree(migraciones.CARPETA_MIGRACIONES, carpeta)
    for nombre, sql in extras.items():
        (carpeta / nombre).write_text(sql, encoding="utf-8")
    return carpeta


async def test_sw_dat_02_migra_desde_la_version_anterior_sin_perder_filas(tmp_path):
    """Una migración nueva (simulada: agrega una columna y una tabla) lleva una BD poblada de la
    versión anterior a la siguiente y conserva todas sus filas."""
    siguiente = len(migraciones.listar()) + 1
    carpeta = _carpeta_con(
        tmp_path,
        {
            f"{siguiente:04d}_prueba.sql": (
                "ALTER TABLE bombero ADD COLUMN apodo TEXT;\n"
                "CREATE TABLE clima_simulado (id INTEGER PRIMARY KEY, ts TEXT NOT NULL, texto TEXT) STRICT;\n"
                "INSERT INTO clima_simulado (ts, texto) VALUES ('2026-11-30T12:00:00.000-03:00', 'viento SO');\n"
            )
        },
    )
    ruta = tmp_path / "lb.db"
    bd = await db.abrir(ruta, carpeta_migraciones=carpeta, migrar_hasta=siguiente - 1)
    await poblar(bd)
    columnas_antes = {tabla: await columnas(bd.lector, tabla) for tabla in TABLAS_ACTUALES}
    antes = await foto(bd.lector, columnas_antes)
    cuentas = await _contar(bd.lector)
    await bd.cerrar()

    bd = await db.abrir(ruta, carpeta_migraciones=carpeta)
    try:
        assert await migraciones.version_actual(bd.lector) == siguiente
        assert await foto(bd.lector, columnas_antes) == antes
        assert await _contar(bd.lector) == cuentas
        assert "apodo" in await columnas(bd.lector, "bombero")
        async with bd.lector.execute("SELECT count(*) FROM clima_simulado") as cur:
            assert (await cur.fetchone())[0] == 1
    finally:
        await bd.cerrar()


async def test_sw_dat_02_migracion_fallida_no_deja_cambios(tmp_path):
    siguiente = len(migraciones.listar()) + 1
    carpeta = _carpeta_con(
        tmp_path,
        {
            f"{siguiente:04d}_rota.sql": (
                "CREATE TABLE a_medias (id INTEGER PRIMARY KEY);\n"
                "ALTER TABLE bombero ADD COLUMN apodo TEXT;\n"
                "ESTO NO ES SQL;\n"
            )
        },
    )
    ruta = tmp_path / "lb.db"
    bd = await db.abrir(ruta, carpeta_migraciones=carpeta, migrar_hasta=siguiente - 1)
    await poblar(bd)
    antes = await foto(bd.lector)
    await bd.cerrar()

    with pytest.raises(migraciones.ErrorMigracion, match="rota"):
        await db.abrir(ruta, carpeta_migraciones=carpeta)

    bd = await db.abrir(ruta)  # con las migraciones reales: la BD quedó intacta
    try:
        assert await migraciones.version_actual(bd.lector) == siguiente - 1
        assert await foto(bd.lector) == antes
        async with bd.lector.execute("SELECT count(*) FROM sqlite_master WHERE name = 'a_medias'") as cur:
            assert (await cur.fetchone())[0] == 0
    finally:
        await bd.cerrar()


async def test_bd_mas_nueva_que_el_codigo_no_se_abre(tmp_path):
    ruta = tmp_path / "lb.db"
    async with aiosqlite.connect(ruta) as conn:
        await conn.execute("PRAGMA user_version = 99")
        await conn.commit()
    with pytest.raises(migraciones.ErrorMigracion, match="no se baja de versión"):
        await db.abrir(ruta)


def test_migraciones_numeradas_sin_huecos(tmp_path):
    reales = migraciones.listar()
    assert [m.version for m in reales] == list(range(1, len(reales) + 1))
    assert reales[0].ruta.name == "0001_inicial.sql"

    salta = f"{len(reales) + 2:04d}_salta.sql"
    carpeta = _carpeta_con(tmp_path, {salta: "SELECT 1;"})
    with pytest.raises(migraciones.ErrorMigracion, match="consecutivas"):
        migraciones.listar(carpeta)
    (carpeta / salta).unlink()
    (carpeta / "2_mal_nombre.sql").write_text("SELECT 1;", encoding="utf-8")
    with pytest.raises(migraciones.ErrorMigracion, match="nombre de migración inválido"):
        migraciones.listar(carpeta)


def test_migraciones_sin_transaccion_ni_user_version_propios():
    # El ejecutor pone BEGIN/COMMIT y user_version; si el archivo los trae, la atomicidad se rompe.
    for m in migraciones.listar():
        sql = "\n".join(
            linea.split("--", 1)[0] for linea in m.ruta.read_text(encoding="utf-8").splitlines()
        ).upper()
        for prohibido in ("BEGIN TRANSACTION", "BEGIN;", "COMMIT", "USER_VERSION"):
            assert prohibido not in sql, f"{m.ruta.name} contiene {prohibido}"
