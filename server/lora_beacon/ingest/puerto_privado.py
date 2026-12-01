"""Mensajes propios del puerto privado: formato 1 (proto/lorabeacon.proto; D60, D61 y D62).

Toda la decodificación de los payloads del puerto privado vive en este módulo, y solo aquí.

* Puerto 300 (D60). Formato 1 (D62): un sobre `Paquete` con la versión del formato, la hora de
  envío (UTC en segundos; 0 = sin hora) y un solo cuerpo (mayday, cancelación, latido,
  inmovilidad o térmica). La temperatura interna viaja en el latido (D61).
* El decodificador (payload en bytes → campos de `EventoRadio`) llega en P8, con los vectores de
  prueba que entrega el chat de firmware (H.1; traspaso al firmware, sección 11). Mientras tanto,
  el simulador entrega los campos ya decodificados, con los mismos valores y unidades del formato 1.
* Reglas de D62 que aplica el decodificador: un `formato` mayor se intenta decodificar igual y se
  registra (nunca se descarta un mayday por la versión); 0 en una hora es "sin hora" (None); 0 en
  `mayday_activo` es "ninguno" (None); la temperatura llega en décimas de °C.
"""

from __future__ import annotations

from enum import StrEnum

PUERTO = 300  # D60: rango privado 256–511 de Meshtastic 2.7.26
FORMATO = 1  # D62: la versión que este servidor conoce


class Modo(StrEnum):
    """Modo que informa el nodo en su latido (SIS-CON-08, SW-INT-01, D37). `Latido.modo` del formato 1."""

    DESCONOCIDO = "desconocido"  # MODO_DESCONOCIDO = 0
    WEARABLE = "wearable"
    REPETIDOR = "repetidor"
    GATEWAY = "gateway"


class EstadoLocal(StrEnum):
    """Estado de movimiento que informa el nodo en su latido (regla E4). `Latido.estado` del formato 1.

    * SIN_DATO: nodo sin acelerómetro (infraestructura) o aún sin lectura. No cambia nada.
    * MOVIMIENTO termina la inmovilidad (E4).
    * QUIETO no cambia nada: el bombero está quieto, pero aún no cumple T_inmóvil.
    * INMOVIL la inicia aunque se haya perdido el mensaje de inmovilidad (D55, respaldo).
    """

    SIN_DATO = "sin_dato"
    MOVIMIENTO = "movimiento"
    QUIETO = "quieto"
    INMOVIL = "inmovil"
