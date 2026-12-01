"""Carga de config/parametros.toml (tabla 4.1 de la ERS).

Los parámetros solo se leen desde ese archivo: el código nunca repite sus números.
La carga es estricta: si falta una clave o sobra una desconocida, falla al arrancar,
para que un error de tipeo no deje un parámetro con un valor implícito.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any, get_type_hints

RAIZ_REPO = Path(__file__).resolve().parents[2]
RUTA_PARAMETROS = RAIZ_REPO / "config" / "parametros.toml"
RUTA_WEB_DIST = RAIZ_REPO / "web" / "dist"
# La BD vive en data/, ignorada por git: guarda datos personales de voluntarios (SIS-DAT-04).
RUTA_BD = RAIZ_REPO / "data" / "lora_beacon.db"


class ErrorConfig(ValueError):
    """El archivo de parámetros no calza con lo esperado."""


@dataclass(frozen=True)
class Estados:
    t_latido_s: int
    t_reposo_s: int
    t_min_s: int
    d_mov_m: int
    t_inmovil_s: int
    t_mayday_s: int
    t_cancel_s: int
    t_bloqueo_s: int
    t_tel_wearable_s: int
    t_tel_repetidor_s: int
    u_term_c: int
    b_baja_pct: int


@dataclass(frozen=True)
class Radio:
    u_canal_pct: int
    eirp_max_dbm: int
    m_desv_db: int
    m_obst_db: list[int]


@dataclass(frozen=True)
class Incidente:
    n_bomberos: int
    t_rastro_defecto: str
    t_rastro_opciones: list[str]


@dataclass(frozen=True)
class V3:
    r_uwb_m: int


@dataclass(frozen=True)
class Geo:
    zona_utm: int
    hemisferio: str


@dataclass(frozen=True)
class Servidor:
    host: str
    puerto: int


@dataclass(frozen=True)
class Parametros:
    estados: Estados
    radio: Radio
    incidente: Incidente
    v3: V3
    geo: Geo
    servidor: Servidor


def _seccion[T](cls: type[T], nombre: str, datos: dict[str, Any]) -> T:
    if not isinstance(datos, dict):
        raise ErrorConfig(f"[{nombre}] debe ser una tabla")
    tipos = get_type_hints(cls)
    esperadas = {f.name for f in fields(cls)}  # type: ignore[arg-type]
    faltan = esperadas - datos.keys()
    sobran = datos.keys() - esperadas
    if faltan:
        raise ErrorConfig(f"[{nombre}] faltan claves: {sorted(faltan)}")
    if sobran:
        raise ErrorConfig(f"[{nombre}] claves desconocidas: {sorted(sobran)}")
    for clave, valor in datos.items():
        tipo = tipos[clave]
        base = getattr(tipo, "__origin__", tipo)
        # bool es subclase de int en Python: no se acepta true/false donde va un número.
        if isinstance(valor, bool) or not isinstance(valor, base):
            raise ErrorConfig(f"[{nombre}] {clave} debe ser {tipo}, no {type(valor).__name__}")
    return cls(**datos)


def cargar(ruta: Path = RUTA_PARAMETROS) -> Parametros:
    """Lee y valida el archivo de parámetros."""
    with ruta.open("rb") as f:
        crudo = tomllib.load(f)

    secciones = {f.name: f.type for f in fields(Parametros)}
    sobran = crudo.keys() - secciones.keys()
    if sobran:
        raise ErrorConfig(f"secciones desconocidas: {sorted(sobran)}")
    tipos = get_type_hints(Parametros)
    valores = {}
    for nombre in secciones:
        if nombre not in crudo:
            raise ErrorConfig(f"falta la sección [{nombre}]")
        valores[nombre] = _seccion(tipos[nombre], nombre, crudo[nombre])
    p = Parametros(**valores)

    if p.incidente.t_rastro_defecto not in p.incidente.t_rastro_opciones:
        raise ErrorConfig("t_rastro_defecto debe estar entre t_rastro_opciones")
    if p.geo.hemisferio not in ("N", "S"):
        raise ErrorConfig('hemisferio debe ser "N" o "S"')
    if not 1 <= p.geo.zona_utm <= 60:
        raise ErrorConfig("zona_utm debe estar entre 1 y 60")
    return p
