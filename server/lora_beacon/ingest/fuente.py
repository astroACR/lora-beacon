"""Interfaz común de las fuentes de eventos: el simulador (P2) y el adaptador serie Meshtastic (P8).

Cada fuente entrega EventoRadio normalizados a la misma asyncio.Queue, y la ingesta no distingue
de cuál vienen. Por eso el simulador prueba el motor de verdad (A18).
"""

from __future__ import annotations

import asyncio
from typing import Protocol

from .modelo import EventoRadio


class FuenteEventos(Protocol):
    @property
    def conectada(self) -> bool:
        """¿Hay enlace con el nodo gateway? (SIS-INT-03; /api/salud lo informa desde P3)."""
        ...

    async def ejecutar(self, cola: asyncio.Queue[EventoRadio]) -> None:
        """Entrega eventos a `cola` hasta que la cancelen."""
        ...
