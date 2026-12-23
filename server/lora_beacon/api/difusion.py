"""Difusión en tiempo real por SSE con número de secuencia (B4; SW-UI-08, SIS-INT-03, SIS-INT-04).

Cada vez que el procesador compone una foto, el Difusor la compara (como entidades, ver
entidades.py) con la última publicada. Si algo cambió, publica un mensaje `cambios` con el `seq`
siguiente: las entidades nuevas o cambiadas (`upsert`) y las claves que ya no están (`quitar`).

* `GET /api/estado` entrega la foto completa con su `seq`.
* `GET /api/eventos` (SSE) entrega cada mensaje con `id: <instancia>:<seq>`. Un cliente que se
  reconecta manda el último id que recibió (cabecera Last-Event-ID, que el navegador agrega solo,
  o `?desde=`): si el servidor aún tiene en su historial los mensajes posteriores, los reenvía en
  orden; si no (historial agotado, o el servidor se reinició y la instancia cambió), envía un
  mensaje `foto` con el estado completo. Así nunca falta un cambio.
* La instancia es un id al azar por arranque del servidor: tras un reinicio el `seq` vuelve a
  empezar, y la instancia evita confundir un `seq` viejo con uno nuevo.
* Además, el flujo envía un `pulso` sin id cada `[servidor].pulso_sse_s` (≤ 2 s): con la hora del
  servidor, el último seq y la salud del enlace. La interfaz avisa "Sin conexión con el servidor"
  cuando deja de recibirlos (SIS-INT-04, P4).
"""

from __future__ import annotations

import asyncio
import json
import secrets
from collections import deque
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal

from .entidades import Entidad, hora

RolPantalla = Literal["principal", "secundaria"]


def normalizar_pantalla(valor: str | None) -> RolPantalla:
    """Rol de pantalla para el SSE: solo reconoce 'principal' o 'secundaria'."""
    return "secundaria" if valor == "secundaria" else "principal"

# Mensajes que se guardan para reenviar a un cliente que se reconecta. No es un parámetro del
# sistema: si un cliente estuvo fuera más tiempo del que cubren, recibe la foto completa. En el modo
# demo hay del orden de un mensaje por segundo, así que cubre varios minutos.
HISTORIAL_MENSAJES = 2000
# Mensajes en espera por cliente. Un cliente que no los lee a tiempo se desconecta y, al volver,
# recibe lo pendiente o la foto (nunca se pierden cambios en silencio).
COLA_POR_CLIENTE = 500
# Máximo de suscripciones SSE simultáneas en servidor local (evita agotamiento de cola/FDs).
MAX_SUSCRIPCIONES = 32
# Cada cuánto reintenta el navegador al perder el SSE (campo retry). Corto, para traer las
# actualizaciones apenas vuelva el servidor (SIS-INT-04).
REINTENTO_MS = 1000


@dataclass(frozen=True)
class Mensaje:
    seq: int | None
    evento: str  # "cambios" (con seq) o control sin seq (ej. "pantallas")
    datos: dict[str, Any]


@dataclass(eq=False)  # identidad como hash: cada cliente es una suscripción distinta
class Suscripcion:
    pantalla: RolPantalla = "principal"
    cola: asyncio.Queue[Mensaje] = field(default_factory=lambda: asyncio.Queue(COLA_POR_CLIENTE))
    desbordada: bool = False


