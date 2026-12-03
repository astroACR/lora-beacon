"""Inventario versionado de equipos (config/nodos/inventario.csv; D27, D72, D79).

El archivo es la lista de equipos del cuartel, sin datos personales: etiqueta impresa, tipo,
node_id Meshtastic y versión de hardware. `importar_inventario` lo lleva a la BD al arrancar:

* Una etiqueta nueva se da de alta con `personal.registrar_dispositivo` (abre su historial de
  node_id si ya se conoce).
* Si una etiqueta conocida trae otro node_id (por ejemplo, al reflashear), se registra con
  `personal.cambiar_node_id`, que conserva el anterior en `nodo_historial` (D27). Un node_id vacío
  en el archivo no borra el que ya tiene el equipo.
* Lo que no cambió no se toca: importar dos veces el mismo archivo es idempotente.

Formato: CSV UTF-8 con encabezado `etiqueta,tipo,node_id,hw_version`; las líneas que empiezan con
`#` son comentarios. El node_id va como `!xxxxxxxx` (hexadecimal), como entero uint32 o vacío.
"""

from __future__ import annotations

import csv
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from ..db import BaseDatos, personal
from ..db.modelos import TipoDispositivo

log = logging.getLogger(__name__)

ENCABEZADO = ("etiqueta", "tipo", "node_id", "hw_version")
UINT32_MAX = 0xFFFF_FFFF


class ErrorInventario(ValueError):
    """El archivo de inventario está mal formado (se indica la línea)."""


@dataclass(frozen=True)
class EquipoInventario:
    etiqueta: str
    tipo: TipoDispositivo
    node_id: int | None
    hw_version: str | None


def parsear_node_id(texto: str | None) -> int | None:
    """`!4c420101` (hexadecimal, como en Meshtastic), `1279394049` (uint32) o vacío (None)."""
    t = (texto or "").strip()
    if not t:
        return None
    try:
        valor = int(t[1:], 16) if t.startswith("!") else int(t, 0)
    except ValueError:
        raise ErrorInventario(f"node_id inválido: {t!r} (usa !xxxxxxxx o un entero uint32)") from None
    if not 0 < valor <= UINT32_MAX:
        raise ErrorInventario(f"node_id fuera de rango uint32: {t!r}")
    return valor


def formatear_node_id(node_id: int) -> str:
    return f"!{node_id:08x}"


def leer_inventario(ruta_csv: Path) -> list[EquipoInventario]:
    """Lee y valida el archivo. Falla con la línea si hay un error, una etiqueta repetida o un
    node_id repetido: un inventario a medias no se importa."""
    texto = Path(ruta_csv).read_text(encoding="utf-8-sig")
    lineas = [(n, linea) for n, linea in enumerate(texto.splitlines(), start=1) if linea.strip() and not linea.lstrip().startswith("#")]
    if not lineas:
        raise ErrorInventario(f"{ruta_csv}: el inventario está vacío")
    filas = list(csv.reader(linea for _, linea in lineas))
    encabezado = tuple(c.strip().lower() for c in filas[0])
    if encabezado[: len(ENCABEZADO)] != ENCABEZADO:
        raise ErrorInventario(f"{ruta_csv}:{lineas[0][0]}: el encabezado debe ser {','.join(ENCABEZADO)}")
    equipos: list[EquipoInventario] = []
    etiquetas: set[str] = set()
    nodos: dict[int, str] = {}
    for (n, _), fila in zip(lineas[1:], filas[1:], strict=True):
        celdas = [c.strip() for c in fila] + [""] * (len(ENCABEZADO) - len(fila))
        etiqueta, tipo, node_txt, hw = celdas[: len(ENCABEZADO)]
        donde = f"{ruta_csv}:{n}"
        if not etiqueta:
            raise ErrorInventario(f"{donde}: falta la etiqueta")
        if etiqueta in etiquetas:
            raise ErrorInventario(f"{donde}: etiqueta repetida {etiqueta!r}")
        try:
            tipo_disp = TipoDispositivo(tipo.lower())
        except ValueError:
            validos = ", ".join(t.value for t in TipoDispositivo)
            raise ErrorInventario(f"{donde}: tipo desconocido {tipo!r} (válidos: {validos})") from None
        try:
            node_id = parsear_node_id(node_txt)
        except ErrorInventario as e:
            raise ErrorInventario(f"{donde}: {e}") from None
        if node_id is not None:
            if node_id in nodos:
                raise ErrorInventario(f"{donde}: el node_id {formatear_node_id(node_id)} ya es de {nodos[node_id]!r}")
            nodos[node_id] = etiqueta
        etiquetas.add(etiqueta)
        equipos.append(EquipoInventario(etiqueta, tipo_disp, node_id, hw or None))
    return equipos


async def importar_inventario(bd: BaseDatos, ruta_csv: Path, ts: datetime) -> int:
    """Lleva el inventario a la BD en una sola transacción. Devuelve cuántos equipos cambiaron
    (altas más cambios de node_id); 0 si ya estaba al día."""
    equipos = leer_inventario(ruta_csv)
    altas = cambios = 0
    async with bd.escribir() as tx:
        for eq in equipos:
            actual = await personal.obtener_dispositivo(tx, eq.etiqueta)
            if actual is None:
                await personal.registrar_dispositivo(
                    tx, eq.etiqueta, eq.tipo, ts, node_id=eq.node_id, hw_version=eq.hw_version
                )
                altas += 1
            elif eq.node_id is not None and actual.node_id != eq.node_id:
                # D27: el node_id anterior queda en nodo_historial.
                await personal.cambiar_node_id(tx, eq.etiqueta, eq.node_id, ts)
                anterior = "sin node_id" if actual.node_id is None else formatear_node_id(actual.node_id)
                log.info("inventario: %s cambió de node_id (%s -> %s)", eq.etiqueta, anterior, formatear_node_id(eq.node_id))
                cambios += 1
            elif actual.tipo != eq.tipo:
                log.warning(
                    "inventario: %s figura como %s en la BD y como %s en el archivo; no se cambia el tipo",
                    eq.etiqueta, actual.tipo, eq.tipo,
                )
    log.info("inventario %s: %d equipos, %d altas, %d cambios de node_id", Path(ruta_csv).name, len(equipos), altas, cambios)
    return altas + cambios
