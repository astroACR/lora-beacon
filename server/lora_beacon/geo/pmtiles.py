"""Formato PMTiles v3 (https://github.com/protomaps/PMTiles/blob/main/spec/v3/spec.md).

El servidor no lee teselas: sirve el archivo entero con peticiones Range y la interfaz las lee con la
librería `pmtiles` (D39). Aquí solo se lee la cabecera, para que `GET /api/mapas` diga qué zona
cubre cada archivo, su tipo de tesela y sus zooms, sin cargarlo.

`escribir` arma un archivo mínimo (un solo directorio, sin comprimir). No se usa en operación: lo usan
las pruebas, `scripts/mapa_sintetico.py` (un mapa sin descargar datos) y `scripts/generar_satelite.py`
(la capa satelital, D87: unos cientos de teselas por zona, que caben en el directorio raíz).
"""

from __future__ import annotations

import json
import struct
from dataclasses import dataclass
from pathlib import Path

MAGIA = b"PMTiles"
VERSION = 3
LARGO_CABECERA = 127
# Cabecera: magia, versión, 11 enteros de 64 bits (desplazamientos, largos y conteos), 6 bytes
# (agrupado, compresiones, tipo de tesela y zooms) y 5 enteros de 32 bits más el zoom central.
_FORMATO = "<7sB11QBBBBBBiiiiBii"
assert struct.calcsize(_FORMATO) == LARGO_CABECERA

# La especificación exige que la cabecera y el directorio raíz quepan en los primeros 16 KiB.
MAXIMO_RAIZ = 16_384
TIPOS_TESELA = {0: "desconocido", 1: "mvt", 2: "png", 3: "jpeg", 4: "webp", 5: "avif"}
_SIN_COMPRESION = 1


class ErrorPmtiles(ValueError):
    """El archivo no es un PMTiles v3 válido."""


@dataclass(frozen=True)
class Cabecera:
    tipo_tesela: str
    min_zoom: int
    max_zoom: int
    oeste: float  # grados
    sur: float
    este: float
    norte: float


def leer_cabecera(ruta: Path) -> Cabecera:
    with ruta.open("rb") as f:
        crudo = f.read(LARGO_CABECERA)
    if len(crudo) < LARGO_CABECERA or crudo[:7] != MAGIA:
        raise ErrorPmtiles(f"{ruta.name}: no es un archivo PMTiles")
    c = struct.unpack(_FORMATO, crudo)
    if c[1] != VERSION:
        raise ErrorPmtiles(f"{ruta.name}: PMTiles versión {c[1]}; se espera la {VERSION}")
    tipo, zmin, zmax, oeste, sur, este, norte = c[16:23]
    if zmin > zmax or oeste >= este or sur >= norte:
        raise ErrorPmtiles(f"{ruta.name}: cabecera con zooms o límites inválidos")
    return Cabecera(TIPOS_TESELA.get(tipo, "desconocido"), zmin, zmax, oeste / 1e7, sur / 1e7, este / 1e7, norte / 1e7)


# --- Escritura mínima (pruebas) -------------------------------------------------------------


def id_tesela(z: int, x: int, y: int) -> int:
    """Id de la tesela: las de zooms menores primero y, dentro del zoom, en orden de Hilbert."""
    acumulado = ((1 << (2 * z)) - 1) // 3  # suma de 4^i para i < z
    d = 0
    s = (1 << z) // 2
    while s > 0:
        rx = 1 if x & s else 0
        ry = 1 if y & s else 0
        d += s * s * ((3 * rx) ^ ry)
        if ry == 0:
            if rx == 1:
                x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        s //= 2
    return acumulado + d


def _varint(n: int) -> bytes:
    r = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            r.append(b | 0x80)
        else:
            r.append(b)
            return bytes(r)


def escribir(
    ruta: Path,
    teselas: dict[tuple[int, int, int], bytes],
    *,
    tipo_tesela: str,
    limites: tuple[float, float, float, float],  # oeste, sur, este, norte
    metadatos: dict | None = None,
) -> None:
    if not teselas:
        raise ErrorPmtiles("un PMTiles necesita al menos una tesela")
    tipo = next(k for k, v in TIPOS_TESELA.items() if v == tipo_tesela)
    orden = sorted((id_tesela(*zxy), datos) for zxy, datos in teselas.items())
    # Un contenido repetido se guarda una vez y sus teselas apuntan al mismo lugar (como en la
    # especificación): la cabecera cuenta los contenidos distintos aparte de las teselas.
    contenidos: dict[bytes, int] = {}
    datos = bytearray()
    ids, largos, desplazamientos = [], [], []
    for tid, d in orden:
        if d not in contenidos:
            contenidos[d] = len(datos)
            datos += d
        ids.append(tid)
        largos.append(len(d))
        desplazamientos.append(contenidos[d])
    directorio = bytearray(_varint(len(orden)))
    anterior = 0
    for tid in ids:
        directorio += _varint(tid - anterior)
        anterior = tid
    directorio += b"".join(_varint(1) for _ in ids)  # una tesela por entrada
    directorio += b"".join(_varint(n) for n in largos)
    # 0 = contigua a la anterior; si no, desplazamiento + 1 (la primera siempre lleva el suyo).
    for i, d in enumerate(desplazamientos):
        contigua = i > 0 and d == desplazamientos[i - 1] + largos[i - 1]
        directorio += _varint(0 if contigua else d + 1)
    if LARGO_CABECERA + len(directorio) > MAXIMO_RAIZ:
        raise ErrorPmtiles(f"{len(orden)} teselas no caben en un solo directorio: achica el recuadro o los zooms")
    meta = json.dumps(metadatos or {}).encode()

    zooms = [z for z, _, _ in teselas]
    oeste, sur, este, norte = limites
    inicio_dir = LARGO_CABECERA
    inicio_meta = inicio_dir + len(directorio)
    inicio_datos = inicio_meta + len(meta)
    cabecera = struct.pack(
        _FORMATO,
        MAGIA,
        VERSION,
        inicio_dir,
        len(directorio),
        inicio_meta,
        len(meta),
        inicio_datos,  # sin directorios hoja
        0,
        inicio_datos,
        len(datos),
        len(orden),
        len(orden),
        len(contenidos),
        1,  # agrupado: las teselas van en el orden de sus ids
        _SIN_COMPRESION,
        _SIN_COMPRESION,
        tipo,
        min(zooms),
        max(zooms),
        round(oeste * 1e7),
        round(sur * 1e7),
        round(este * 1e7),
        round(norte * 1e7),
        min(zooms),
        round((oeste + este) / 2 * 1e7),
        round((sur + norte) / 2 * 1e7),
    )
    ruta.write_bytes(cabecera + bytes(directorio) + meta + bytes(datos))
