"""Mensajes propios del puerto privado (Anexo B2, D51). **PROVISORIO.**

Toda la decodificación de los payloads del puerto privado vive en este módulo, y solo aquí. Hoy
el formato no existe: el número del puerto, el `.proto` (nanopb, con versión del formato y hora de
envío, D51) y los campos del latido los define el chat de firmware (docs/handoff-firmware.md,
secciones 6, 10 y 11; Anexo H.1). Bloquea P8, no P2.

Mientras tanto, el simulador entrega los campos ya decodificados en un `EventoRadio`, con los
valores provisorios de abajo. Cuando el firmware entregue el `.proto` y sus vectores de prueba,
aquí se agrega el decodificador (payload → campos de `EventoRadio`) y se ajustan estos valores.
"""

from __future__ import annotations

from enum import StrEnum


class Modo(StrEnum):
    """Modo que informa el nodo en su latido (SIS-CON-08, SW-INT-01, D37). PROVISORIO."""

    WEARABLE = "wearable"
    REPETIDOR = "repetidor"
    GATEWAY = "gateway"


class EstadoLocal(StrEnum):
    """Estado de movimiento que informa el wearable en su latido (regla E4). PROVISORIO.

    * MOVIMIENTO termina la inmovilidad (E4).
    * INMOVIL la inicia aunque se haya perdido el mensaje de inmovilidad (D55, respaldo).
    * QUIETO no cambia nada: el bombero está quieto, pero aún no cumple T_inmóvil.
    """

    MOVIMIENTO = "movimiento"
    QUIETO = "quieto"
    INMOVIL = "inmovil"