class Difusor:
    def __init__(self, *, instancia: str | None = None, historial: int = HISTORIAL_MENSAJES) -> None:
        self.instancia = instancia or secrets.token_hex(4)
        self.seq = 0
        self.ahora: datetime | None = None
        self._entidades: dict[str, Entidad] = {}
        self._historial: deque[Mensaje] = deque(maxlen=historial)
        # Ordenadas por llegada (un dict conserva el orden de inserción): el tope desaloja la más antigua (C-023).
        self._suscripciones: dict[Suscripcion, None] = {}

    def _id(self, seq: int) -> str:
        return f"{self.instancia}:{seq}"

    def publicar(self, entidades: dict[str, Entidad], ahora: datetime) -> Mensaje | None:
        """Publica lo que cambió respecto de la última foto. Devuelve el mensaje, o None si nada cambió."""
        self.ahora = ahora
        upsert = {k: v for k, v in entidades.items() if self._entidades.get(k) != v}
        quitar = [k for k in self._entidades if k not in entidades]
        if not upsert and not quitar:
            return None
        self.seq += 1
        self._entidades = entidades
        m = Mensaje(
            self.seq,
            "cambios",
            {"seq": self.seq, "instancia": self.instancia, "ahora": hora(ahora), "upsert": upsert, "quitar": quitar},
        )
        self._historial.append(m)
        self._difundir(m)
        return m

    def _difundir(self, m: Mensaje) -> None:
        for s in list(self._suscripciones):
            try:
                s.cola.put_nowait(m)
            except asyncio.QueueFull:
                s.desbordada = True
                self._suscripciones.pop(s, None)

    def _emitir_pantallas(self) -> None:
        self._difundir(
            Mensaje(
                None,
                "pantallas",
                {"pantallas_secundarias": self.pantallas_secundarias, "clientes_sse": self.clientes},
            )
        )

    def foto(self) -> dict[str, Any]:
        """El estado completo publicado hasta ahora, con su seq."""
        return {
            "seq": self.seq,
            "instancia": self.instancia,
            "ahora": hora(self.ahora),
            "entidades": self._entidades,
        }

    def pendientes(self, ultimo_id: str | None) -> list[Mensaje] | None:
        """Los mensajes posteriores a `ultimo_id`, o None si el cliente necesita la foto completa."""
        if not ultimo_id:
            return None
        instancia, _, numero = ultimo_id.strip().rpartition(":")
        if instancia != self.instancia or not numero.isdigit():
            return None
        seq = int(numero)
        if seq > self.seq:
            return None
        if seq == self.seq:
            return []
        if not self._historial or self._historial[0].seq > seq + 1:
            return None  # el historial ya no cubre todo lo pendiente
        return [m for m in self._historial if m.seq > seq]

    def suscribir(self, pantalla: str | None = "principal") -> Suscripcion:
        antes = self.pantallas_secundarias
        if len(self._suscripciones) >= MAX_SUSCRIPCIONES:
            # C-023: sale la secundaria más antigua; una principal (Pantalla 1, la que suena con el
            # mayday) solo si ya no queda ninguna secundaria.
            secundarias = (x for x in self._suscripciones if x.pantalla == "secundaria")
            mas_vieja = next(secundarias, None) or next(iter(self._suscripciones))
            mas_vieja.desbordada = True
            self._suscripciones.pop(mas_vieja, None)
        s = Suscripcion(pantalla=normalizar_pantalla(pantalla))
        self._suscripciones[s] = None
        if self.pantallas_secundarias != antes:
            self._emitir_pantallas()
        return s

    def desuscribir(self, s: Suscripcion) -> None:
        antes = self.pantallas_secundarias
        self._suscripciones.pop(s, None)
        if self.pantallas_secundarias != antes:
            self._emitir_pantallas()

    @property
    def clientes(self) -> int:
        return len(self._suscripciones)

    @property
    def pantallas_secundarias(self) -> int:
        return sum(1 for s in self._suscripciones if s.pantalla == "secundaria")

    # --- Formato SSE (text/event-stream) --------------------------------------------------

    @staticmethod
    def _evento(nombre: str, datos: dict[str, Any], id_: str | None = None) -> str:
        # json.dumps escapa los saltos de línea: cada mensaje queda en una sola línea "data:".
        lineas = [] if id_ is None else [f"id: {id_}"]
        lineas += [f"event: {nombre}", "data: " + json.dumps(datos, ensure_ascii=False, separators=(",", ":"))]
        return "\n".join(lineas) + "\n\n"

    async def flujo(
        self,
        ultimo_id: str | None,
        *,
        pulso_s: float,
        pulso: Callable[[], dict[str, Any]],
        pantalla: str | None = "principal",
    ) -> AsyncIterator[str]:
        """El flujo SSE de un cliente: lo pendiente (o la foto) y después cada mensaje nuevo, con un
        pulso cada `pulso_s` segundos."""
        s = self.suscribir(pantalla)
        try:
            # Entre suscribir y calcular lo pendiente no hay esperas: ningún mensaje queda entre medio.
            pendientes = self.pendientes(ultimo_id)
            enviado = self.seq
            inicio = [f"retry: {REINTENTO_MS}\n\n"]
            if pendientes is None:
                inicio.append(self._evento("foto", self.foto(), self._id(self.seq)))
            else:
                inicio += [
                    self._evento(m.evento, m.datos, None if m.seq is None else self._id(m.seq)) for m in pendientes
                ]
            inicio.append(self._evento("pulso", pulso()))
            for texto in inicio:
                yield texto
            bucle = asyncio.get_running_loop()
            proximo_pulso = bucle.time() + pulso_s
            while True:
                if s.desbordada and s.cola.empty():
                    return  # el cliente se reconecta y recibe lo pendiente o la foto
                try:
                    m = await asyncio.wait_for(s.cola.get(), timeout=max(0.0, proximo_pulso - bucle.time()))
                except TimeoutError:
                    yield self._evento("pulso", pulso())
                    proximo_pulso = bucle.time() + pulso_s
                    continue
                if m.seq is None:
                    yield self._evento(m.evento, m.datos)
                    continue
                if m.seq <= enviado:
                    continue
                enviado = m.seq
                yield self._evento(m.evento, m.datos, self._id(m.seq))
                if bucle.time() >= proximo_pulso:
                    yield self._evento("pulso", pulso())
                    proximo_pulso = bucle.time() + pulso_s
        finally:
            self.desuscribir(s)


class MonitorEnlace:
    """Enlace gateway–servidor (SIS-INT-03): si la fuente de eventos está conectada y desde cuándo
    está así. Se actualiza en cada evaluación del procesador (cada `periodo_evaluacion_s` ≤ 5 s), así
    que un corte se publica por SSE en ese plazo."""

    def __init__(self, fuente: str | None, conectada: Callable[[], bool]) -> None:
        self.fuente = fuente  # "simulador", "serie" (P8) o None: sin fuente
        self._conectada = conectada
        self.conectado: bool | None = None
        self.desde: datetime | None = None

    def actualizar(self, ahora: datetime) -> Entidad:
        conectado = self.fuente is not None and self._conectada()
        if conectado != self.conectado:
            self.conectado, self.desde = conectado, ahora
        return self.entidad()

    def entidad(self) -> Entidad:
        return {"tipo": "salud", "fuente": self.fuente, "conectado": bool(self.conectado), "desde": hora(self.desde)}
