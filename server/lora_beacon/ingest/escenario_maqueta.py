"""Escenario de la maqueta (artifacts/maqueta-ci-referencia.html, eliminada tras P5; sigue en el
historial de git) como datos para el simulador.

Los nombres son ficticios (los de la maqueta). Las posiciones son las UTM de la maqueta (zona 19,
hemisferio sur; PROVISORIO hasta fijar la zona con el GTO, D36), trasladadas para que el PM quede en
Las Violetas, Padre Hurtado (la zona de prueba de SW-UI-04): se conserva la geometría de la maqueta y
el escenario cae dentro del mapa `padre-hurtado`. Describen el instante t0, la "hora de la foto": incidente abierto hace 3 h 12 (11:20 → 14:32), C3 pasó T_zona, J. Soto en mayday desde las
14:30, V. Morales inmóvil desde las 14:28, N. Silva sin reportar hace 240 s y C. Vera con batería
baja. LB-21 (C. Mendoza) está registrado pero sin enlazar: llega tarde (SW-ASG-05).

Los valores de este módulo describen la escena, no son parámetros del sistema: los tiempos del
protocolo (T_latido, T_tel, T_mín, T_reposo, D_mov, T_inmóvil) salen de config/parametros.toml.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- Incidente ------------------------------------------------------------------------------

NOMBRE_INCIDENTE = "Forestal · Sector cerro norte"
TIPO_INCIDENTE = "forestal"
MODO_SOMBRA = True
T_ZONA_MIN = 180  # la maqueta alerta la rotación a las 3 h
T_RASTRO = "30m"
TRANSCURRIDO_S = 11_520  # 3 h 12 desde la apertura hasta t0
ENLACE_TRAS_APERTURA_S = 120  # 11:22: enlace de los 20 wearables (A12: la llegada es el primer paquete)
# Puesto de mando: al sur del Camino Las Violetas, en el poniente de Padre Hurtado (-33,5520,
# -70,8700), con los cerros al norte. Ubicado con los nombres de OpenStreetMap del mapa offline.
PM_UTM = (326_400.0, 6_285_950.0)
_PM_MAQUETA = (344_830.0, 6_312_255.0)


def _aqui(e: float, n: float) -> tuple[float, float]:
    """Coordenada de la maqueta trasladada junto con el PM (misma distancia y rumbo al PM)."""
    return (e - _PM_MAQUETA[0] + PM_UTM[0], n - _PM_MAQUETA[1] + PM_UTM[1])


# --- Movimiento simulado --------------------------------------------------------------------

VELOCIDAD_TRASLADO_M_S = 1.6  # caminata rápida entre el PM y el sector de trabajo
VELOCIDAD_PATRULLA_M_S = 0.55  # referencia de desplazamiento dinámico en el sector
RADIO_TRABAJO_INCIDENTE_M = 32.0  # movimientos pequeños y dinámicos trabajando en el incidente
RADIO_DESCANSO_PM_M = 18.0  # movimientos pequeños y dinámicos descansando/preparándose en el PM
DESCARGA_WEARABLE_PCT_H = 4.0
DESCARGA_REPETIDOR_PCT_H = 2.0
CANAL_PCT = 14.2  # uso del canal que muestra la maqueta (A16 lo reemplaza por el medido)
AIRE_TX_PCT = 1.1
ALTITUD_M = 400.0  # el valle al sur del Camino Las Violetas


@dataclass(frozen=True)
class CuadrillaSim:
    codigo: str
    tarea: str
    desplegada_s: int | None  # tiempo desde su despliegue (D56) hasta t0; None = replegada en PM
    lider: str  # etiqueta del equipo del líder
    sector_utm: tuple[float, float]  # centro del sector de trabajo en el incidente


@dataclass(frozen=True)
class BomberoSim:
    etiqueta: str
    nombre: str
    cuadrilla: str | None  # None: "Sin asignar · en PM"
    utm: tuple[float, float]  # posición en t0
    latido_hace_s: int  # edad del último latido en t0
    bat_pct: int  # en t0
    temp_c: float
    rssi: int
    snr: float
    hops: int
    patrulla_m: float  # radio del desplazamiento en el sector (0 = sin desplazarse)


@dataclass(frozen=True)
class InfraSim:
    etiqueta: str
    tipo: str  # "repetidor" o "gateway"
    nombre: str
    utm: tuple[float, float]
    latido_hace_s: int
    bat_pct: int  # 101 = alimentación externa (Meshtastic; PV)
    rssi: int | None  # None: el gateway recibe sus propios paquetes por USB, sin radio
    snr: float | None
    hops: int


# Sectores del incidente para cuadrillas nuevas creadas durante el demo.
SECTORES_INCIDENTE_UTM: tuple[tuple[float, float], ...] = (
    _aqui(344_780, 6_312_560),  # flanco noroeste
    _aqui(345_120, 6_312_620),  # flanco noreste
    _aqui(345_260, 6_312_280),  # quebrada sureste
    _aqui(344_720, 6_312_140),  # flanco suroeste
    _aqui(344_980, 6_312_450),  # foco central
)

# Al inicio del demo: 2 cuadrillas desplegadas (C2, C3), 2 replegadas en PM (C1, C4)
# y 5 bomberos sin cuadrilla en el PM (LB-05, LB-14, LB-18, LB-19, LB-20).
CUADRILLAS = (
    CuadrillaSim("C1", "Línea de contención norte", None, "LB-01", _aqui(344_965, 6_312_670)),
    CuadrillaSim("C2", "Liquidación quebrada este", 9_600, "LB-06", _aqui(345_225, 6_312_470)),
    CuadrillaSim("C3", "Cortafuego sur", 11_100, "LB-10", _aqui(345_140, 6_312_115)),
    CuadrillaSim("C4", "Vigía y patrullaje oeste", None, "LB-15", _aqui(344_600, 6_312_380)),
)

BOMBEROS = (
    BomberoSim("LB-01", "P. Rojas", "C1", _aqui(344_920, 6_312_690), 12, 88, 36, -84, 7.5, 1, 30),
    BomberoSim("LB-02", "M. Díaz", "C1", _aqui(344_985, 6_312_660), 25, 85, 37, -86, 6.8, 1, 30),
    BomberoSim("LB-03", "F. Muñoz", "C1", _aqui(345_040, 6_312_710), 40, 79, 38, -89, 5.2, 1, 30),
    BomberoSim("LB-04", "C. Vera", "C1", _aqui(344_955, 6_312_625), 18, 16, 37, -85, 7.0, 1, 30),
    BomberoSim("LB-05", "A. Pérez", None, _aqui(344_815, 6_312_270), 31, 82, 30, -64, 11.2, 0, 28),
    BomberoSim("LB-06", "J. Soto", "C2", _aqui(345_210, 6_312_480), 20, 76, 44, -94, 3.5, 2, 32),
    BomberoSim("LB-07", "D. Castro", "C2", _aqui(345_175, 6_312_455), 15, 81, 41, -91, 4.8, 2, 32),
    BomberoSim("LB-08", "L. Torres", "C2", _aqui(345_245, 6_312_425), 22, 78, 40, -92, 4.2, 2, 32),
    BomberoSim("LB-09", "R. Fuentes", "C2", _aqui(345_280, 6_312_515), 50, 74, 39, -96, 2.5, 2, 32),
    BomberoSim("LB-10", "S. Reyes", "C3", _aqui(345_110, 6_312_140), 10, 68, 42, -88, 5.5, 1, 32),
    BomberoSim("LB-11", "V. Morales", "C3", _aqui(345_165, 6_312_110), 28, 64, 43, -90, 4.9, 1, 32),
    BomberoSim("LB-12", "N. Silva", "C3", _aqui(345_225, 6_312_080), 240, 61, 40, -104, -2.0, 2, 32),
    BomberoSim("LB-13", "T. Contreras", "C3", _aqui(345_075, 6_312_090), 35, 70, 41, -87, 6.0, 1, 32),
    BomberoSim("LB-14", "G. Sepúlveda", None, _aqui(344_845, 6_312_275), 19, 72, 30, -63, 11.4, 0, 28),
    BomberoSim("LB-15", "B. Araya", "C4", _aqui(344_610, 6_312_410), 14, 92, 34, -79, 9.2, 1, 35),
    BomberoSim("LB-16", "H. Rojas", "C4", _aqui(344_565, 6_312_350), 44, 90, 35, -82, 8.1, 1, 35),
    BomberoSim("LB-17", "E. Gómez", "C4", _aqui(344_635, 6_312_310), 21, 91, 34, -80, 8.8, 1, 35),
    BomberoSim("LB-18", "K. Flores", None, _aqui(344_865, 6_312_245), 33, 89, 29, -65, 11.0, 0, 28),
    BomberoSim("LB-19", "I. Navarro", None, _aqui(344_810, 6_312_235), 9, 98, 29, -62, 12.0, 0, 28),
    BomberoSim("LB-20", "O. Bravo", None, _aqui(344_850, 6_312_230), 11, 97, 29, -64, 11.5, 0, 28),
)

INFRAESTRUCTURA = (
    InfraSim("REP-01", "repetidor", "Repetidor Carro B-4", _aqui(344_820, 6_312_290), 7, 101, -68, 11.2, 0),
    InfraSim("REP-02", "repetidor", "Repetidor Trípode Loma Alta", _aqui(345_060, 6_312_390), 33, 84, -79, 8.6, 0),
    InfraSim("GW-01", "gateway", "Gateway PM", PM_UTM, 5, 101, None, None, 0),
)

# Situaciones a la hora de la foto (segundos antes de t0).
MAYDAY = ("LB-06", 120)  # 14:30
INMOVIL = ("LB-11", 240)  # 14:28: aviso de inmovilidad (dejó de moverse T_inmóvil antes)
SIN_REPORTE = "LB-12"  # no envía nada después de su último latido

# Llega tarde y sin enlazar (SW-ASG-05; maqueta: "+ Llega nodo 'Sin enlazar'").
TARDIO = BomberoSim("LB-21", "C. Mendoza", None, _aqui(344_840, 6_312_245), 0, 14, 30, -65, 11.0, 0, 0)

# Nodo que no está registrado (D47; docs/protocolo-nodo-no-identificado.md usa !0badcafe).
NO_IDENTIFICADO_NODE_ID = 0x0BAD_CAFE
NO_IDENTIFICADO_UTM = _aqui(345_190, 6_312_500)


@dataclass(frozen=True)
class EscenaDemo:
    """Ubicación y nombre del incidente de una escena del modo --demo."""

    clave: str
    nombre_incidente: str
    pm_utm: tuple[float, float]
    altitud_m: float


ESCENA_POR_DEFECTO = "padre-hurtado"

ESCENAS_DEMO: dict[str, EscenaDemo] = {
    "padre-hurtado": EscenaDemo(
        clave="padre-hurtado",
        nombre_incidente=NOMBRE_INCIDENTE,
        pm_utm=PM_UTM,
        altitud_m=ALTITUD_M,
    ),
    # Sector Pelvín / cerros al poniente de Peñaflor (~-33.608, -70.920): interfaz forestal con cerros y quebradas.
    "penaflor": EscenaDemo(
        clave="penaflor",
        nombre_incidente="Forestal · Sector Pelvín, Peñaflor",
        pm_utm=(321_870.0, 6_279_650.0),
        altitud_m=390.0,
    ),
}


def node_id_de(etiqueta: str) -> int:
    """node_id ficticio y estable por etiqueta: LB-nn → 0x1B0000nn, REP-nn → 0x1B0001nn, GW → 0x1B000201."""
    prefijo, numero = etiqueta.split("-")
    base = {"LB": 0x1B00_0000, "REP": 0x1B00_0100, "GW": 0x1B00_0200}[prefijo]
    return base + int(numero)
