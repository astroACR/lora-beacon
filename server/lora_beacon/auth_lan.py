"""Autenticación cero-fricción por token de emparejamiento en red LAN (`D101`).

- Sin `--lan` el servidor solo escucha en el propio laptop y no pide token (`D14`).
- Con `--lan`, toda petición a `/api/*` y a `/mapas/*` (salvo `GET /api/version`) debe presentar
  `X-Token-PM` o `?token_pm=...`, **también desde el propio laptop** (`D113`): así una página de otro
  equipo de la red abierta en ese navegador no puede operar la API. La interfaz del laptop recibe el
  token sola en `GET /api/version`, que lo entrega solo a clientes locales y a orígenes permitidos;
  la tablet lo toma una vez del QR de `PanelRF`.
- El token se persiste junto a la base (`data/token_pm.local`, ignorado por git como `*.local`, con
  permisos `0600`) para que la tablet reconecte sola tras un reinicio, y puede rotarse desde `PanelRF`:
  rotarlo queda en la bitácora y corta los SSE abiertos con el token anterior (`C-051`).
"""

from __future__ import annotations

import logging
import os
import re
import secrets
from pathlib import Path

from fastapi import Request

CABECERA_TOKEN_PM = "X-Token-PM"
PARAM_TOKEN_PM = "token_pm"
HOSTS_LOCALES = frozenset({"127.0.0.1", "::1", "localhost", "testclient"})


def es_cliente_local(host: str | None) -> bool:
    """Devuelve True si el cliente proviene del propio equipo del Puesto de Mando."""
    if not host:
        return False
    norm = host.strip().lower()
    if norm.startswith("::ffff:"):
        norm = norm[7:]
    return norm in HOSTS_LOCALES


def regex_origenes(host_local: str) -> str:
    """Orígenes con CORS en modo `--lan` (`D101`, `C-016`): el propio laptop, la app de la tablet y el
    nombre `.local` propio del servidor; nunca otro `*.local` ni otra IP de la red."""
    propio = re.escape(host_local.rstrip(".").lower())
    return rf"^(https?://(localhost|127\.0\.0\.1|\[::1\]|{propio})(:\d+)?|capacitor://localhost)$"


class OcultarToken(logging.Filter):
    """Quita el valor de `?token_pm=` de las líneas del log de acceso de uvicorn (`C-015`): el SSE, las
    descargas y los mapas lo llevan en la URL porque el navegador no deja poner cabeceras ahí."""

    _PATRON = re.compile(rf"({PARAM_TOKEN_PM}=)[^&\s\"]+")

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(self._PATRON.sub(r"\1***", a) if isinstance(a, str) else a for a in record.args)
        elif isinstance(record.msg, str):
            record.msg = self._PATRON.sub(r"\1***", record.msg)
        return True


def instalar_filtro_log_acceso() -> None:
    acceso = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, OcultarToken) for f in acceso.filters):
        acceso.addFilter(OcultarToken())


def token_desde_request(request: Request) -> str | None:
    """Extrae el token desde cabecera `X-Token-PM` o query `?token_pm=`."""
    cab = request.headers.get(CABECERA_TOKEN_PM)
    if cab and cab.strip():
        return cab.strip()
    qp = request.query_params.get(PARAM_TOKEN_PM)
    if qp and qp.strip():
        return qp.strip()
    return None


class GestorTokenPM:
    """Administra el token persistente (o en memoria para `--demo`) del Puesto de Mando."""

    def __init__(self, ruta: Path | None = None, *, token_inicial: str | None = None) -> None:
        self._ruta = ruta
        if token_inicial is not None:
            self._token = token_inicial
            self._persistir()
        elif ruta is not None and ruta.is_file():
            leido = ruta.read_text(encoding="utf-8").strip()
            self._token = leido if leido else secrets.token_urlsafe(24)
            if not leido:
                self._persistir()
        else:
            self._token = secrets.token_urlsafe(24)
            self._persistir()

    def _persistir(self) -> None:
        if self._ruta is None:
            return
        self._ruta.parent.mkdir(parents=True, exist_ok=True)
        # Se crea con 0600 desde el inicio: nunca queda legible para otros usuarios (C-051).
        fd = os.open(self._ruta, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(self._token + "\n")
        os.chmod(self._ruta, 0o600)

    @property
    def token(self) -> str:
        return self._token

    def validar(self, candidato: str | None) -> bool:
        if not candidato:
            return False
        return secrets.compare_digest(candidato, self._token)

    def rotar(self) -> str:
        """Genera un nuevo token persistente invalidando los dispositivos emparejados previos."""
        self._token = secrets.token_urlsafe(24)
        self._persistir()
        return self._token
