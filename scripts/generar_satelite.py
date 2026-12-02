"""Genera la capa satelital offline de una zona (D87): `<zona>.satelite.pmtiles` en maps/.

Se corre ANTES del incidente, con internet, igual que `generar_mapa.py` (en operación el servidor solo
lee el archivo y nada sale de la red local).

* Imagen: Sentinel-2 L2A, color verdadero ("visual", 10 m), de los COG públicos de AWS Open Data
  (catálogo STAC Earth Search). Elige las escenas con menos nubes del período y, si una no cubre toda la
  zona, completa con la siguiente.
* Licencia: datos de Copernicus Sentinel, de acceso libre, completo y abierto; se pueden reproducir,
  distribuir y modificar con el aviso "Contains modified Copernicus Sentinel data [año]" (aviso legal
  de la Comisión Europea, Reglamento Delegado 1159/2013; verificado el 02-12-2026).
* Teselas WebP de 256 px en Web Mercator, zoom 8 a 14 (en el zoom 14 un píxel mide ~8 m a la latitud
  de Santiago: más zoom no agrega detalle a una imagen de 10 m; la interfaz la amplía sola).
* Agrega la capa y su atribución a `<zona>.json` (lo crea `generar_mapa.py`, que da el recuadro).

Requiere rasterio (con GDAL incluido) y Pillow, solo para este script: no son dependencias del servidor.

Uso, desde la raíz del repositorio (después de `generar_mapa.py` para la misma zona):

    uv run --project server --with rasterio --with pillow python scripts/generar_satelite.py --zona padre-hurtado
"""

from __future__ import annotations

import argparse
import io
import json
import math
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

try:
    import numpy as np
    import rasterio
    from PIL import Image
    from rasterio.transform import from_origin
    from rasterio.warp import Resampling, reproject
except ImportError:
    sys.exit("faltan rasterio y Pillow: corre el script con `uv run --project server --with rasterio --with pillow ...`")

from lora_beacon import config
from lora_beacon.geo.pmtiles import escribir, leer_cabecera

URL_STAC = "https://earth-search.aws.element84.com/v1/search"
COLECCION = "sentinel-2-l2a"
ACTIVO = "visual"  # color verdadero (TCI), 8 bits, 10 m
AGENTE = "generador-de-mapas-offline/1.0"  # genérico, sin datos del usuario ni del proyecto
NUBES_MAX_PCT = 5.0
MESES = 12
MIN_ZOOM = 8
MAX_ZOOM = 14
LADO_PX = 256
CALIDAD_WEBP = 80
# Más grande que esto, la imagen del zoom 14 no cabe cómoda en memoria ni el directorio en 16 KiB.
LADO_MAXIMO_GRADOS = 0.4
RADIO_TIERRA_M = 6_378_137.0
ORIGEN_M = math.pi * RADIO_TIERRA_M


