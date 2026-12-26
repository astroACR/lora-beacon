"""Fixtures comunes. Las pruebas asíncronas usan el plugin de pytest que trae anyio (ya instalado
con FastAPI), así que no hace falta pytest-asyncio."""

from __future__ import annotations

import os
import time
from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import aiosqlite
import pytest

from lora_beacon import db
from lora_beacon.db import alarmas, clima, cuadrillas, eventos, incidentes, personal, posiciones
from lora_beacon.db.clima import LecturaClima
from lora_beacon.db.modelos import EventoNuevo, TipoEvento

# C-025: el servidor guarda la hora local del equipo; las pruebas comparan textos con -03:00, así que
# fijan la zona de Chile para dar lo mismo en cualquier máquina (en Windows no hay tzset: ahí manda el PC).
os.environ["TZ"] = "America/Santiago"
if hasattr(time, "tzset"):
    time.tzset()

# Hora fija (reloj inyectado). Los nombres son ficticios, los mismos de la maqueta.
T0 = datetime(2026, 11, 30, 11, 20, tzinfo=timezone(timedelta(hours=-3)))

TABLAS_B3 = (
    "bombero",
    "dispositivo",
    "nodo_historial",
    "incidente",
    "asignacion",
    "evento",
    "acceso",
    "alarma",
    "cuadrilla",
    "miembro_cuadrilla",
    "tarea",
    "bitacora",
    "despliegue",  # 0002 (D56, D58)
)

TABLAS_ACTUALES = (
    *TABLAS_B3,
    "clima",  # 0003 (A15)
    "pm_posicion",  # 0003 (D76, D86)
    "infra_posicion",  # 0003 (D46)
    "companias",  # 0004 (Rediseño CBP)
    "voluntarios",  # 0004 (Rediseño CBP)
    "cuerpo",  # 0005 (D92 Pivote nacional)
    "oficialidad",  # 0005 (D92 Pivote nacional)
    "especialidades",  # 0005 (D92 Pivote nacional)
)


# id aleatorio de 32 bits de un mayday (D50); en las pruebas, uno fijo.
MAYDAY_ID = 0x5EED_0001


def t(minutos: float) -> datetime:
    return T0 + timedelta(minutes=minutos)


async def mayday(tx: aiosqlite.Connection, *, mayday_id: int = MAYDAY_ID, **kw) -> int:
    """Registra un mayday recibido por radio y devuelve el id de su alarma."""
    return (await alarmas.registrar_mayday(tx, mayday_id=mayday_id, **kw)).alarma_id


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
async def bd(tmp_path: Path) -> AsyncIterator[db.BaseDatos]:
    base = await db.abrir(tmp_path / "prueba.db")
    try:
        yield base
    finally:
        await base.cerrar()


