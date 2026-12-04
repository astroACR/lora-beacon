"""Rutas del modo demo: `/api/demo/*` (A18). DATOS SIMULADOS.

Solo existen con `--demo`: sin él, este router no se registra. Cada ruta le pide al simulador que
"transmita" algo; el paquete llega a la misma cola que la ingesta real y pasa por el motor de
verdad. No son acciones de un operador (simulan lo que hace un bombero o la radio), así que no
llevan X-Perfil ni van a la bitácora: quedan en la tabla evento como cualquier paquete.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel

from ..ingest.simulador import Simulador
from .rutas import error

router = APIRouter(prefix="/api/demo", tags=["demo"])


def _sim(request: Request) -> Simulador:
    sim = getattr(request.app.state, "fuente", None)
    if not isinstance(sim, Simulador):
        raise error(503, "sin_simulador", "el simulador no está corriendo")
    return sim


def _equipo[T](fn: Any, *args: Any) -> T:
    try:
        return fn(*args)
    except KeyError:
        raise error(404, "equipo_desconocido", f"el simulador no tiene el equipo {args[0]!r}") from None
    except ValueError as e:
        raise error(409, "conflicto", str(e)) from None


class Termica(BaseModel):
    temp_c: float | None = None  # por defecto, 5 °C sobre U_term


@router.post("/mayday/{etiqueta}")
def mayday(request: Request, etiqueta: str) -> dict[str, Any]:
    """El bombero activa un mayday (SIS-UI-04); llega directo y por difusión de respaldo (D28)."""
    return {"mayday_id": _equipo(_sim(request).mayday, etiqueta)}


@router.post("/cancelar/{etiqueta}")
def cancelar(request: Request, etiqueta: str) -> dict[str, Any]:
    """El bombero cancela su mayday (SIS-UI-06, SIS-CON-10)."""
    return {"mayday_id": _equipo(_sim(request).cancelar, etiqueta)}


@router.post("/cancelacion-antes-que-mayday/{etiqueta}")
def cancelacion_antes(request: Request, etiqueta: str) -> dict[str, Any]:
    """Llega la cancelación y después una copia atrasada de su mayday (D50, reglas 4 y 2)."""
    return {"mayday_id": _equipo(_sim(request).cancelacion_antes_que_mayday, etiqueta)}


@router.post("/inmovil/{etiqueta}")
def inmovil(request: Request, etiqueta: str) -> dict[str, Any]:
    _equipo(_sim(request).inmovil, etiqueta)
    return {"ok": True}


@router.post("/mover/{etiqueta}")
def mover(request: Request, etiqueta: str) -> dict[str, Any]:
    _equipo(_sim(request).mover, etiqueta)
    return {"ok": True}


@router.post("/termica/{etiqueta}")
def termica(request: Request, etiqueta: str, cuerpo: Termica | None = None) -> dict[str, Any]:
    temp = cuerpo.temp_c if cuerpo and cuerpo.temp_c is not None else request.app.state.parametros.estados.u_term_c + 5
    _equipo(_sim(request).termica, etiqueta, temp)
    return {"temp_c": temp}


@router.post("/enfriar/{etiqueta}")
def enfriar(request: Request, etiqueta: str) -> dict[str, Any]:
    _equipo(_sim(request).enfriar, etiqueta)
    return {"ok": True}


@router.post("/reiniciar/{etiqueta}")
def reiniciar(request: Request, etiqueta: str) -> dict[str, Any]:
    """Simula un reinicio de wearable (contador vuelve a 0 y numero_servicio en 0)."""
    _equipo(_sim(request).reiniciar, etiqueta)
    return {"ok": True}


@router.post("/nodo-tardio")
def nodo_tardio(request: Request) -> dict[str, Any]:
    """LB-21 llega al PM sin enlazar y con batería baja (SW-ASG-05, SIS-CON-07)."""
    return {"dispositivo_id": _sim(request).nodo_tardio()}


@router.post("/no-identificado")
def no_identificado(request: Request) -> dict[str, Any]:
    """Un node_id no registrado empieza a reportar (D47)."""
    return {"node_id": _sim(request).nodo_no_identificado()}


@router.post("/no-identificado/mayday")
def mayday_no_identificado(request: Request) -> dict[str, Any]:
    return {"mayday_id": _sim(request).mayday_no_identificado()}


@router.post("/gateway/cortar")
def cortar_gateway(request: Request) -> dict[str, Any]:
    """Se corta la conexión USB con el gateway (SIS-INT-03)."""
    _sim(request).cortar_gateway()
    return {"conectado": False}


@router.post("/gateway/reconectar")
def reconectar_gateway(request: Request) -> dict[str, Any]:
    _sim(request).reconectar_gateway()
    return {"conectado": True}
