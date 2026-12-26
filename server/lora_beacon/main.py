"""Arranque del servidor local: abre la BD (data/), corre la ingesta con el motor de estados,
sirve la API (REST + SSE, contrato B4) y la interfaz compilada (web/dist).

Uso:
    uv run lora-beacon                # lee config/parametros.toml y abre data/lora_beacon.db
    uv run lora-beacon --config ruta.toml --bd ruta.db
    uv run lora-beacon --demo         # escenario simulado de la maqueta en data/demo.db (A18)
    uv run lora-beacon --serie COM5   # gateway Meshtastic por puerto serie (P8)
    uv run lora-beacon --tcp 127.0.0.1:4403 --datos-simulados  # gateway virtual por TCP (T1.2)
    uv run lora-beacon --tcp-simulado   # atajo para --tcp 127.0.0.1:4403 --datos-simulados
    uv run lora-beacon --mapas otra/carpeta  # mapas offline de otra carpeta (por defecto, maps/)
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
import os
import socket
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from . import config, db, privacidad
from .api import demo as api_demo
from .api import mapas, rutas
from .api.difusion import Difusor, MonitorEnlace
from .api.entidades import Serializador
from .auth_lan import GestorTokenPM, instalar_filtro_log_acceso, regex_origenes, token_desde_request
from .engine.foto import Foto, Transicion, transiciones
from .engine.motor import ParamsMotor
from .ingest import escenario_maqueta as esc
from .ingest.inventario import importar_inventario
from .ingest.modelo import EventoRadio
from .ingest.procesador import LOTE_MAXIMO, Procesador
from .ingest.serial_meshtastic import PUERTO_TCP_DEFECTO, AdaptadorMeshtastic
from .ingest.simulador import Simulador
from .mdns import AnunciadorMDNS, host_local

log = logging.getLogger("lora_beacon")

RUTA_INVENTARIO = config.RAIZ_REPO / "config" / "nodos" / "inventario.csv"
CARPETA_DATOS = config.RUTA_BD.parent

# Con --recargar, uvicorn importa la app por nombre (fabrica) y no recibe argumentos.
VARIABLE_DEMO = "LORA_BEACON_DEMO"
VARIABLE_ESCENA = "LORA_BEACON_ESCENA"
VARIABLE_LAN = "LORA_BEACON_LAN"
VARIABLE_SERIE = "LORA_BEACON_SERIE"
VARIABLE_TCP = "LORA_BEACON_TCP"
VARIABLE_INVENTARIO = "LORA_BEACON_INVENTARIO"
VARIABLE_DATOS_SIMULADOS = "LORA_BEACON_DATOS_SIMULADOS"

MENSAJE_SIN_COMPILAR = (
    "La interfaz no está compilada. Ejecuta `npm run build` en web/ "
    "(o scripts/start.ps1, que lo hace por ti)."
)


def ahora() -> datetime:
    """Reloj del servidor: hora local con zona horaria (B3: "hora local del servidor")."""
    return datetime.now().astimezone()


def parsear_tcp(texto: str) -> tuple[str, int]:
    """Convierte `<host>` o `<host>:<puerto>` en `(host, puerto)` (por defecto 4403)."""
    crudo = texto.strip()
    if not crudo:
        raise ValueError("la dirección --tcp no puede estar vacía")
    if ":" in crudo:
        host, puerto_txt = crudo.rsplit(":", 1)
        host = host.strip()
        if not host:
            raise ValueError(f"falta el host en --tcp {texto!r}")
        try:
            puerto = int(puerto_txt)
        except ValueError:
            raise ValueError(f"puerto inválido en --tcp {texto!r}") from None
        if not 1 <= puerto <= 65535:
            raise ValueError(f"puerto fuera de rango en --tcp {texto!r}")
        return host, puerto
    return crudo, PUERTO_TCP_DEFECTO


def registrar_transiciones(foto: Foto, cambios: list[Transicion]) -> None:
    hora = foto.ahora.strftime("%H:%M:%S")
    for c in cambios:
        # Flecha y guion en ASCII: la consola de Windows redirigida no siempre está en UTF-8.
        log.info("%s %s: %s -> %s", hora, c.descripcion, c.antes or "-", c.despues or "-")


def borrar_bd(ruta: Path) -> None:
    """Borra la BD y sus archivos de WAL (solo para la BD del modo demo)."""
    for sufijo in ("", "-wal", "-shm"):
        Path(f"{ruta}{sufijo}").unlink(missing_ok=True)


def es_bd_demo(ruta: Path) -> bool:
    """El modo demo borra su BD al arrancar: solo se acepta data/demo.db o data/demo-<algo>.db.

    Las pruebas de la interfaz (Playwright) levantan varios servidores demo a la vez, cada uno con
    su BD; así ninguno borra la de otro ni una BD con datos reales."""
    ruta = ruta.resolve()
    carpeta = config.RUTA_BD_DEMO.parent.resolve()
    return ruta.parent == carpeta and ruta.suffix == ".db" and (ruta.stem == "demo" or ruta.stem.startswith("demo-"))


def _ips_locales() -> list[str]:
    """Direcciones IPv4 locales distintas de 127.0.0.1 y APIPA (169.254.x.x) para --lan."""
    ips: list[str] = []
    try:
        for _, _, _, _, sockaddr in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = sockaddr[0]
            if not ip.startswith(("127.", "169.254.")) and ip not in ips:
                ips.append(ip)
    except OSError:
        pass
    return ips


def _log_urls_lan(puerto: int) -> None:
    ips = _ips_locales()
    log.info("En esta laptop abre: http://localhost:%d (no abras 0.0.0.0 en el navegador)", puerto)
    log.info("Pantalla 2 (laptop): http://localhost:%d/?pantalla=secundaria", puerto)
    if ips:
        for ip in ips:
            log.info("Tablet / WiFi local: http://%s:%d", ip, puerto)
    else:
        log.info("Tablet / WiFi local: http://<IP-WiFi-de-esta-laptop>:%d", puerto)


def crear_app(
    parametros: config.Parametros,
    web_dist: Path = config.RUTA_WEB_DIST,
    ruta_bd: Path | None = None,
    *,
    demo: bool = False,
    reloj: Callable[[], datetime] = ahora,
    ruta_mapas: Path = config.RUTA_MAPAS,
    escena: str = esc.ESCENA_POR_DEFECTO,
    lan: bool = False,
    puerto_aviso: int | None = None,
    serie: str | None = None,
    tcp: tuple[str, int] | str | None = None,
    ruta_inventario: Path | None = None,
    datos_simulados: bool = False,
    fabrica_meshtastic: Callable[[], Any] | None = None,
    reconexion_s: float = 2.0,
) -> FastAPI:
    """ruta_bd: la BD que se abre (y migra) al arrancar; None no abre ninguna (pruebas de P0).

    ruta_mapas: carpeta de los mapas offline (SW-UI-04); si no existe, la interfaz usa la grilla UTM.

    demo: siembra el escenario de la maqueta en `ruta_bd` (que debe estar vacía) y deja corriendo el
    simulador como fuente de eventos (A18).

    serie / tcp: fuente de eventos Meshtastic (mutuamente excluyentes entre sí y con `demo`)."""
    fuentes_activas = sum(bool(x) for x in (demo, serie is not None, tcp is not None))
    if fuentes_activas > 1:
        raise ValueError("--demo, --serie y --tcp son mutuamente excluyentes")
    if demo and ruta_bd is None:
        raise ValueError("el modo demo necesita una BD")
    if (serie is not None or tcp is not None) and ruta_bd is None:
        raise ValueError("la fuente Meshtastic necesita una BD")
    tcp_destino = parsear_tcp(tcp) if isinstance(tcp, str) else tcp

    @asynccontextmanager
    async def ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
        instalar_filtro_log_acceso()
        candado = contextlib.ExitStack()
        if ruta_bd is not None:
            try:
                candado.enter_context(privacidad.candado_servidor(Path(ruta_bd)))
            except privacidad.ServidorEnUso:
                log.warning("otro proceso tiene abierta la base %s", ruta_bd)
        app.state.bd = None if ruta_bd is None else await db.abrir(ruta_bd)
        app.state.procesador = app.state.fuente = app.state.api = app.state.anunciador = None
        app.state.cola = cola = asyncio.Queue[EventoRadio]()
        tareas: list[asyncio.Task[None]] = []
        tarea_fuente: asyncio.Task[None] | None = None
        aviso_lan: asyncio.TimerHandle | None = None
        anunciador: AnunciadorMDNS | None = None

        def fuente_conectada() -> bool:
            # SIS-INT-03: sin enlace si la fuente se desconectó del gateway o si su tarea terminó.
            fuente = app.state.fuente
            return fuente is not None and fuente.conectada and tarea_fuente is not None and not tarea_fuente.done()

        try:
            if app.state.bd is not None:
                if not demo:
                    # D92 y D117: doble vía de ingesta. El .xlsx real del Cuerpo vive en data/ (ignorada
                    # por git); si hay uno, se sincroniza al arrancar. config/ solo guarda ejemplos.
                    candidatos_xlsx = sorted(
                        p for p in CARPETA_DATOS.glob("*.xlsx") if p.is_file() and not p.name.startswith("~$")
                    )
                    if candidatos_xlsx:
                        from .db import cuerpo_xlsx

                        async with app.state.bd.escribir() as tx:
                            res = await cuerpo_xlsx.sincronizar_archivo_xlsx(tx, candidatos_xlsx[0], ts=reloj())
                        if res is not None:
                            log.info(
                                "Cuerpo sincronizado desde %s: %d compañías, %d voluntarios",
                                candidatos_xlsx[0].name,
                                res["companias"],
                                res["padron_total"],
                            )
                procesador = Procesador(
                    app.state.bd,
                    ParamsMotor.desde(parametros),
                    reloj,
                    periodo_evaluacion_s=parametros.servidor.periodo_evaluacion_s,
                    ventana_pista_s=parametros.incidente.ventana_pista_s,
                )
                nombre_fuente: str | None = None
                if demo:
                    sim = Simulador(parametros, reloj(), escena=escena)
                    await sim.sembrar(app.state.bd)
                    historia = sim.eventos_hasta(sim.t0)
                    await procesador.iniciar()
                    for i in range(0, len(historia), LOTE_MAXIMO):
                        await procesador.procesar(historia[i : i + LOTE_MAXIMO])
                    log.info("modo demo: escenario de la maqueta con %d paquetes de historia (DATOS SIMULADOS)", len(historia))
                    app.state.fuente = sim
                    procesador.observadores.append(sim.sincronizar_foto)
                    procesador.al_confirmar_mayday = sim.enviar_confirmacion_mayday  # D99, D123
                    tarea_fuente = asyncio.create_task(sim.ejecutar(cola), name="simulador")
                    tareas.append(tarea_fuente)
                    nombre_fuente = "simulador"
                else:
                    if ruta_inventario is not None:
                        await importar_inventario(app.state.bd, ruta_inventario, reloj())
                    await procesador.iniciar()
                    if serie is not None or tcp_destino is not None:
                        adaptador = AdaptadorMeshtastic(
                            puerto_serie=serie,
                            host_tcp=None if tcp_destino is None else tcp_destino[0],
                            puerto_tcp=PUERTO_TCP_DEFECTO if tcp_destino is None else tcp_destino[1],
                            reloj=reloj,
                            fabrica=fabrica_meshtastic,
                            reconexion_s=reconexion_s,
                        )
                        app.state.fuente = adaptador
                        procesador.al_confirmar_mayday = adaptador.enviar_confirmacion_mayday  # D111
                        adaptador.al_mayday_danado = procesador.registrar_mayday_danado  # D112
                        tarea_fuente = asyncio.create_task(adaptador.ejecutar(cola), name="meshtastic")
                        tareas.append(tarea_fuente)
                        nombre_fuente = "serie" if serie is not None else "tcp"
                        if datos_simulados:
                            log.info("fuente Meshtastic por %s (DATOS SIMULADOS)", adaptador.destino)
                # Estado de partida en la consola; desde aquí se registran solo los cambios.
                registrar_transiciones(procesador.foto, transiciones(None, procesador.foto))
                procesador.al_cambiar = registrar_transiciones

                # Difusión por SSE (B4): cada foto que compone el procesador se publica como cambios
                # con su seq, junto con la salud del enlace con el gateway (SIS-INT-03).
                monitor = MonitorEnlace(nombre_fuente, fuente_conectada)
                difusor = Difusor()
                serializador = Serializador(parametros)

                def publicar(foto: Foto) -> None:
                    difusor.publicar(serializador.entidades(foto, monitor.actualizar(foto.ahora)), foto.ahora)

                procesador.observadores.append(publicar)
                procesador.evaluar()
                app.state.procesador = procesador
                app.state.api = rutas.Contexto(
                    parametros=parametros,
                    bd=app.state.bd,
                    procesador=procesador,
                    difusor=difusor,
                    monitor=monitor,
                    reloj=reloj,
                    demo=demo,
                    datos_simulados=demo or datos_simulados,
                    fuente=app.state.fuente,
                )
                # C-001, D104: el procesador se reinicia solo si su bucle termina con un error.
                tareas.append(asyncio.create_task(procesador.ejecutar_supervisado(cola), name="procesador"))
            if lan:
                puerto_lan = puerto_aviso or parametros.servidor.puerto
                anunciador = AnunciadorMDNS(puerto_lan)
                await anunciador.iniciar()
                app.state.anunciador = anunciador
                aviso_lan = asyncio.get_running_loop().call_later(0.2, _log_urls_lan, puerto_lan)
            yield
        finally:
            if aviso_lan is not None:
                aviso_lan.cancel()
            if anunciador is not None:
                await anunciador.cerrar()
            for t in tareas:
                t.cancel()
            for t in tareas:
                with contextlib.suppress(asyncio.CancelledError):
                    await t
            if app.state.bd is not None:
                await app.state.bd.cerrar()
            candado.close()

    app = FastAPI(title="LoRa Beacon", version="0.0.1", docs_url=None, redoc_url=None, lifespan=ciclo_de_vida)
    app.state.parametros = parametros
    app.state.ruta_mapas = ruta_mapas
    app.state.token_pm = None
    if lan:
        ruta_token = None if (demo or ruta_bd is None) else (Path(ruta_bd).parent / "token_pm.local")
        app.state.token_pm = GestorTokenPM(ruta_token)

        @app.middleware("http")
        async def _guard_token_lan(request, call_next):  # type: ignore[no-untyped-def]
            gestor: GestorTokenPM | None = getattr(app.state, "token_pm", None)
            path = request.url.path
            protegida = path.startswith(("/api/", "/mapas/")) and request.method != "OPTIONS"
            # D113: con --lan también el propio laptop presenta el token (lo recibe en GET /api/version).
            libre = path == "/api/version" and request.method == "GET"
            if gestor is not None and protegida and not libre and not gestor.validar(token_desde_request(request)):
                return JSONResponse(
                    status_code=401,
                    content={
                        "detail": {
                            "codigo": "token_pm_requerido",
                            "mensaje": (
                                "Empareja este dispositivo escaneando el código QR en la Vista Técnica RF "
                                "de la laptop del Puesto de Mando."
                            ),
                        }
                    },
                )
            return await call_next(request)

        app.add_middleware(
            CORSMiddleware,
            allow_origin_regex=regex_origenes(host_local()),
            allow_methods=["*"],
            allow_headers=["*"],
        )
    rutas.instalar_errores(app)
    app.include_router(rutas.router)
    app.include_router(mapas.router)
    if demo:
        app.include_router(api_demo.router)  # A18: sin --demo, /api/demo/* no existe

    # Las rutas /api/* se registran antes de este montaje; el montaje en "/" captura todo lo
    # demás, así que debe ir al final.
    if (web_dist / "index.html").is_file():
        app.mount("/", StaticFiles(directory=web_dist, html=True), name="web")
    else:

        @app.get("/", response_class=PlainTextResponse, status_code=503)
        def sin_compilar() -> str:
            return MENSAJE_SIN_COMPILAR

    return app


def _inventario_desde_env() -> Path | None:
    inv = os.environ.get(VARIABLE_INVENTARIO)
    if inv:
        return Path(inv)
    return RUTA_INVENTARIO if RUTA_INVENTARIO.is_file() else None


def fabrica() -> FastAPI:
    """Para uvicorn --reload (desarrollo), que necesita importar la app por nombre."""
    lan = os.environ.get(VARIABLE_LAN) == "1"
    if os.environ.get(VARIABLE_DEMO) == "1":
        borrar_bd(config.RUTA_BD_DEMO)
        escena = os.environ.get(VARIABLE_ESCENA, esc.ESCENA_POR_DEFECTO)
        return crear_app(config.cargar(), ruta_bd=config.RUTA_BD_DEMO, demo=True, escena=escena, lan=lan)
    return crear_app(
        config.cargar(),
        ruta_bd=config.RUTA_BD,
        lan=lan,
        serie=os.environ.get(VARIABLE_SERIE) or None,
        tcp=os.environ.get(VARIABLE_TCP) or None,
        ruta_inventario=_inventario_desde_env(),
        datos_simulados=os.environ.get(VARIABLE_DATOS_SIMULADOS) == "1",
    )


def cli() -> None:
    import uvicorn

    parser = argparse.ArgumentParser(prog="lora-beacon", description="Servidor local de LoRa Beacon")
    parser.add_argument("--config", type=Path, default=config.RUTA_PARAMETROS, help="archivo de parámetros")
    parser.add_argument("--web-dist", type=Path, default=config.RUTA_WEB_DIST, help="interfaz compilada")
    parser.add_argument("--bd", type=Path, default=None, help="base de datos SQLite (por defecto, data/lora_beacon.db)")

    fuente_grupo = parser.add_mutually_exclusive_group()
    fuente_grupo.add_argument(
        "--demo",
        action="store_true",
        help="DATOS SIMULADOS: escenario de la maqueta con el simulador como fuente, en data/demo.db "
        "(o en --bd data/demo-<nombre>.db); se recrea al arrancar",
    )
    fuente_grupo.add_argument(
        "--serie",
        metavar="PUERTO",
        default=None,
        help="puerto serie del gateway Meshtastic (por ejemplo COM5 o /dev/ttyACM0)",
    )
    fuente_grupo.add_argument(
        "--tcp",
        metavar="HOST[:PUERTO]",
        default=None,
        help=f"gateway Meshtastic por TCP (puerto por defecto {PUERTO_TCP_DEFECTO})",
    )
    fuente_grupo.add_argument(
        "--tcp-simulado",
        metavar="HOST[:PUERTO]",
        nargs="?",
        const=f"127.0.0.1:{PUERTO_TCP_DEFECTO}",
        default=None,
        help="equivale a --tcp HOST[:PUERTO] --datos-simulados (por defecto 127.0.0.1:4403)",
    )

    parser.add_argument(
        "--inventario",
        type=Path,
        default=None,
        help="CSV de inventario de equipos (por defecto config/nodos/inventario.csv si existe, sin --demo)",
    )
    parser.add_argument(
        "--datos-simulados",
        action="store_true",
        help="marca el estado del servidor como DATOS SIMULADOS sin activar /api/demo/*",
    )
    parser.add_argument(
        "--escena",
        choices=tuple(esc.ESCENAS_DEMO),
        default=esc.ESCENA_POR_DEFECTO,
        help=f"ubicación de la escena simulada con --demo (por defecto, {esc.ESCENA_POR_DEFECTO})",
    )
    parser.add_argument("--puerto", type=int, default=None, help="sobrescribe [servidor].puerto")
    parser.add_argument("--mapas", type=Path, default=config.RUTA_MAPAS, help="carpeta de los mapas offline (por defecto, maps/)")
    parser.add_argument(
        "--lan",
        action="store_true",
        help="escucha en 0.0.0.0 para la tablet por WiFi local (D89); toda /api y /mapas piden el token del PM, "
        "también desde el laptop (D101, D113)",
    )
    parser.add_argument(
        "--recargar",
        action="store_true",
        help="desarrollo: reinicia al cambiar el código (usa la config y web/dist por defecto)",
    )
    parser.add_argument(
        "--exportar-anonimo",
        type=Path,
        default=None,
        metavar="DIR",
        help="exporta CSVs anonimizados (VOL-001..N), sin texto libre, para compartir fuera del Cuerpo "
        "(Ley 21.719, D101, D106); exige --llave",
    )
    parser.add_argument(
        "--llave",
        type=Path,
        default=None,
        metavar="JSON",
        help="ruta de la llave de pareo VOL-xxx -> bombero, fuera de la carpeta del paquete "
        "(por ejemplo data/llave_pareo.local.json); obligatoria con --exportar-anonimo y --parear-anonimo",
    )
    parser.add_argument(
        "--parear-anonimo",
        type=Path,
        default=None,
        metavar="DIR",
        help="parea un paquete anonimizado con --padron XLSX generando reporte nominal institucional (D101)",
    )
    parser.add_argument(
        "--padron",
        type=Path,
        default=None,
        metavar="XLSX",
        help="ruta al padrón institucional .xlsx para --parear-anonimo",
    )
    parser.add_argument(
        "--purgar-dias",
        type=int,
        default=None,
        metavar="DIAS",
        help="elimina incidentes cerrados, y eventos y alarmas sin incidente, anteriores a N días y compacta "
        "SQLite (SIS-DAT-01, D101, D116); con el servidor detenido",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(message)s")

    if args.exportar_anonimo is not None or args.parear_anonimo is not None or args.purgar_dias is not None:
        ruta_bd_cli = args.bd or config.RUTA_BD
        if (args.exportar_anonimo is not None or args.parear_anonimo is not None) and args.llave is None:
            parser.error("--exportar-anonimo y --parear-anonimo exigen --llave (ruta fuera del paquete, D106)")
        if args.exportar_anonimo is not None:
            try:
                res_exp = privacidad.exportar_anonimo(ruta_bd_cli, args.exportar_anonimo, args.llave)
            except ValueError as e:
                parser.error(str(e))
            log.info(
                "Exportación anónima lista en %s (%d voluntarios, %d eventos)",
                args.exportar_anonimo,
                res_exp["voluntarios"],
                res_exp["eventos"],
            )
        if args.parear_anonimo is not None:
            if args.padron is None:
                parser.error("--parear-anonimo requiere --padron XLSX")
            try:
                res_par = privacidad.parear_con_padron(args.parear_anonimo, args.padron, ruta_llave=args.llave)
            except ValueError as e:
                parser.error(str(e))
            log.info(
                "Pareo nominal generado en %s (%d pareados, %d sin padrón)",
                res_par["salida"],
                res_par["pareados"],
                res_par["sin_padron"],
            )
        if args.purgar_dias is not None:
            try:
                res_pur = privacidad.purgar_antiguos(ruta_bd_cli, args.purgar_dias)
            except privacidad.ServidorEnUso as e:
                parser.error(str(e))
            log.info(
                "Purga completada: %d incidentes, %d eventos y %d alarmas sin incidente eliminados",
                res_pur["incidentes_purgados"],
                res_pur["eventos_purgados"],
                res_pur["alarmas_sin_incidente_purgadas"],
            )
        return

    tcp_arg = args.tcp or args.tcp_simulado
    datos_simulados = bool(args.datos_simulados or args.tcp_simulado is not None)
    try:
        tcp_destino = None if tcp_arg is None else parsear_tcp(tcp_arg)
    except ValueError as e:
        parser.error(str(e))

    if args.escena != esc.ESCENA_POR_DEFECTO and not args.demo:
        parser.error("--escena solo se usa con --demo")
    if args.demo and args.inventario is not None:
        parser.error("--inventario no se usa con --demo")
    if args.demo and args.bd is not None and (args.recargar or not es_bd_demo(args.bd)):
        parser.error("--demo borra su BD al arrancar: con --bd solo acepta data/demo-<nombre>.db, y no con --recargar")

    ruta_inventario: Path | None = None
    if not args.demo:
        if args.inventario is not None:
            if not args.inventario.is_file():
                parser.error(f"no existe el inventario: {args.inventario}")
            ruta_inventario = args.inventario
        elif RUTA_INVENTARIO.is_file():
            ruta_inventario = RUTA_INVENTARIO

    parametros = config.cargar(args.config)
    host = "0.0.0.0" if args.lan else parametros.servidor.host
    puerto = args.puerto or parametros.servidor.puerto
    if args.recargar:
        if args.demo:
            os.environ[VARIABLE_DEMO] = "1"
            os.environ[VARIABLE_ESCENA] = args.escena
        if args.serie is not None:
            os.environ[VARIABLE_SERIE] = args.serie
        if tcp_destino is not None:
            os.environ[VARIABLE_TCP] = f"{tcp_destino[0]}:{tcp_destino[1]}"
        if ruta_inventario is not None:
            os.environ[VARIABLE_INVENTARIO] = str(ruta_inventario)
        if datos_simulados:
            os.environ[VARIABLE_DATOS_SIMULADOS] = "1"
        if args.lan:
            os.environ[VARIABLE_LAN] = "1"
            _log_urls_lan(puerto)
        uvicorn.run(
            "lora_beacon.main:fabrica",
            factory=True,
            reload=True,
            reload_dirs=[str(Path(__file__).parent)],
            host=host,
            port=puerto,
        )
    else:
        if args.demo:
            ruta_demo = args.bd or config.RUTA_BD_DEMO
            borrar_bd(ruta_demo)
            app = crear_app(
                parametros,
                args.web_dist,
                ruta_demo,
                demo=True,
                ruta_mapas=args.mapas,
                escena=args.escena,
                lan=args.lan,
                puerto_aviso=puerto,
            )
        else:
            app = crear_app(
                parametros,
                args.web_dist,
                args.bd or config.RUTA_BD,
                ruta_mapas=args.mapas,
                lan=args.lan,
                puerto_aviso=puerto,
                serie=args.serie,
                tcp=tcp_destino,
                ruta_inventario=ruta_inventario,
                datos_simulados=datos_simulados,
            )
        uvicorn.run(app, host=host, port=puerto)


if __name__ == "__main__":
    cli()