async def poblar(bd: db.BaseDatos) -> None:
    """Deja al menos una fila en cada una de las 13 tablas de B3."""
    async with bd.escribir() as tx:
        inc = await incidentes.abrir(
            tx,
            nombre="Forestal · Sector cerro norte",
            tipo="forestal",
            modo_sombra=True,
            t_zona_min=120,
            t_rastro="30m",
            ts=T0,
            perfil="ci",
        )
        rojas = await personal.crear_bombero(tx, "P. Rojas")
        soto = await personal.crear_bombero(tx, "J. Soto", rol="bombero")
        munoz = await personal.crear_bombero(tx, "Ñ. Muñoz")
        await personal.registrar_dispositivo(tx, "GW-01", "gateway", T0, node_id=0x0000_0001)
        await personal.registrar_dispositivo(tx, "REP-01", "repetidor", T0, node_id=0x0000_0002)
        for etiqueta, nodo in (("LB-01", 0xA1B2_C3D4), ("LB-06", 0xA1B2_C3D6), ("LB-21", 0xA1B2_C3F1)):
            await personal.registrar_dispositivo(tx, etiqueta, "wearable", T0, node_id=nodo, hw_version="rev-a")
        await personal.cambiar_node_id(tx, "LB-21", 0xA1B2_C3F2, t(1))
        for bombero, etiqueta in ((rojas, "LB-01"), (soto, "LB-06"), (munoz, "LB-21")):
            await incidentes.asignar(
                tx, incidente_id=inc, bombero_id=bombero, dispositivo_id=etiqueta, ts=t(2), perfil="ci"
            )
        c1 = await cuadrillas.crear(
            tx,
            incidente_id=inc,
            nombre="C1",
            miembros=[soto, rojas, munoz],
            lider_bombero_id=rojas,
            tarea="Línea de contención norte",
            unidad_sci="Div. A",
            ts=t(14),
            perfil="ayudante_general",
        )
        await cuadrillas.desplegar(tx, c1, ts=t(15), perfil="ci")
        await eventos.guardar(
            tx,
            EventoNuevo(
                node_id=0xA1B2_C3D6,
                tipo=TipoEvento.POS,
                incidente_id=inc,
                ts_rx=t(20),
                ts_tx=t(19.9),
                lat=-33.0412,
                lon=-71.6190,
                alt_m=412.0,
                rssi=-97,
                snr=6.25,
                hops=1,
            ),
        )
        await eventos.guardar(
            tx,
            EventoNuevo(
                node_id=0xA1B2_C3D6,
                tipo=TipoEvento.TELEMETRIA,
                incidente_id=inc,
                ts_rx=t(21),
                bat_pct=76,
                temp_c=31.5,
                extra={"channel_utilization": 14.2, "air_util_tx": 1.1},
            ),
        )
        alarma = await mayday(tx, incidente_id=inc, node_id=0xA1B2_C3D6, ts=t(190))
        await alarmas.reconocer(tx, alarma, ts=t(190.5), perfil="ci")
        # acceso es de V2 (D38) y aún no tiene repositorio.
        await tx.execute(
            "INSERT INTO acceso (bombero_id, acceso, sentido, ts, perfil) VALUES (?, ?, ?, ?, ?)",
            (munoz, "Puerta norte", "entrada", "2026-11-30T11:40:00.000-03:00", "ci"),
        )
        await clima.registrar(
            tx,
            incidente_id=inc,
            lectura=LecturaClima(temp_c=28.5, humedad_pct=25.0, viento_kmh=15.0, viento_dir="SO"),
            ts=t(22),
            perfil="ci",
        )
        await posiciones.fijar_pm(
            tx, incidente_id=inc, modo="manual", lat=-33.552, lon=-70.87, ts=t(23), perfil="operador_rf"
        )
        await posiciones.fijar_infra(
            tx, "REP-01", incidente_id=inc, modo="manual", lat=-33.55, lon=-70.868, ts=t(24), perfil="operador_rf"
        )
        await tx.execute(
            "INSERT INTO cuerpo (id, nombre, sigla, comuna, region, color_institucional, zona_utm) "
            "VALUES (1, 'Cuerpo de Bomberos de Prueba', 'CBP', 'Peñaflor', 'Metropolitana', '#B91C1C', '19S')"
        )
        await tx.execute(
            "INSERT OR IGNORE INTO companias (id, nombre, nombre_corto, color_hex, rango_inicio, rango_fin, codigo) "
            "VALUES (3, '3ª Compañía', '3ª Cía', '#38BDF8', 310, 399, '3')"
        )
        await tx.execute(
            "INSERT OR IGNORE INTO especialidades (nombre, abreviatura, mostrar_en_filtro) "
            "VALUES ('GTO Forestal', 'GTO', 1)"
        )
        await tx.execute(
            "INSERT INTO voluntarios (numero_servicio, nombre, compania_id, rango, clave_radial, especialidades) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (301, "Voluntario 11", 3, "Capitán", "43", '["GTO Forestal"]'),
        )


async def foto(c: aiosqlite.Connection, tablas: dict[str, list[str]] | None = None) -> dict[str, list[tuple]]:
    """Todas las filas de cada tabla, con las columnas dadas (por defecto, las actuales)."""
    if tablas is None:
        tablas = {nombre: await columnas(c, nombre) for nombre in TABLAS_ACTUALES}
    resultado = {}
    for nombre, cols in tablas.items():
        async with c.execute(f"SELECT {', '.join(cols)} FROM {nombre} ORDER BY rowid") as cur:
            resultado[nombre] = [tuple(f) for f in await cur.fetchall()]
    return resultado


async def columnas(c: aiosqlite.Connection, tabla: str) -> list[str]:
    async with c.execute(f"PRAGMA table_info({tabla})") as cur:
        return [f["name"] for f in await cur.fetchall()]
