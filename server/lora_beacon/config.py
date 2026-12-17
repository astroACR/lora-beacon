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
# BD del modo demo (--demo): se vuelve a crear en cada arranque con el escenario simulado.
RUTA_BD_DEMO = RAIZ_REPO / "data" / "demo.db"
# Mapas offline (SW-UI-04): <zona>.base.pmtiles, <zona>.terreno.pmtiles y <zona>.json, generados con
# scripts/generar_mapa.py. Los .pmtiles no se versionan (pesan); ver maps/README.md.
RUTA_MAPAS = RAIZ_REPO / "maps"

# SIS-CON-01: SIN REPORTE debe verse "dentro de 5 s". Es un plazo del requisito, no un parámetro
# de la tabla 4.1: acota cada cuánto el motor vuelve a evaluar ([servidor].periodo_evaluacion_s).
PLAZO_SIS_CON_01_S = 5
# SIS-INT-04: la interfaz debe avisar dentro de 5 s que perdió el servidor. La detecta porque deja de
# recibir el pulso del SSE ([servidor].pulso_sse_s); con un pulso cada 2 s como máximo, la interfaz
# puede tolerar un pulso perdido y aun así avisar a tiempo.
PULSO_SSE_MAXIMO_S = 2


class ErrorConfig(ValueError):
    """El archivo de parámetros no calza con lo esperado."""


# T_rastro (tabla 4.1): "30m", "1h", "3h" o "todo". Unidades que acepta el texto de una opción.
_UNIDADES_T_RASTRO = {"m": 60, "h": 3600}
T_RASTRO_TODO = "todo"


def segundos_t_rastro(valor: str) -> int | None:
    """Ventana del recorrido visible (SIS-UBI-03) en segundos; None = todo el incidente."""
    if valor == T_RASTRO_TODO:
        return None
    numero, unidad = valor[:-1], valor[-1:]
    if unidad not in _UNIDADES_T_RASTRO or not numero.isdigit() or int(numero) <= 0:
        raise ErrorConfig(f'T_rastro {valor!r} no es válido: se espera "<n>m", "<n>h" o "{T_RASTRO_TODO}"')
    return int(numero) * _UNIDADES_T_RASTRO[unidad]


@dataclass(frozen=True)
class Estados:
    t_latido_s: int
    k_latido: int
    t_gracia_s: int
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
    rssi_alerta_dbm: int
    modo_normativo_eirp: bool


@dataclass(frozen=True)
class Incidente:
    n_bomberos: int
    t_rastro_defecto: str
    t_rastro_opciones: list[str]
    t_zona_opciones_min: list[int]
    n_min_cuadrilla: int  # D74; bajo el mínimo, aviso sin bloqueo (D80)
    ventana_pista_s: int  # pista automática de un nodo no identificado (D77); fuera de la tabla 4.1
    modo_sombra_defecto: bool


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
    periodo_evaluacion_s: int
    pulso_sse_s: int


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
        if (isinstance(valor, bool) and base is not bool) or not isinstance(valor, base):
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
    for opcion in p.incidente.t_rastro_opciones:
        segundos_t_rastro(opcion)  # falla al arrancar si una opción no se entiende (SIS-UBI-03)
    zonas = p.incidente.t_zona_opciones_min
    if not zonas or any(isinstance(m, bool) or not isinstance(m, int) or m <= 0 for m in zonas) or len(set(zonas)) != len(zonas):
        raise ErrorConfig("t_zona_opciones_min debe ser una lista de minutos enteros, mayores que 0 y sin repetir")
    if p.incidente.n_min_cuadrilla < 1:
        raise ErrorConfig("n_min_cuadrilla debe ser al menos 1 (D74)")
    if p.incidente.ventana_pista_s <= 0:
        raise ErrorConfig("ventana_pista_s debe ser mayor que 0 (D77)")
    if p.geo.hemisferio not in ("N", "S"):
        raise ErrorConfig('hemisferio debe ser "N" o "S"')
    if not 1 <= p.geo.zona_utm <= 60:
        raise ErrorConfig("zona_utm debe estar entre 1 y 60")
    # D42: umbral de SIN REPORTE = K_latido × T_latido + T_gracia.
    if p.estados.t_latido_s <= 0:
        raise ErrorConfig("t_latido_s debe ser mayor que 0")
    if p.estados.k_latido < 1:
        raise ErrorConfig("k_latido debe ser al menos 1 (D42)")
    if p.estados.t_gracia_s < 0:
        raise ErrorConfig("t_gracia_s no puede ser negativo (D42)")
    if not -140 <= p.radio.rssi_alerta_dbm <= -30:
        raise ErrorConfig("rssi_alerta_dbm debe estar entre -140 y -30 dBm (D100)")
    if not 1 <= p.servidor.periodo_evaluacion_s <= PLAZO_SIS_CON_01_S:
        raise ErrorConfig(f"periodo_evaluacion_s debe estar entre 1 y {PLAZO_SIS_CON_01_S} s (SIS-CON-01)")
    if not 1 <= p.servidor.pulso_sse_s <= PULSO_SSE_MAXIMO_S:
        raise ErrorConfig(f"pulso_sse_s debe estar entre 1 y {PULSO_SSE_MAXIMO_S} s (SIS-INT-04)")
    return p
