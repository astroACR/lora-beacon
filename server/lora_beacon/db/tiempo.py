"""Horas en la base de datos.

B3: "las horas se guardan en la hora local del servidor". Se guardan como texto ISO 8601 con
milisegundos y desfase (2026-11-30T21:42:43.123-03:00). El desfase hace que la hora siga siendo
inequívoca al cambiar el horario de verano de Chile, aunque ese día el orden alfabético del texto
deje de coincidir con el cronológico: para ordenar en el tiempo se usa el id de la fila o se
compara en Python, nunca el texto.

Los repositorios nunca leen el reloj: reciben la hora como argumento (reloj inyectado), igual que
el motor de estados.
"""

from __future__ import annotations

from datetime import datetime


class ErrorHora(ValueError):
    """Una hora sin zona horaria no se puede guardar sin ambigüedad."""


def a_texto(ts: datetime) -> str:
    if ts.tzinfo is None or ts.utcoffset() is None:
        raise ErrorHora("la hora debe traer zona horaria (usa datetime.now().astimezone())")
    return ts.astimezone().isoformat(timespec="milliseconds")


def desde_texto(texto: str) -> datetime:
    ts = datetime.fromisoformat(texto)
    if ts.tzinfo is None:
        raise ErrorHora(f"hora guardada sin desfase: {texto!r}")
    return ts


def opcional(texto: str | None) -> datetime | None:
    return None if texto is None else desde_texto(texto)
