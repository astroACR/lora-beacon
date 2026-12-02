"""Genera el mapa offline de una zona (SW-UI-04, SW-UI-11): dos archivos PMTiles y sus metadatos en maps/.

Se corre ANTES del incidente, con internet, en la máquina de desarrollo o en la laptop del PM (la
sección 3 de la ERS dice que los mapas se descargan antes de usarlos). En operación, el servidor solo
lee estos archivos: nada sale de la red local.

* `<zona>.base.pmtiles`: recorte del mapa base de Protomaps (OpenStreetMap; caminos, cursos de agua,
  uso de suelo y nombres). Licencia ODbL 1.0: exige atribuir a OpenStreetMap.
* `<zona>.terreno.pmtiles`: recorte del relieve de Mapterhorn (teselas terrarium de 512 px). Para
  Chile, su catálogo usa Copernicus GLO-30 (30 m), con licencia libre y atribución (verificado en
  https://download.mapterhorn.com/attribution.json el 02-12-2026). La interfaz dibuja con él las
  curvas de nivel y el sombreado.
* `<zona>.json`: origen, licencia, atribución, fecha y límites. Lo lee `GET /api/mapas`.

Requiere la herramienta `pmtiles` (go-pmtiles, BSD-3), que recorta un archivo remoto con peticiones
Range sin bajarlo entero: https://github.com/protomaps/go-pmtiles/releases (en Windows,
`go-pmtiles_<versión>_Windows_x86_64.zip`). Pásala con --pmtiles o déjala en el PATH.

Uso, desde la raíz del repositorio:

    uv run --project server python scripts/generar_mapa.py --zona padre-hurtado \\
        --nombre "Padre Hurtado" --bbox=-70.88,-33.63,-70.72,-33.50 --pmtiles C:/herramientas/pmtiles.exe

El recuadro va en grados: oeste, sur, este, norte (WGS-84). Usa `--bbox=` con el signo igual: los
valores negativos se confundirían con opciones.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from datetime import date, timedelta
from pathlib import Path

from lora_beacon import config
from lora_beacon.geo.pmtiles import leer_cabecera

URL_BUILDS = "https://build.protomaps.com/{fecha}.pmtiles"  # se guardan los de la última semana
URL_TERRENO = "https://download.mapterhorn.com/planet.pmtiles"
MAX_ZOOM_BASE = 15  # el máximo del mapa base de Protomaps
MAX_ZOOM_TERRENO = 12  # el máximo de Mapterhorn fuera de las zonas con fuentes nacionales (Chile)
DIAS_BUSQUEDA = 8
# El servidor de builds rechaza (403) el agente por defecto de urllib. Un nombre genérico, sin datos
# del usuario ni del proyecto en uso.
AGENTE = "generador-de-mapas-offline/1.0"
# Un recuadro más grande que esto es casi seguro un error de tipeo (y una descarga enorme).
LADO_MAXIMO_GRADOS = 1.0

ATRIBUCION = [
    "© OpenStreetMap (ODbL)",
    "© Mapterhorn · Copernicus DEM GLO-30 © DLR e.V. 2010-2014 y Airbus 2014-2018, provisto bajo COPERNICUS por la UE y la ESA",
]


def recuadro(texto: str) -> tuple[float, float, float, float]:
    try:
        oeste, sur, este, norte = (float(v) for v in texto.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("se esperan 4 números: oeste,sur,este,norte") from None
    if not (-180 <= oeste < este <= 180 and -85 <= sur < norte <= 85):
        raise argparse.ArgumentTypeError("límites fuera de rango o invertidos (oeste < este, sur < norte)")
    if este - oeste > LADO_MAXIMO_GRADOS or norte - sur > LADO_MAXIMO_GRADOS:
        raise argparse.ArgumentTypeError(f"el recuadro supera {LADO_MAXIMO_GRADOS}° por lado")
    return oeste, sur, este, norte


def build_reciente() -> str:
    """El build diario más reciente que sigue publicado (Protomaps guarda los de la última semana)."""
    hoy = date.today()
    for d in range(DIAS_BUSQUEDA):
        fecha = (hoy - timedelta(days=d)).strftime("%Y%m%d")
        pedido = urllib.request.Request(URL_BUILDS.format(fecha=fecha), method="HEAD", headers={"User-Agent": AGENTE})
        try:
            with urllib.request.urlopen(pedido, timeout=20) as r:
                if r.status == 200:
                    return fecha
        except OSError:
            continue
    sys.exit(f"no se encontró un build de Protomaps de los últimos {DIAS_BUSQUEDA} días; indica uno con --build")


def extraer(pmtiles: str, origen: str, destino: Path, bbox: tuple[float, ...], max_zoom: int) -> None:
    """Recorta a un archivo temporal y lo renombra al final: una descarga cortada nunca deja un mapa
    a medias con el nombre definitivo."""
    temporal = destino.with_name(destino.name + ".parcial")
    temporal.unlink(missing_ok=True)
    caja = ",".join(f"{v:.6f}" for v in bbox)
    orden = [pmtiles, "extract", origen, str(temporal), f"--bbox={caja}", f"--maxzoom={max_zoom}"]
    print("·", " ".join(orden), flush=True)
    subprocess.run(orden, check=True)
    leer_cabecera(temporal)  # falla si el archivo no quedó bien
    temporal.replace(destino)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--zona", required=True, help="nombre corto: minúsculas, números y guiones (padre-hurtado)")
    parser.add_argument("--nombre", help="nombre que muestra la interfaz (por defecto, --zona)")
    parser.add_argument("--bbox", required=True, type=recuadro, help="oeste,sur,este,norte en grados WGS-84")
    parser.add_argument("--pmtiles", default="pmtiles", help="ruta a la herramienta pmtiles (go-pmtiles)")
    parser.add_argument("--build", help="build diario de Protomaps (AAAAMMDD); por defecto, el más reciente")
    parser.add_argument("--salida", type=Path, default=config.RUTA_MAPAS, help="carpeta de salida (por defecto, maps/)")
    args = parser.parse_args()

    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,62}", args.zona):
        parser.error("--zona: solo minúsculas, números y guiones (por ejemplo, padre-hurtado)")
    herramienta = shutil.which(args.pmtiles) or (args.pmtiles if Path(args.pmtiles).is_file() else None)
    if herramienta is None:
        parser.error(f"no se encontró la herramienta pmtiles ({args.pmtiles}); ver la ayuda de este script")
    if args.build and not re.fullmatch(r"\d{8}", args.build):
        parser.error("--build: AAAAMMDD")

    args.salida.mkdir(parents=True, exist_ok=True)
    fecha = args.build or build_reciente()
    url_base = URL_BUILDS.format(fecha=fecha)
    extraer(herramienta, url_base, args.salida / f"{args.zona}.base.pmtiles", args.bbox, MAX_ZOOM_BASE)
    extraer(herramienta, URL_TERRENO, args.salida / f"{args.zona}.terreno.pmtiles", args.bbox, MAX_ZOOM_TERRENO)

    metadatos = {
        "zona": args.zona,
        "nombre": args.nombre or args.zona,
        "bbox": list(args.bbox),
        "generado": date.today().isoformat(),
        "base": {"origen": url_base, "datos": "OpenStreetMap (Protomaps basemap v4)", "licencia": "ODbL 1.0", "max_zoom": MAX_ZOOM_BASE},
        "terreno": {
            "origen": URL_TERRENO,
            "datos": "Mapterhorn (Copernicus DEM GLO-30 en Chile)",
            "licencia": "COPERNICUS full, free and open license",
            "codificacion": "terrarium",
            "tamano_tesela": 512,
            "max_zoom": MAX_ZOOM_TERRENO,
        },
        "atribucion": ATRIBUCION,
    }
    ruta = args.salida / f"{args.zona}.json"
    ruta.write_text(json.dumps(metadatos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for capa in ("base", "terreno"):
        archivo = args.salida / f"{args.zona}.{capa}.pmtiles"
        print(f"listo: {archivo} ({archivo.stat().st_size / 1e6:.1f} MB)")
    print(f"listo: {ruta}")


if __name__ == "__main__":
    main()
