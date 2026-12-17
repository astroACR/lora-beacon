"""Endpoint de versión y descubrimiento LAN (`GET /api/version`, D40).

Lo consulta la app Android de la tablet para validar compatibilidad del contrato B4 antes de
operar, y la vista técnica RF de la laptop para dibujar el código QR offline con la URL LAN.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, Header, Request

from ..auth_lan import GestorTokenPM, es_cliente_local, token_desde_request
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


def _urls_con_token(urls: list[str], token: str | None) -> list[str]:
    if not token:
        return urls
    qs = urlencode({"token_pm": token})
    return [f"{u}?{qs}" for u in urls]


@router.get("/version")
async def obtener_version(request: Request) -> dict[str, Any]:
    """Devuelve versión del servidor, contrato B4, URLs LAN y estado de emparejamiento (`D101`)."""
    puerto = _puerto_servidor(request)
    urls = urls_lan_servidor(puerto)
    gestor: GestorTokenPM | None = getattr(request.app.state, "token_pm", None)
    requiere = gestor is not None
    host_cli = request.client.host if request.client is not None else None
    autorizado = requiere and (
        es_cliente_local(host_cli) or gestor.validar(token_desde_request(request))  # type: ignore[union-attr]
    )
    resp: dict[str, Any] = {
        "servicio": "lora-beacon",
        "servidor": VERSION_SERVIDOR,
        "contrato_b4": CONTRATO_B4,
        "requiere_token_pm": requiere,
        "urls_lan": _urls_con_token(urls, gestor.token if (gestor is not None and autorizado) else None),
    }
    if gestor is not None and autorizado:
        resp["token_pm"] = gestor.token
    return resp


@router.post("/token-pm/rotar")
async def rotar_token_pm(request: Request, x_perfil: str | None = Header(default=None, alias="X-Perfil")) -> dict[str, Any]:
    """Rota el token persistente LAN (solo perfil validado) devolviendo las URLs con token nuevo (`D101`)."""
    from .rutas import error, exigir_perfil

    exigir_perfil(x_perfil)
    gestor: GestorTokenPM | None = getattr(request.app.state, "token_pm", None)
    if gestor is None:
        raise error(409, "lan_desactivado", "el servidor no está escuchando en modo --lan")
    nuevo = gestor.rotar()
    puerto = _puerto_servidor(request)
    urls = urls_lan_servidor(puerto)
    return {
        "token_pm": nuevo,
        "urls_lan": _urls_con_token(urls, nuevo),
    }
