"""Mapa sintético para las pruebas de la interfaz (P6): una zona sin datos reales, sin internet.

Escribe `<zona>.base.pmtiles` (teselas vectoriales mínimas: solo la tierra), `<zona>.terreno.pmtiles` (relieve
terrarium de 512 px: una ladera que sube hacia el este, para que haya curvas de nivel y sombreado),
`<zona>.satelite.pmtiles` (D87: teselas PNG de 256 px en damero, en lugar de una imagen) y `<zona>.json`, alrededor del escenario simulado (puesto de mando de la maqueta, UTM 19H). Así las
pruebas recorren el camino completo (lista de zonas, peticiones Range, MapLibre, curvas) sin
depender de un mapa descargado. Para un mapa real, ver `generar_mapa.py`.

Uso, desde la raíz del repositorio:

    uv run --project server python scripts/mapa_sintetico.py --salida data/mapas-prueba
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import zlib
from pathlib import Path

import utm

from lora_beacon import config
from lora_beacon.geo.pmtiles import escribir
from lora_beacon.ingest import escenario_maqueta as esc

MEDIO_LADO_M = 3000  # recuadro de 6 × 6 km alrededor del PM del escenario
ZOOMS_BASE = range(0, 15)
ZOOMS_TERRENO = range(0, 13)
ZOOMS_SATELITE = range(8, 15)
LADO_PX = 512
LADO_SATELITE_PX = 256
# Dos tonos de tierra para el damero de la capa satelital: se nota si la vista cambió.
TONOS_SATELITE = (bytes((120, 98, 70)), bytes((88, 110, 72)))
ALTURA_BASE_M = 400.0
PENDIENTE_M_POR_GRADO = 20_000.0  # 200 m cada 0,01° de longitud (~930 m): una curva cada ~90 m a 20 m
ALTURA_MAXIMA_M = 6000.0  # en zooms bajos la tesela cubre medio planeta: la ladera se recorta


def tesela(lon: float, lat: float, z: int) -> tuple[int, int]:
    n = 2**z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return min(x, n - 1), min(y, n - 1)


def teselas_del_recuadro(oeste: float, sur: float, este: float, norte: float, z: int):
    x0, y0 = tesela(oeste, norte, z)
    x1, y1 = tesela(este, sur, z)
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            yield z, x, y


def _varint(n: int) -> bytes:
    r = bytearray()
    while n > 0x7F:
        r.append((n & 0x7F) | 0x80)
        n >>= 7
    r.append(n)
    return bytes(r)


def _campo(numero: int, datos: bytes) -> bytes:
    """Campo protobuf de largo variable (tipo 2)."""
    return _varint(numero << 3 | 2) + _varint(len(datos)) + datos


def mvt_tierra(extension: int = 4096) -> bytes:
    """Tesela MVT con una capa "earth" (la del mapa base de Protomaps) y un cuadrado que la cubre.

    Una tesela de 0 bytes no sirve: la librería pmtiles pide un rango vacío y el servidor responde 416.
    Geometría (especificación MVT 2.1): MoveTo(0,0), LineTo de tres lados y ClosePath, en sentido
    horario con el eje y hacia abajo (anillo exterior)."""
    zz = lambda v: (v << 1) ^ (v >> 31)  # noqa: E731 (zigzag)
    geometria = [9, 0, 0, 3 << 3 | 2, zz(extension), 0, 0, zz(extension), zz(-extension), 0, 1 << 3 | 7]
    entidad = _varint(3 << 3) + _varint(3) + _campo(4, b"".join(_varint(v) for v in geometria))  # tipo 3 = polígono
    capa = _varint(15 << 3) + _varint(2) + _campo(1, b"earth") + _campo(2, entidad) + _varint(5 << 3) + _varint(extension)
    return _campo(3, capa)


def png(filas: list[bytes], lado: int = LADO_PX) -> bytes:
    def trozo(tipo: bytes, datos: bytes) -> bytes:
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos))

    crudo = b"".join(b"\0" + f for f in filas)  # filtro 0 en cada fila
    ihdr = struct.pack(">IIBBBBB", lado, lado, 8, 2, 0, 0, 0)  # RGB de 8 bits
    return b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", ihdr) + trozo(b"IDAT", zlib.compress(crudo, 9)) + trozo(b"IEND", b"")


def relieve(z: int, x: int, lon_ref: float) -> bytes:
    """Tesela terrarium: la altura depende solo de la longitud de cada columna (todas las filas iguales)."""
    fila = bytearray()
    for px in range(LADO_PX):
        lon = (x + (px + 0.5) / LADO_PX) / 2**z * 360 - 180
        v = min(ALTURA_MAXIMA_M, max(0.0, ALTURA_BASE_M + (lon - lon_ref) * PENDIENTE_M_POR_GRADO)) + 32768
        fila += bytes((int(v // 256), int(v) % 256, int((v - math.floor(v)) * 256)))
    return png([bytes(fila)] * LADO_PX)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--zona", default="sintetica", help="nombre de la zona (por defecto, sintetica)")
    parser.add_argument("--salida", type=Path, required=True, help="carpeta de salida")
    args = parser.parse_args()

    p = config.cargar()
    norte_hemisferio = p.geo.hemisferio == "N"
    e, n = esc.PM_UTM
    sur, oeste = utm.to_latlon(e - MEDIO_LADO_M, n - MEDIO_LADO_M, p.geo.zona_utm, northern=norte_hemisferio)
    norte, este = utm.to_latlon(e + MEDIO_LADO_M, n + MEDIO_LADO_M, p.geo.zona_utm, northern=norte_hemisferio)
    limites = (float(oeste), float(sur), float(este), float(norte))
    lon_ref = (limites[0] + limites[2]) / 2

    args.salida.mkdir(parents=True, exist_ok=True)
    tierra = mvt_tierra()
    base = {t: tierra for z in ZOOMS_BASE for t in teselas_del_recuadro(*limites, z)}
    escribir(args.salida / f"{args.zona}.base.pmtiles", base, tipo_tesela="mvt", limites=limites)
    terreno = {t: relieve(t[0], t[1], lon_ref) for z in ZOOMS_TERRENO for t in teselas_del_recuadro(*limites, z)}
    escribir(args.salida / f"{args.zona}.terreno.pmtiles", terreno, tipo_tesela="png", limites=limites)
    # Damero: dos contenidos por zoom (se guardan una vez cada uno).
    tonos = [png([t * LADO_SATELITE_PX] * LADO_SATELITE_PX, LADO_SATELITE_PX) for t in TONOS_SATELITE]
    satelite = {t: tonos[(t[1] + t[2]) % 2] for z in ZOOMS_SATELITE for t in teselas_del_recuadro(*limites, z)}
    escribir(args.salida / f"{args.zona}.satelite.pmtiles", satelite, tipo_tesela="png", limites=limites)
    meta = {
        "zona": args.zona,
        "nombre": "Mapa sintético (pruebas)",
        "generado": None,
        "terreno": {"codificacion": "terrarium", "tamano_tesela": LADO_PX},
        "atribucion": ["Mapa sintético de prueba, sin datos reales"],
    }
    (args.salida / f"{args.zona}.json").write_text(json.dumps(meta, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"listo: {args.zona} en {args.salida} ({len(base)} teselas base, {len(terreno)} de relieve, {len(satelite)} satelitales)")


if __name__ == "__main__":
    main()
