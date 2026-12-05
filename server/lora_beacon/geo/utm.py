"""Latitud y longitud WGS-84 → UTM WGS-84 (D36, SIS-UBI-07).

Dentro del sistema las posiciones van en lat/lon; la UTM se calcula solo al mostrar y exportar. La
zona y el hemisferio son parámetros ([geo] de config/parametros.toml, PROVISORIO hasta validarlos
con el GTO): se fuerza esa zona aunque una posición caiga en la vecina, para que todas las
coordenadas de un incidente estén en la misma grilla. La cantidad de dígitos que se muestran
también espera al GTO, así que aquí se entrega el metro completo y la interfaz decide cómo
abreviarlo.
"""

from __future__ import annotations

from dataclasses import dataclass

import utm as _utm


@dataclass(frozen=True)
class Utm:
    zona: int
    letra: str  # banda de latitud (por ejemplo, "H" en la zona central de Chile)
    este: int  # metros
    norte: int  # metros


def a_utm(lat: float, lon: float, zona: int | None, hemisferio: str) -> Utm:
    if zona is None:
        este, norte, numero, _ = _utm.from_latlon(lat, lon, force_northern=hemisferio == "N")
    else:
        este, norte, numero, _ = _utm.from_latlon(lat, lon, force_zone_number=zona, force_northern=hemisferio == "N")
    # Con el hemisferio forzado, la librería no entrega la banda: se calcula desde la latitud.
    letra = _utm.latitude_to_zone_letter(lat) or "?"
    return Utm(zona=numero, letra=letra, este=round(float(este)), norte=round(float(norte)))


def centroide(posiciones: list[tuple[float, float]]) -> tuple[float, float] | None:
    """Promedio simple de posiciones cercanas (zona aproximada de una cuadrilla, D59). Para los
    pocos cientos de metros de un sector forestal, el promedio de lat/lon basta."""
    if not posiciones:
        return None
    return sum(p[0] for p in posiciones) / len(posiciones), sum(p[1] for p in posiciones) / len(posiciones)
