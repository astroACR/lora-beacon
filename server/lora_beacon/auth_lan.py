"""Autenticación cero-fricción por token de emparejamiento en red LAN (`D101`).

- Desde la laptop del Puesto de Mando (`localhost`, `127.0.0.1`, `::1` o `TestClient`) el acceso
  es directo sin token (`D14`).
- Cuando el servidor corre con `--lan`, toda petición remota a `/api/*` (salvo `GET /api/version`,
  que permite comprobar compatibilidad B4 sin filtrar el token) debe presentar `X-Token-PM` o el
  parámetro `?token_pm=...` escaneado una sola vez desde el QR de `PanelRF` y guardado en la tablet.
- El token se persiste en `data/token_pm.local` (ignorado por Git) para que la tablet reconecte
  sola en terreno tras un reinicio sin re-escanear, y puede rotarse desde `PanelRF`.
"""

from __future__ import annotations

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
        self._ruta.write_text(self._token + "\n", encoding="utf-8")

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
