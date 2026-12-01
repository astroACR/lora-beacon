"""Arranque del servidor local: abre la BD (data/), sirve la interfaz compilada (web/dist) y,
desde P3, la API.

Uso:
    uv run lora-beacon                # lee config/parametros.toml y abre data/lora_beacon.db
    uv run lora-beacon --config ruta.toml --bd ruta.db
"""

from __future__ import annotations

import argparse
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles

from . import config, db

MENSAJE_SIN_COMPILAR = (
    "La interfaz no está compilada. Ejecuta `npm run build` en web/ "
    "(o scripts/start.ps1, que lo hace por ti)."
)


def crear_app(
    parametros: config.Parametros,
    web_dist: Path = config.RUTA_WEB_DIST,
    ruta_bd: Path | None = None,
) -> FastAPI:
    """ruta_bd: la BD que se abre (y migra) al arrancar; None no abre ninguna (pruebas de P0)."""

    @asynccontextmanager
    async def ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
        app.state.bd = None if ruta_bd is None else await db.abrir(ruta_bd)
        try:
            yield
        finally:
            if app.state.bd is not None:
                await app.state.bd.cerrar()

    app = FastAPI(title="LoRa Beacon", version="0.0.1", docs_url=None, redoc_url=None, lifespan=ciclo_de_vida)
    app.state.parametros = parametros

    # Las rutas /api/* se registran antes de este montaje (desde P3); el montaje en "/"
    # captura todo lo demás, así que debe ir al final.
    if (web_dist / "index.html").is_file():
        app.mount("/", StaticFiles(directory=web_dist, html=True), name="web")
    else:

        @app.get("/", response_class=PlainTextResponse, status_code=503)
        def sin_compilar() -> str:
            return MENSAJE_SIN_COMPILAR

    return app


def fabrica() -> FastAPI:
    """Para uvicorn --reload (desarrollo), que necesita importar la app por nombre."""
    return crear_app(config.cargar(), ruta_bd=config.RUTA_BD)


def cli() -> None:
    import uvicorn

    parser = argparse.ArgumentParser(prog="lora-beacon", description="Servidor local de LoRa Beacon")
    parser.add_argument("--config", type=Path, default=config.RUTA_PARAMETROS, help="archivo de parámetros")
    parser.add_argument("--web-dist", type=Path, default=config.RUTA_WEB_DIST, help="interfaz compilada")
    parser.add_argument("--bd", type=Path, default=config.RUTA_BD, help="base de datos SQLite (por defecto, en data/)")
    parser.add_argument("--puerto", type=int, default=None, help="sobrescribe [servidor].puerto")
    parser.add_argument(
        "--recargar",
        action="store_true",
        help="desarrollo: reinicia al cambiar el código (usa la config y web/dist por defecto)",
    )
    args = parser.parse_args()

    parametros = config.cargar(args.config)
    host, puerto = parametros.servidor.host, args.puerto or parametros.servidor.puerto
    if args.recargar:
        uvicorn.run(
            "lora_beacon.main:fabrica",
            factory=True,
            reload=True,
            reload_dirs=[str(Path(__file__).parent)],
            host=host,
            port=puerto,
        )
    else:
        uvicorn.run(crear_app(parametros, args.web_dist, args.bd), host=host, port=puerto)


if __name__ == "__main__":
    cli()
