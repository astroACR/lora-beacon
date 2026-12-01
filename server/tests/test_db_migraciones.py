"""Esquema versionado y migraciones sin pérdida de filas (SW-DAT-02; criterio "Acepta" de P1)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import aiosqlite
import pytest
from conftest import TABLAS_B3, columnas, foto, poblar

from lora_beacon import config, db
from lora_beacon.db import migraciones

pytestmark = pytest.mark.anyio

# Columnas de cada tabla según el Anexo B3 (D41). Las tablas sin PK en B3 llevan un id propio.
# evento y alarma llevan además el node_id de origen (D47, nodo no identificado).
COLUMNAS_B3 = {
    "bombero": ["id", "nombre", "rol", "activo"],
    "dispositivo": ["id", "node_id", "tipo", "hw_version"],
    "nodo_historial": ["id", "dispositivo_id", "node_id", "desde", "hasta"],
    "incidente": ["id", "nombre", "tipo", "inicio", "fin", "modo_sombra", "t_zona_min", "t_rastro"],
    "asignacion": ["id", "incidente_id", "bombero_id", "dispositivo_id", "desde", "hasta"],
    "evento": [
        "id", "incidente_id", "node_id", "dispositivo_id", "tipo", "ts_rx", "ts_tx", "lat", "lon", "alt_m",
        "presion_hpa", "temp_c", "bat_pct", "rssi", "snr", "hops", "extra",
    ],
    "acceso": ["id", "bombero_id", "acceso", "sentido", "ts", "perfil"],
    "alarma": [
        "id", "incidente_id", "node_id", "mayday_id", "dispositivo_id", "tipo", "ts_inicio", "ts_ack", "ack_por",
        "ts_cancelacion", "cancelado_por", "ts_cierre", "cierre_por", "confirmado_por", "confirmado_texto",
    ],
    "cuadrilla": ["id", "incidente_id", "nombre", "lider_bombero_id", "unidad_sci", "creada", "disuelta"],
    "miembro_cuadrilla": ["id", "cuadrilla_id", "bombero_id", "desde", "hasta"],
    "tarea": ["id", "cuadrilla_id", "texto", "desde", "perfil"],
    "bitacora": ["id", "incidente_id", "ts", "perfil", "tipo", "detalle"],
}


async def _contar(c: aiosqlite.Connection) -> dict[str, int]:
    cuentas = {}
    for tabla in TABLAS_B3:
        async with c.execute(f"SELECT count(*) FROM {tabla}") as cur:
            fila = await cur.fetchone()
            assert fila is not None
            cuentas[tabla] = fila[0]
    return cuentas


async def test_sw_dat_02_bd_desde_cero_crea_las_12_tablas_de_b3(tmp_path):
    bd = await db.abrir(tmp_path / "nueva.db")
    try:
        assert await migraciones.version_actual(bd.lector) == len(migraciones.listar())
        async with bd.lector.execute("SELECT name FROM sqlite_master WHERE type = 'table'") as cur:
            tablas = {f[0] for f in await cur.fetchall()}
        assert tablas == set(TABLAS_B3) == set(COLUMNAS_B3)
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
    """Cada migración que se agregue después de 0001 (por ejemplo, la de P7) pasa por esta prueba:
    una BD poblada en la versión 1 llega a la última sin perder ni alterar filas."""
    ruta = tmp_path / "lb.db"
    bd = await db.abrir(ruta, migrar_hasta=1)
    await poblar(bd)
    columnas_v1 = {tabla: await columnas(bd.lector, tabla) for tabla in TABLAS_B3}
    antes = await foto(bd.lector, columnas_v1)
    await bd.cerrar()

    bd = await db.abrir(ruta)
    try:
        assert await migraciones.version_actual(bd.lector) == len(migraciones.listar())
        assert await foto(bd.lector, columnas_v1) == antes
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
                "CREATE TABLE clima (id INTEGER PRIMARY KEY, ts TEXT NOT NULL, texto TEXT) STRICT;\n"
                "INSERT INTO clima (ts, texto) VALUES ('2026-11-30T12:00:00.000-03:00', 'viento SO');\n"
            )
        },
    )
    ruta = tmp_path / "lb.db"
    bd = await db.abrir(ruta, carpeta_migraciones=carpeta, migrar_hasta=siguiente - 1)
    await poblar(bd)
    columnas_antes = {tabla: await columnas(bd.lector, tabla) for tabla in TABLAS_B3}
    antes = await foto(bd.lector, columnas_antes)
    cuentas = await _contar(bd.lector)
    await bd.cerrar()

    bd = await db.abrir(ruta, carpeta_migraciones=carpeta)
    try:
        assert await migraciones.version_actual(bd.lector) == siguiente
        assert await foto(bd.lector, columnas_antes) == antes
        assert await _contar(bd.lector) == cuentas
        assert "apodo" in await columnas(bd.lector, "bombero")
        async with bd.lector.execute("SELECT count(*) FROM clima") as cur:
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

    carpeta = _carpeta_con(tmp_path, {"0003_salta.sql": "SELECT 1;"})
    with pytest.raises(migraciones.ErrorMigracion, match="consecutivas"):
        migraciones.listar(carpeta)
    (carpeta / "0003_salta.sql").unlink()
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
