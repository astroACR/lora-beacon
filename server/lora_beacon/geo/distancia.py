"""Distancia entre dos posiciones WGS-84 (fórmula del haversine sobre una esfera).

Para las distancias del motor (D_mov = 12 m, regla E4) el error de la esfera frente al elipsoide
(menos de 0,5 %) es despreciable. Inf.
"""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt

# Radio medio de la Tierra (IUGG), en metros.
RADIO_TIERRA_M = 6_371_008.8


def distancia_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    f1, f2 = radians(lat1), radians(lat2)
    df, dl = f2 - f1, radians(lon2 - lon1)
    h = sin(df / 2) ** 2 + cos(f1) * cos(f2) * sin(dl / 2) ** 2
    return 2 * RADIO_TIERRA_M * asin(sqrt(h))
