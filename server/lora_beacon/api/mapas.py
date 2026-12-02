"""Mapas offline (SW-UI-04, D39): lista de zonas y archivos PMTiles servidos con peticiones Range.

Cada zona son hasta cuatro archivos en maps/ (o la carpeta de `--mapas`), generados con
scripts/generar_mapa.py y scripts/generar_satelite.py antes del incidente (sección 3 de la ERS: los
mapas se descargan antes):

* `<zona>.base.pmtiles`: teselas vectoriales de OpenStreetMap (caminos, agua, uso de suelo, nombres).
* `<zona>.terreno.pmtiles`: relieve en teselas raster (curvas de nivel y sombreado, SW-UI-11).
* `<zona>.satelite.pmtiles` (opcional, D87): imagen Sentinel-2 de 10 m, que la interfaz ofrece como
  vista "Satélite".
* `<zona>.json`: origen, licencia, atribución y fecha (los escribe el script).

Nada de esto pide algo fuera de la red local: la interfaz lee las teselas de estos archivos con Range
(la librería `pmtiles`). Sin archivos, la lista está vacía y la interfaz muestra la grilla UTM.
Estas rutas no necesitan la BD ni el perfil: solo leen archivos.
"""

from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request
from fastapi.exceptions import HTTPException
from fastapi.responses import FileResponse

from ..geo.pmtiles import Cabecera, ErrorPmtiles, leer_cabecera

log = logging.getLogger(__name__)

router = APIRouter()

CAPAS = ("base", "terreno", "satelite")
_ZONA = r"[a-z0-9][a-z0-9-]{0,62}"
_ARCHIVO = re.compile(rf"^(?P<zona>{_ZONA})\.(?P<capa>base|terreno|satelite)\.pmtiles$")
# Relieve si la zona no trae su .json: el de Mapterhorn (terrarium, teselas de 512 px).
CODIFICACION_TERRENO = "terrarium"
TAMANO_TESELA_TERRENO = 512


def _carpeta(request: Request) -> Path:
    return request.app.state.ruta_mapas


def _capa(zona: str, capa: str, c: Cabecera) -> dict[str, Any]:
    return {
        "url": f"/mapas/{zona}.{capa}.pmtiles",
        "tipo_tesela": c.tipo_tesela,
        "min_zoom": c.min_zoom,
        "max_zoom": c.max_zoom,
        "limites": [c.oeste, c.sur, c.este, c.norte],
    }


def _metadatos(carpeta: Path, zona: str) -> dict[str, Any]:
    ruta = carpeta / f"{zona}.json"
    if not ruta.is_file():
        return {}
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        log.warning("mapa %s: no se pudo leer %s (%s)", zona, ruta.name, e)
        return {}
    return datos if isinstance(datos, dict) else {}


def listar(carpeta: Path) -> list[dict[str, Any]]:
    """Zonas con al menos un archivo válido, en orden alfabético. Un archivo dañado se omite y se avisa
    en la consola: un mapa roto nunca impide la operación, que sigue con la grilla UTM."""
    if not carpeta.is_dir():
        return []
    capas: dict[str, dict[str, dict[str, Any]]] = {}
    for ruta in sorted(carpeta.iterdir()):
        m = _ARCHIVO.match(ruta.name)
        if not m or not ruta.is_file():
            continue
        try:
            cabecera = leer_cabecera(ruta)
        except (OSError, ErrorPmtiles) as e:
            log.warning("mapa omitido: %s", e)
            continue
        capas.setdefault(m["zona"], {})[m["capa"]] = _capa(m["zona"], m["capa"], cabecera)

    zonas = []
    for zona, c in sorted(capas.items()):
        meta = _metadatos(carpeta, zona)
        if "terreno" in c:
            terreno = meta.get("terreno") if isinstance(meta.get("terreno"), dict) else {}
            c["terreno"]["codificacion"] = str(terreno.get("codificacion") or CODIFICACION_TERRENO)
            tamano = terreno.get("tamano_tesela")
            c["terreno"]["tamano_tesela"] = tamano if tamano in (256, 512) else TAMANO_TESELA_TERRENO
        atribucion = meta.get("atribucion")
        zonas.append(
            {
                "zona": zona,
                "nombre": str(meta.get("nombre") or zona),
                "base": c.get("base"),
                "terreno": c.get("terreno"),
                "satelite": c.get("satelite"),
                "atribucion": [str(a) for a in atribucion] if isinstance(atribucion, list) else [],
                "generado": meta.get("generado"),
            }
        )
    return zonas


@router.get("/api/mapas")
def mapas(request: Request) -> dict[str, Any]:
    return {"zonas": listar(_carpeta(request))}


@router.get("/mapas/{archivo}")
def archivo(archivo: str, request: Request) -> FileResponse:
    """El archivo entero; FileResponse responde 206 a las peticiones Range, que es como la librería
    `pmtiles` lee la cabecera, los directorios y cada tesela."""
    carpeta = _carpeta(request)
    ruta = carpeta / archivo
    if not _ARCHIVO.match(archivo) or not ruta.is_file() or ruta.resolve().parent != carpeta.resolve():
        raise HTTPException(404, detail={"codigo": "mapa_desconocido", "mensaje": f"no hay un mapa {archivo!r}"})
    return FileResponse(ruta, media_type="application/octet-stream")
