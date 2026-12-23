"""Exportación del registro de despliegues (D58, SW-DAT-03, A13)."""

from __future__ import annotations

from typing import Any

import aiosqlite

from ..config import Parametros
from ..db import cuadrillas
from ..db.modelos import Incidente
from . import a_csv, duracion_texto, hora_local


async def exportar_despliegues(c: aiosqlite.Connection, inc: Incidente, _p: Parametros) -> bytes:
    """Exporta cada despliegue de cuadrilla con integrantes, salida, regreso y tiempo total (D58)."""
    registros = await cuadrillas.registro_despliegues(c, inc.id)
    filas: list[list[Any]] = [
        [
            "Registro de despliegues por cuadrilla (D58)",
            "Incidente",
            inc.nombre,
            "Tipo",
            inc.tipo,
            "Inicio",
            hora_local(inc.inicio),
            "Fin",
            hora_local(inc.fin),
            "Modo sombra",  # D107: la marca va en las cuatro exportaciones
            "Sí" if inc.modo_sombra else "No",
        ],
        [
            "ID despliegue",
            "Cuadrilla",
            "Unidad SCI",
            "Tarea",
            "Hora salida",
            "Perfil salida",
            "Hora regreso",
            "Perfil regreso",
            "Tiempo total (s)",
            "Tiempo total",
            "N° integrantes",
            "Integrantes",
            "Detalle por integrante",
        ],
    ]
    for r in registros:
        d = r.despliegue
        integrantes = "; ".join(i.nombre for i in r.integrantes)
        detalle = "; ".join(
            f"{i.nombre} ({hora_local(i.desde)} -> {hora_local(i.hasta) or 'activo'})"
            for i in r.integrantes
        )
        filas.append(
            [
                d.id,
                r.cuadrilla.nombre,
                r.cuadrilla.unidad_sci or "",
                r.tarea or "",
                hora_local(d.desde),
                d.perfil_desde,
                hora_local(d.hasta),
                d.perfil_hasta or "",
                "" if r.duracion_s is None else round(r.duracion_s),
                duracion_texto(r.duracion_s),
                len(r.integrantes),
                integrantes,
                detalle,
            ]
        )
    return a_csv(filas)
