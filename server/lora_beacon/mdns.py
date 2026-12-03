"""Anuncio mDNS / DNS-SD del servidor local en la red WiFi del Puesto de Mando (D40).

Publica el servicio `_lorabeacon._tcp.local.` usando `AsyncZeroconf` para que la app Android de la
tablet (Capacitor + NsdManager) descubra la laptop sin escribir direcciones IP. Todo fallo de red o
multicast se registra como advertencia (`log.warning`) y nunca impide que el servidor funcione.
"""

from __future__ import annotations

import logging
import re
import socket
from collections.abc import Callable
from typing import Any

from zeroconf import ServiceInfo
from zeroconf.asyncio import AsyncZeroconf

log = logging.getLogger("lora_beacon.mdns")

TIPO_SERVICIO = "_lorabeacon._tcp.local."
CONTRATO_B4 = 1
VERSION_SERVIDOR = "0.0.1"


def ips_lan_servidor() -> list[str]:
    """Direcciones IPv4 locales del equipo, excluyendo loopback (`127.*`) y APIPA (`169.254.*`)."""
    ips: list[str] = []
    try:
        for _, _, _, _, sockaddr in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = str(sockaddr[0])
            if ip.startswith(("127.", "169.254.")) or ip in ips:
                continue
            try:
                socket.inet_aton(ip)
            except OSError:
                continue
            ips.append(ip)
    except OSError:
        pass
    return ips


def urls_lan_servidor(puerto: int) -> list[str]:
    """URLs HTTP locales (`http://<ip>:<puerto>`) útiles para conectar la tablet por WiFi local."""
    return [f"http://{ip}:{puerto}" for ip in ips_lan_servidor()]


def _host_local() -> str:
    crudo = socket.gethostname() or "lorabeacon"
    limpio = re.sub(r"[^a-zA-Z0-9-]", "-", crudo).strip("-")
    return f"{limpio or 'lorabeacon'}.local."


class AnunciadorMDNS:
    """Gestiona el ciclo de vida del anuncio mDNS `_lorabeacon._tcp.local.`."""

    def __init__(
        self,
        puerto: int,
        ips: list[str] | None = None,
        nombre: str = "LoRa Beacon PM",
        *,
        contrato_b4: int = CONTRATO_B4,
        version: str = VERSION_SERVIDOR,
        fabrica_zeroconf: Callable[[], Any] | None = None,
    ) -> None:
        self.puerto = puerto
        self.ips = list(ips) if ips is not None else None
        self.nombre = nombre
        self.contrato_b4 = contrato_b4
        self.version = version
        self._fabrica = fabrica_zeroconf or AsyncZeroconf
        self._azc: Any | None = None
        self._info: ServiceInfo | None = None

    @property
    def activo(self) -> bool:
        return self._azc is not None and self._info is not None

    @property
    def info(self) -> ServiceInfo | None:
        return self._info

    def _construir_info(self, ips: list[str]) -> ServiceInfo:
        direcciones: list[bytes] = []
        for ip in ips:
            try:
                direcciones.append(socket.inet_aton(ip))
            except OSError:
                log.warning("IP inválida omitida en anuncio mDNS: %r", ip)
        if not direcciones:
            raise OSError("no hay direcciones IPv4 válidas para el anuncio mDNS")
        return ServiceInfo(
            type_=TIPO_SERVICIO,
            name=f"{self.nombre}.{TIPO_SERVICIO}",
            addresses=direcciones,
            port=self.puerto,
            properties={
                "contrato_b4": str(self.contrato_b4),
                "version": self.version,
                "ruta": "/api/version",
            },
            server=_host_local(),
        )

    async def iniciar(self) -> bool:
        """Registra el servicio en la red local. Tolerante a fallos de red/multicast."""
        if self.activo:
            return True
        ips = self.ips if self.ips is not None else ips_lan_servidor()
        if not ips:
            log.warning("Sin IPv4 de red local para anunciar mDNS (%s); se omite.", TIPO_SERVICIO)
            return False

        azc: Any | None = None
        try:
            info = self._construir_info(ips)
            azc = self._fabrica()
            await azc.async_register_service(info)
            self._azc = azc
            self._info = info
            log.info("Anuncio mDNS activo: %s (%s:%d)", info.name, ", ".join(ips), self.puerto)
            return True
        except Exception as exc:  # noqa: BLE001 - nunca debe botar el servidor local
            log.warning("No se pudo iniciar el anuncio mDNS (%s); el servidor sigue operando.", exc)
            if azc is not None:
                try:
                    await azc.async_close()
                except Exception:  # noqa: BLE001
                    pass
            self._azc = None
            self._info = None
            return False

    async def cerrar(self) -> None:
        """Desregistra el servicio y cierra AsyncZeroconf sin propagar fallos de red."""
        azc, info = self._azc, self._info
        self._azc = None
        self._info = None
        if azc is None:
            return
        try:
            if info is not None:
                await azc.async_unregister_service(info)
        except Exception as exc:  # noqa: BLE001
            log.warning("No se pudo desregistrar el servicio mDNS: %s", exc)
        finally:
            try:
                await azc.async_close()
            except Exception as exc:  # noqa: BLE001
                log.warning("No se pudo cerrar AsyncZeroconf: %s", exc)