def recuadro(texto: str) -> tuple[float, float, float, float]:
    try:
        oeste, sur, este, norte = (float(v) for v in texto.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("se esperan 4 números: oeste,sur,este,norte") from None
    if not (-180 <= oeste < este <= 180 and -85 <= sur < norte <= 85):
        raise argparse.ArgumentTypeError("límites fuera de rango o invertidos (oeste < este, sur < norte)")
    return oeste, sur, este, norte


def tesela(lon: float, lat: float, z: int) -> tuple[int, int]:
    n = 2**z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return min(max(x, 0), n - 1), min(max(y, 0), n - 1)


def buscar(bbox: tuple[float, ...], desde: date, hasta: date, nubes: float) -> list[dict]:
    """Escenas del período con menos de `nubes` % de nubes, de menos a más nubladas (y de la más nueva
    a la más vieja entre iguales)."""
    cuerpo = {
        "collections": [COLECCION],
        "bbox": list(bbox),
        "datetime": f"{desde.isoformat()}T00:00:00Z/{hasta.isoformat()}T23:59:59Z",
        "query": {"eo:cloud_cover": {"lt": nubes}},
        "limit": 100,
    }
    pedido = urllib.request.Request(
        URL_STAC, data=json.dumps(cuerpo).encode(), method="POST", headers={"Content-Type": "application/json", "User-Agent": AGENTE}
    )
    with urllib.request.urlopen(pedido, timeout=60) as r:
        escenas = [e for e in json.load(r).get("features", []) if ACTIVO in e.get("assets", {})]
    escenas.sort(key=lambda e: (e["properties"].get("eo:cloud_cover", 100), -_fecha(e).toordinal()))
    return escenas


def _fecha(escena: dict) -> date:
    return date.fromisoformat(escena["properties"]["datetime"][:10])


def mosaico(escenas: list[dict], z: int, x0: int, y0: int, x1: int, y1: int, dentro: tuple[slice, slice]):
    """Imagen RGB del zoom `z` para las teselas x0..x1, y0..y1, en Web Mercator. Cada escena llena lo
    que las anteriores dejaron vacío (0 = sin dato en el TCI); se detiene cuando la zona está completa."""
    lado_m = 2 * ORIGEN_M / 2**z
    res = lado_m / LADO_PX
    ancho, alto = (x1 - x0 + 1) * LADO_PX, (y1 - y0 + 1) * LADO_PX
    transformacion = from_origin(-ORIGEN_M + x0 * lado_m, ORIGEN_M - y0 * lado_m, res, res)
    img = np.zeros((3, alto, ancho), dtype=np.uint8)
    usadas = []
    entorno = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif", "GDAL_HTTP_USERAGENT": AGENTE}
    for escena in escenas:
        vacio = (img == 0).all(axis=0)
        if not vacio[dentro].any():
            break
        href = escena["assets"][ACTIVO]["href"]
        print(f"· {escena['id']} ({escena['properties'].get('eo:cloud_cover', '?')} % de nubes)", flush=True)
        trozo = np.zeros_like(img)
        with rasterio.Env(**entorno), rasterio.open(href) as fuente:
            reproject(
                source=rasterio.band(fuente, [1, 2, 3]),
                destination=trozo,
                dst_transform=transformacion,
                dst_crs="EPSG:3857",
                src_nodata=0,
                dst_nodata=0,
                resampling=Resampling.bilinear,
            )
        nuevo = vacio & (trozo != 0).any(axis=0)
        if nuevo.any():
            img[:, nuevo] = trozo[:, nuevo]
            usadas.append(escena)
    faltante = (img == 0).all(axis=0)[dentro].mean()
    if faltante > 0.01:
        print(f"aviso: {faltante:.0%} de la zona quedó sin imagen (amplía el período o el % de nubes)")
    alfa = np.where((img != 0).any(axis=0), 255, 0).astype(np.uint8)
    return np.dstack([img.transpose(1, 2, 0), alfa]), usadas


def reducir(rgba: np.ndarray, x0: int, y0: int) -> tuple[np.ndarray, int, int]:
    """Un zoom menos: completa a un número par de teselas alineadas y promedia de a 2 × 2 píxeles,
    pesando por la transparencia (el borde sin imagen no oscurece el promedio)."""
    alto, ancho = rgba.shape[:2]
    izq, arriba = (x0 % 2) * LADO_PX, (y0 % 2) * LADO_PX
    der = ((ancho + izq) // LADO_PX % 2) * LADO_PX
    abajo = ((alto + arriba) // LADO_PX % 2) * LADO_PX
    a = np.pad(rgba, ((arriba, abajo), (izq, der), (0, 0))).astype(np.float32)
    a[..., :3] *= a[..., 3:4] / 255  # premultiplicado
    h, w = a.shape[0] // 2, a.shape[1] // 2
    a = a.reshape(h, 2, w, 2, 4).mean(axis=(1, 3))
    alfa = a[..., 3:4]
    a[..., :3] = np.divide(a[..., :3] * 255, alfa, out=np.zeros_like(a[..., :3]), where=alfa > 0)
    return np.clip(a + 0.5, 0, 255).astype(np.uint8), x0 // 2, y0 // 2


def webp(rgba: np.ndarray) -> bytes:
    opaca = bool((rgba[..., 3] == 255).all())
    imagen = Image.fromarray(rgba[..., :3] if opaca else rgba, "RGB" if opaca else "RGBA")
    salida = io.BytesIO()
    imagen.save(salida, "WEBP", quality=CALIDAD_WEBP, method=6)
    return salida.getvalue()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--zona", required=True, help="la zona de generar_mapa.py (padre-hurtado)")
    parser.add_argument("--bbox", type=recuadro, help="oeste,sur,este,norte; por defecto, el de <zona>.json")
    parser.add_argument("--desde", type=date.fromisoformat, help=f"AAAA-MM-DD; por defecto, hace {MESES} meses")
    parser.add_argument("--hasta", type=date.fromisoformat, default=date.today(), help="AAAA-MM-DD; por defecto, hoy")
    parser.add_argument("--nubes", type=float, default=NUBES_MAX_PCT, help=f"%% máximo de nubes por escena (por defecto, {NUBES_MAX_PCT:g})")
    parser.add_argument("--salida", type=Path, default=config.RUTA_MAPAS, help="carpeta de los mapas (por defecto, maps/)")
    args = parser.parse_args()

    ruta_meta = args.salida / f"{args.zona}.json"
    meta = json.loads(ruta_meta.read_text(encoding="utf-8")) if ruta_meta.is_file() else {"zona": args.zona, "nombre": args.zona}
    bbox = args.bbox or (tuple(meta["bbox"]) if "bbox" in meta else None)
    if bbox is None:
        parser.error(f"--bbox: {ruta_meta} no tiene recuadro; córrelo después de generar_mapa.py o indica uno")
    oeste, sur, este, norte = bbox
    if este - oeste > LADO_MAXIMO_GRADOS or norte - sur > LADO_MAXIMO_GRADOS:
        parser.error(f"el recuadro supera {LADO_MAXIMO_GRADOS}° por lado: divide la zona")
    desde = args.desde or args.hasta - timedelta(days=MESES * 30)

    escenas = buscar(bbox, desde, args.hasta, args.nubes)
    if not escenas:
        sys.exit(f"no hay escenas con menos de {args.nubes:g} % de nubes entre {desde} y {args.hasta}")

    x0, y0 = tesela(oeste, norte, MAX_ZOOM)
    x1, y1 = tesela(este, sur, MAX_ZOOM)
    lado_m = 2 * ORIGEN_M / 2**MAX_ZOOM
    res = lado_m / LADO_PX
    a_px = lambda lon, lat: (  # noqa: E731 (píxel del mosaico de una coordenada)
        int((RADIO_TIERRA_M * math.radians(lon) + ORIGEN_M - x0 * lado_m) / res),
        int((ORIGEN_M - RADIO_TIERRA_M * math.asinh(math.tan(math.radians(lat))) - y0 * lado_m) / res),
    )
    (c0, f0), (c1, f1) = a_px(oeste, norte), a_px(este, sur)
    rgba, usadas = mosaico(escenas, MAX_ZOOM, x0, y0, x1, y1, (slice(f0, f1 + 1), slice(c0, c1 + 1)))

    teselas: dict[tuple[int, int, int], bytes] = {}
    for z in range(MAX_ZOOM, MIN_ZOOM - 1, -1):
        tx0, ty0 = tesela(oeste, norte, z)
        tx1, ty1 = tesela(este, sur, z)
        for x in range(tx0, tx1 + 1):
            for y in range(ty0, ty1 + 1):
                c, f = (x - x0) * LADO_PX, (y - y0) * LADO_PX
                trozo = rgba[f : f + LADO_PX, c : c + LADO_PX]
                if trozo.shape[:2] == (LADO_PX, LADO_PX) and trozo[..., 3].any():
                    teselas[(z, x, y)] = webp(trozo)
        if z > MIN_ZOOM:
            rgba, x0, y0 = reducir(rgba, x0, y0)

    destino = args.salida / f"{args.zona}.satelite.pmtiles"
    temporal = destino.with_name(destino.name + ".parcial")
    escribir(temporal, teselas, tipo_tesela="webp", limites=(oeste, sur, este, norte))
    leer_cabecera(temporal)
    temporal.replace(destino)

    fechas = sorted({_fecha(e) for e in usadas})
    anio = max(f.year for f in fechas)
    meta["satelite"] = {
        "origen": URL_STAC,
        "datos": "Copernicus Sentinel-2 L2A, color verdadero (10 m)",
        "escenas": [e["id"] for e in usadas],
        "fechas": [f.isoformat() for f in fechas],
        "licencia": "Copernicus Sentinel data: acceso libre, completo y abierto (Reglamento Delegado UE 1159/2013)",
        "max_zoom": MAX_ZOOM,
    }
    atribucion = [a for a in meta.get("atribucion", []) if "Copernicus Sentinel" not in a]
    meta["atribucion"] = [*atribucion, f"Contains modified Copernicus Sentinel data {anio}"]
    ruta_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"listo: {destino} ({destino.stat().st_size / 1e6:.1f} MB, {len(teselas)} teselas; escenas del {', '.join(map(str, fechas))})")


if __name__ == "__main__":
    main()
