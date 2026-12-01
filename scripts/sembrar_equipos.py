"""Registra equipos ficticios en una BD de prueba, como si el inventario del cuartel ya existiera.

Sin --demo el servidor no da de alta equipos: el simulador lo hace solo en el modo demo y la
ingesta real llega en P8. Para probar el enlace previo sin --demo (fase P4), este script registra
wearables con su etiqueta impresa (D27), sin node_id. El flujo real de alta de equipos queda como
pregunta abierta para P8 (plan del prototipo, sección 10).

Uso, desde la raíz del repositorio:

    uv run --project server python scripts/sembrar_equipos.py --bd data/ui-prueba.db --recrear
    uv run --project server python scripts/sembrar_equipos.py --bd data/ui-prueba.db LB-01 LB-02

Solo escribe BD dentro de data/ (ignorada por git) y nunca recrea data/lora_beacon.db.
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import datetime
from pathlib import Path

from lora_beacon import config, db
from lora_beacon.db import personal
from lora_beacon.main import borrar_bd

# Etiquetas ficticias por defecto: las de la maqueta. Ningún equipo real.
ETIQUETAS = tuple(f"LB-{n:02d}" for n in range(1, 6))


async def sembrar(ruta: Path, etiquetas: list[str]) -> list[str]:
    """Registra los wearables que falten. Devuelve los que registró."""
    bd = await db.abrir(ruta)
    nuevos = []
    try:
        async with bd.escribir() as tx:
            for etiqueta in etiquetas:
                if await personal.obtener_dispositivo(tx, etiqueta) is None:
                    await personal.registrar_dispositivo(tx, etiqueta, "wearable", datetime.now().astimezone())
                    nuevos.append(etiqueta)
    finally:
        await bd.cerrar()
    return nuevos


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--bd", type=Path, required=True, help="BD de prueba dentro de data/")
    parser.add_argument("--recrear", action="store_true", help="borra la BD antes de sembrar")
    parser.add_argument("etiquetas", nargs="*", default=list(ETIQUETAS), help="etiquetas de los wearables")
    args = parser.parse_args()

    ruta = args.bd.resolve()
    if ruta.parent != config.RUTA_BD.parent.resolve():
        parser.error("la BD de prueba debe estar en data/ (ignorada por git)")
    if ruta == config.RUTA_BD.resolve():
        parser.error("no se siembra data/lora_beacon.db: usa una BD de prueba")
    if args.recrear:
        borrar_bd(ruta)
    nuevos = asyncio.run(sembrar(ruta, args.etiquetas))
    print(f"{ruta.name}: {len(nuevos)} equipos registrados ({', '.join(nuevos) or 'ninguno nuevo'})")


if __name__ == "__main__":
    main()
