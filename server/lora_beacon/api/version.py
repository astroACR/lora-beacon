"""Endpoint de versión y descubrimiento LAN (`GET /api/version`, D40).

Lo consulta la app Android de la tablet para validar compatibilidad del contrato B4 antes de
operar, y la vista técnica RF de la laptop para dibujar el código QR offline con la URL LAN.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request

from ..mdns import CONTRATO_B4 as _CONTRATO_B4
from ..mdns import VERSION_SERVIDOR, urls_lan_servidor

CONTRATO_B4 = _CONTRATO_B4

router = APIRouter()


def _puerto_servidor(request: Request) -> int:
    if request.url.port:
        return int(request.url.port)
    parametros = getattr(request.app.state, "parametros", None)
    if parametros is not None:
        return int(parametros.servidor.puerto)
    return 8000


@router.get("/version")
async def obtener_version(request: Request) -> dict[str, Any]:
    """Devuelve versión del servidor, versión del contrato B4 y URLs LAN disponibles."""
    puerto = _puerto_servidor(request)
    return {
        "servicio": "lora-beacon",
        "servidor": VERSION_SERVIDOR,
        "contrato_b4": CONTRATO_B4,
        "urls_lan": urls_lan_servidor(puerto),
    }
