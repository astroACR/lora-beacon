"""Aprovisionamiento y verificación versionada de nodos Meshtastic (FW1, T1.1, D72).

Aplica la configuración de un perfil versionado (`config/nodos/{wearable,repetidor,gateway}.toml`)
junto con la clave privada del canal desde `config/canal.local.toml` (o `LORA_BEACON_PSK`),
ejecuta el paso obligatorio de `rebroadcast_mode = ALL` en repetidores, relee la configuración
para verificar cumplimiento regulatorio (`EIRP <= 27 dBm`, `FMEA-03`) y actualiza
`config/nodos/inventario.csv` (`D27`, sin datos personales).

Ejemplos:
    uv run --project server python scripts/configurar_nodo.py --modo wearable --etiqueta LB-01 --dry-run
    uv run --project server python scripts/configurar_nodo.py --modo wearable --etiqueta LB-01 --puerto COM5
    uv run --project server python scripts/configurar_nodo.py --modo repetidor --etiqueta LB-RP-01 --puerto COM6
"""

from __future__ import annotations

import argparse
import base64
import binascii
import csv
import hashlib
import os
import sys
import time
import tomllib
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from meshtastic.protobuf import channel_pb2, config_pb2

RAIZ_REPO = Path(__file__).resolve().parent.parent
DIR_NODOS_DEFECTO = RAIZ_REPO / "config" / "nodos"
# D114: repetidor y gateway quedan en terreno; siempre en modo normativo (EIRP <= límite SUBTEL).
MODOS_SIEMPRE_NORMATIVOS = ("repetidor", "gateway")
CLAVE_LOCAL_DEFECTO = RAIZ_REPO / "config" / "canal.local.toml"
INVENTARIO_DEFECTO = DIR_NODOS_DEFECTO / "inventario.csv"

MODOS_VALIDOS = ("wearable", "repetidor", "gateway")
PRESETS_VALIDOS = ("SHORT_SLOW", "SHORT_FAST", "MEDIUM_FAST")
TIPOS_INVENTARIO_VALIDOS = ("wearable", "rit", "repetidor", "gateway")
ENCABEZADO_INVENTARIO = ("etiqueta", "tipo", "node_id", "hw_version")
PSK_DEFECTO = b"\x01"  # AQ== prohibida (SOP §3 / FMEA-03)
PSK_AES256_BYTES = 32
UINT32_MAX = 0xFFFF_FFFF


class ErrorConfiguracion(ValueError):
    """Error de validación de perfil, PSK, EIRP o inventario."""


@dataclass(frozen=True)
class PerfilNodo:
    modo: str
    tipo_inventario: str
    hw_version: str
    version_fw_esperada_prefijo: str
    region: str
    modem_preset: str
    use_preset: bool
    hop_limit: int
    tx_enabled: bool
    ignore_mqtt: bool
    canal_nombre: str
    tx_power_dbm: int
    antena_ganancia_dbi: float
    perdida_cable_db: float
    eirp_max_dbm: float
    hw_max_tx_power_dbm: int
    modo_normativo_eirp: bool
    role: str
    rebroadcast_mode: str
    button_gpio: int | None
    requiere_paso2_rebroadcast: bool
    gps_mode: str
    position_broadcast_secs: int
    position_broadcast_smart_enabled: bool
    broadcast_smart_minimum_distance: int | None
    broadcast_smart_minimum_interval_secs: int | None
    gps_update_interval: int
    device_telemetry_enabled: bool
    device_update_interval: int

    @property
    def eirp_dbm(self) -> float:
        return round(self.tx_power_dbm + self.antena_ganancia_dbi - self.perdida_cable_db, 2)


@dataclass
class ResultadoVerificacion:
    node_id: int | None
    firmware_version: str | None
    errores: list[str] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errores


def formatear_node_id(node_id: int) -> str:
    return f"!{node_id:08x}"


def parsear_node_id(texto: str | None) -> int | None:
    t = (texto or "").strip()
    if not t:
        return None
    try:
        valor = int(t[1:], 16) if t.startswith("!") else int(t, 0)
    except ValueError:
        raise ErrorConfiguracion(f"node_id inválido: {t!r} (usa !xxxxxxxx o uint32)") from None
    if not 0 < valor <= UINT32_MAX:
        raise ErrorConfiguracion(f"node_id fuera de rango uint32: {t!r}")
    return valor


def huella_psk(psk: bytes) -> str:
    """Identificador corto no reversible de la clave (nunca expone la clave)."""
    return hashlib.sha256(psk).hexdigest()[:8]


def _enum_valor(enum_wrapper: Any, nombre: str, contexto: str) -> int:
    try:
        return int(enum_wrapper.Value(nombre))
    except ValueError as exc:
        raise ErrorConfiguracion(f"{contexto}: valor enum desconocido {nombre!r}") from exc


def _eirp_max(dir_nodos: Path) -> float:
    """Único valor del límite (D114): `[radio].eirp_max_dbm` de `config/parametros.toml`."""
    ruta = dir_nodos.parent / "parametros.toml"
    if not ruta.is_file():
        raise ErrorConfiguracion(f"no existe {ruta} (trae el límite de EIRP)")
    return float(tomllib.loads(ruta.read_text(encoding="utf-8"))["radio"]["eirp_max_dbm"])


def cargar_perfil(
    modo: str,
    *,
    dir_nodos: Path = DIR_NODOS_DEFECTO,
    tx_power: int | None = None,
    ganancia_dbi: float | None = None,
    perdida_db: float | None = None,
    hw_version: str | None = None,
    modo_normativo_eirp: bool | None = None,
) -> PerfilNodo:
    """Carga y valida `config/nodos/<modo>.toml` (D98: permisivo por defecto en prototipo, o normativo SUBTEL)."""
    if modo not in MODOS_VALIDOS:
        raise ErrorConfiguracion(f"modo desconocido {modo!r}; válidos: {', '.join(MODOS_VALIDOS)}")
    ruta = Path(dir_nodos) / f"{modo}.toml"
    if not ruta.is_file():
        raise ErrorConfiguracion(f"no existe el perfil de nodo: {ruta}")

    datos = tomllib.loads(ruta.read_text(encoding="utf-8"))
    for seccion in ("perfil", "radio", "dispositivo", "posicion", "telemetria"):
        if seccion not in datos or not isinstance(datos[seccion], dict):
            raise ErrorConfiguracion(f"{ruta}: falta la sección [{seccion}]")

    p = datos["perfil"]
    r = datos["radio"]
    d = datos["dispositivo"]
    pos = datos["posicion"]
    tel = datos["telemetria"]

    tipo_inv = str(p.get("tipo_inventario", "")).strip().lower()
    if tipo_inv not in TIPOS_INVENTARIO_VALIDOS:
        raise ErrorConfiguracion(f"{ruta}: tipo_inventario inválido {tipo_inv!r}")

    region = str(r.get("region", "")).strip()
    preset = str(r.get("modem_preset", "")).strip()
    if region != "ANZ":
        raise ErrorConfiguracion(f"{ruta}: región inválida {region!r}; debe ser 'ANZ' (SUBTEL 915-928 MHz)")
    if preset not in PRESETS_VALIDOS:
        raise ErrorConfiguracion(f"{ruta}: preset inválido {preset!r}; válidos: {', '.join(PRESETS_VALIDOS)} (D98)")

    canal_nombre = str(r.get("canal_nombre", "")).strip()
    if not canal_nombre or canal_nombre.lower() in {"default", "longfast"}:
        raise ErrorConfiguracion(f"{ruta}: canal_nombre inválido {canal_nombre!r}")

    tx_power_val = int(r["tx_power_dbm"] if tx_power is None else tx_power)
    ganancia_val = float(r["antena_ganancia_dbi"] if ganancia_dbi is None else ganancia_dbi)
    perdida_val = float(r["perdida_cable_db"] if perdida_db is None else perdida_db)
    eirp_max = _eirp_max(Path(dir_nodos))
    hw_max = int(r.get("hw_max_tx_power_dbm", 22))
    normativo_val = bool(r.get("modo_normativo_eirp", False) if modo_normativo_eirp is None else modo_normativo_eirp)
    if modo in MODOS_SIEMPRE_NORMATIVOS:
        if modo_normativo_eirp is False:
            raise ErrorConfiguracion(f"D114: el {modo} va siempre en modo normativo; --permisivo-eirp solo en un wearable de banco")
        normativo_val = True

    if tx_power_val <= 0:
        raise ErrorConfiguracion(
            f"tx_power_dbm={tx_power_val} inválido: en región ANZ valor 0 usa potencia por defecto (1 W). "
            f"Fija entre 1 y {hw_max} dBm."
        )
    if tx_power_val > hw_max:
        raise ErrorConfiguracion(f"tx_power_dbm={tx_power_val} excede el tope de hardware ({hw_max} dBm)")
    if perdida_val < 0:
        raise ErrorConfiguracion(f"perdida_cable_db={perdida_val} no puede ser negativa")

    eirp = round(tx_power_val + ganancia_val - perdida_val, 2)
    if normativo_val and eirp > eirp_max:
        raise ErrorConfiguracion(
            f"EIRP={eirp:.2f} dBm ({tx_power_val} + {ganancia_val} - {perdida_val}) supera el límite "
            f"SUBTEL de {eirp_max:.2f} dBm (FMEA-03). Baja tx_power_dbm."
        )
    if eirp > eirp_max:
        print(
            f"AVISO D114: EIRP={eirp:.2f} dBm supera el límite SUBTEL de {eirp_max:.2f} dBm. "
            "Modo permisivo: solo para pruebas de banco, nunca en terreno.",
            file=sys.stderr,
        )

    role = str(d.get("role", "")).strip()
    rebroadcast = str(d.get("rebroadcast_mode", "")).strip()
    gps_mode = str(pos.get("gps_mode", "")).strip()

    # Validar existencia en protobuf Meshtastic instalado
    _enum_valor(config_pb2.Config.LoRaConfig.RegionCode, region, "radio.region")
    _enum_valor(config_pb2.Config.LoRaConfig.ModemPreset, preset, "radio.modem_preset")
    _enum_valor(config_pb2.Config.DeviceConfig.Role, role, "dispositivo.role")
    _enum_valor(config_pb2.Config.DeviceConfig.RebroadcastMode, rebroadcast, "dispositivo.rebroadcast_mode")
    _enum_valor(config_pb2.Config.PositionConfig.GpsMode, gps_mode, "posicion.gps_mode")

    if modo == "repetidor" and rebroadcast != "ALL":
        raise ErrorConfiguracion("en modo repetidor rebroadcast_mode debe ser 'ALL' para puerto 300 (B-02)")

    return PerfilNodo(
        modo=modo,
        tipo_inventario=tipo_inv,
        hw_version=(hw_version or str(p.get("hw_version", "rev-a-rak4631"))).strip(),
        version_fw_esperada_prefijo=str(p.get("version_fw_esperada_prefijo", "2.7.26-lb.")).strip(),
        region=region,
        modem_preset=preset,
        use_preset=bool(r.get("use_preset", True)),
        hop_limit=int(r.get("hop_limit", 3)),
        tx_enabled=bool(r.get("tx_enabled", True)),
        ignore_mqtt=bool(r.get("ignore_mqtt", True)),
        canal_nombre=canal_nombre,
        tx_power_dbm=tx_power_val,
        antena_ganancia_dbi=ganancia_val,
        perdida_cable_db=perdida_val,
        eirp_max_dbm=eirp_max,
        hw_max_tx_power_dbm=hw_max,
        modo_normativo_eirp=normativo_val,
        role=role,
        rebroadcast_mode=rebroadcast,
        button_gpio=int(d["button_gpio"]) if "button_gpio" in d and d["button_gpio"] is not None else None,
        requiere_paso2_rebroadcast=bool(d.get("requiere_paso2_rebroadcast", False)),
        gps_mode=gps_mode,
        position_broadcast_secs=int(pos.get("position_broadcast_secs", 300)),
        position_broadcast_smart_enabled=bool(pos.get("position_broadcast_smart_enabled", True)),
        broadcast_smart_minimum_distance=(
            int(pos["broadcast_smart_minimum_distance"])
            if pos.get("broadcast_smart_minimum_distance") is not None
            else None
        ),
        broadcast_smart_minimum_interval_secs=(
            int(pos["broadcast_smart_minimum_interval_secs"])
            if pos.get("broadcast_smart_minimum_interval_secs") is not None
            else None
        ),
        gps_update_interval=int(pos.get("gps_update_interval", 30)),
        device_telemetry_enabled=bool(tel.get("device_telemetry_enabled", True)),
        device_update_interval=int(tel.get("device_update_interval", 300)),
    )


def cargar_psk(
    *,
    ruta_clave: Path | None = CLAVE_LOCAL_DEFECTO,
    env: Mapping[str, str] | None = None,
) -> bytes:
    """Lee la clave PSK AES-256 (32 bytes en Base64) desde `canal.local.toml` o `LORA_BEACON_PSK`."""
    fuente_env = os.environ if env is None else env
    raw_b64: str | None = None
    origen = ""

    if ruta_clave is not None and Path(ruta_clave).is_file():
        datos = tomllib.loads(Path(ruta_clave).read_text(encoding="utf-8"))
        if isinstance(datos.get("canal"), dict) and "psk_base64" in datos["canal"]:
            raw_b64 = str(datos["canal"]["psk_base64"]).strip()
        elif "psk_base64" in datos:
            raw_b64 = str(datos["psk_base64"]).strip()
        origen = str(ruta_clave)
    elif fuente_env.get("LORA_BEACON_PSK"):
        raw_b64 = fuente_env["LORA_BEACON_PSK"].strip()
        origen = "LORA_BEACON_PSK"

    if not raw_b64 or "REEMPLAZAR" in raw_b64:
        raise ErrorConfiguracion(
            "falta la clave privada del canal: crea config/canal.local.toml (desde config/nodos/canal.ejemplo.toml) "
            "o define la variable de entorno LORA_BEACON_PSK"
        )

    try:
        psk = base64.b64decode(raw_b64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ErrorConfiguracion(f"clave PSK en {origen} no es Base64 válido") from exc

    if psk == PSK_DEFECTO or len(psk) == 0:
        raise ErrorConfiguracion(f"clave PSK en {origen} inválida: prohibido usar la clave por defecto (AQ==) o vacía")
    if len(psk) != PSK_AES256_BYTES:
        raise ErrorConfiguracion(
            f"clave PSK en {origen} tiene {len(psk)} bytes; se requieren {PSK_AES256_BYTES} bytes (AES-256)"
        )
    return psk


def _extraer_node_id(interfaz: Any) -> int | None:
    my_info = getattr(interfaz, "myInfo", None)
    if my_info is None:
        return None
    node_num = getattr(my_info, "my_node_num", None)
    if isinstance(node_num, int) and 0 < node_num <= UINT32_MAX:
        return node_num
    return None


def _extraer_fw_version(interfaz: Any) -> str | None:
    meta = getattr(interfaz, "metadata", None)
    if meta is None:
        return None
    fw = getattr(meta, "firmware_version", None)
    if isinstance(fw, str) and fw.strip():
        return fw.strip()
    return None


def _refrescar_estado_nodo(nodo: Any) -> None:
    """Relee configuración y canales desde el dispositivo si la implementación lo soporta."""
    req_cfg = getattr(nodo, "requestConfig", None)
    if callable(req_cfg):
        req_cfg()
    req_ch = getattr(nodo, "requestChannels", None)
    if callable(req_ch):
        req_ch()


def aplicar_configuracion(
    interfaz: Any,
    perfil: PerfilNodo,
    psk: bytes,
    *,
    fabrica_reconexion: Callable[[], Any] | None = None,
    espera_paso2_s: float = 3.0,
) -> Any:
    """Aplica perfil y clave en 2 pasos (D72 / A.4: rol primero, luego rebroadcast_mode=ALL).

    Devuelve la interfaz activa (puede ser una nueva instancia si `fabrica_reconexion` reconecta).
    """
    nodo = interfaz.localNode
    lc = nodo.localConfig
    mc = nodo.moduleConfig

    # Paso 1: LoRa (región ANZ, preset MediumFast, potencia regulada)
    lc.lora.region = _enum_valor(config_pb2.Config.LoRaConfig.RegionCode, perfil.region, "region")
    lc.lora.use_preset = perfil.use_preset
    lc.lora.modem_preset = _enum_valor(config_pb2.Config.LoRaConfig.ModemPreset, perfil.modem_preset, "modem_preset")
    lc.lora.hop_limit = perfil.hop_limit
    lc.lora.tx_enabled = perfil.tx_enabled
    lc.lora.tx_power = perfil.tx_power_dbm
    lc.lora.ignore_mqtt = perfil.ignore_mqtt
    nodo.writeConfig("lora")

    # Canal primario (índice 0) con clave privada y deshabilitado de canales secundarios
    ch0 = nodo.channels[0]
    ch0.role = channel_pb2.Channel.Role.PRIMARY
    ch0.settings.name = perfil.canal_nombre
    ch0.settings.psk = psk
    ch0.settings.uplink_enabled = False
    ch0.settings.downlink_enabled = False
    nodo.writeChannel(0)

    for idx in range(1, len(nodo.channels)):
        ch = nodo.channels[idx]
        if ch.role != channel_pb2.Channel.Role.DISABLED or ch.settings.name or ch.settings.psk:
            ch.role = channel_pb2.Channel.Role.DISABLED
            ch.settings.name = ""
            ch.settings.psk = b""
            nodo.writeChannel(idx)

    # Posición
    lc.position.gps_mode = _enum_valor(config_pb2.Config.PositionConfig.GpsMode, perfil.gps_mode, "gps_mode")
    lc.position.position_broadcast_secs = perfil.position_broadcast_secs
    lc.position.position_broadcast_smart_enabled = perfil.position_broadcast_smart_enabled
    if perfil.broadcast_smart_minimum_distance is not None:
        lc.position.broadcast_smart_minimum_distance = perfil.broadcast_smart_minimum_distance
    if perfil.broadcast_smart_minimum_interval_secs is not None:
        lc.position.broadcast_smart_minimum_interval_secs = perfil.broadcast_smart_minimum_interval_secs
    lc.position.gps_update_interval = perfil.gps_update_interval
    nodo.writeConfig("position")

    # Telemetría
    mc.telemetry.device_telemetry_enabled = perfil.device_telemetry_enabled
    mc.telemetry.device_update_interval = perfil.device_update_interval
    nodo.writeConfig("telemetry")

    # Dispositivo (rol + botón D1 + rebroadcast)
    lc.device.role = _enum_valor(config_pb2.Config.DeviceConfig.Role, perfil.role, "role")
    lc.device.rebroadcast_mode = _enum_valor(
        config_pb2.Config.DeviceConfig.RebroadcastMode, perfil.rebroadcast_mode, "rebroadcast_mode"
    )
    if perfil.button_gpio is not None:
        lc.device.button_gpio = perfil.button_gpio
    nodo.writeConfig("device")

    # Paso 2 (obligatorio en repetidor ROUTER, NodeDB.cpp:949-955)
    if perfil.requiere_paso2_rebroadcast:
        if espera_paso2_s > 0:
            time.sleep(espera_paso2_s)
        if fabrica_reconexion is not None:
            interfaz.close()
            interfaz = fabrica_reconexion()
            nodo = interfaz.localNode
        else:
            _refrescar_estado_nodo(nodo)
        nodo.localConfig.device.rebroadcast_mode = _enum_valor(
            config_pb2.Config.DeviceConfig.RebroadcastMode, perfil.rebroadcast_mode, "rebroadcast_mode"
        )
        nodo.writeConfig("device")

    return interfaz


def verificar_configuracion(
    interfaz: Any,
    perfil: PerfilNodo,
    psk: bytes,
    *,
    permitir_stock: bool = False,
    refrescar: bool = True,
) -> ResultadoVerificacion:
    """Relee la configuración desde el nodo y valida todos los invariantes obligatorios."""
    nodo = interfaz.localNode
    if refrescar:
        _refrescar_estado_nodo(nodo)

    errores: list[str] = []
    advertencias: list[str] = []

    lc = nodo.localConfig
    esp_region = _enum_valor(config_pb2.Config.LoRaConfig.RegionCode, perfil.region, "region")
    esp_preset = _enum_valor(config_pb2.Config.LoRaConfig.ModemPreset, perfil.modem_preset, "modem_preset")
    esp_role = _enum_valor(config_pb2.Config.DeviceConfig.Role, perfil.role, "role")
    esp_rebroadcast = _enum_valor(
        config_pb2.Config.DeviceConfig.RebroadcastMode, perfil.rebroadcast_mode, "rebroadcast_mode"
    )

    if lc.lora.region != esp_region:
        errores.append(f"región incorrecta ({lc.lora.region} != {perfil.region})")
    if not lc.lora.use_preset:
        errores.append("use_preset debe ser True")
    if lc.lora.modem_preset != esp_preset:
        errores.append(f"modem_preset incorrecto ({lc.lora.modem_preset} != {perfil.modem_preset})")
    if not lc.lora.tx_enabled:
        errores.append("tx_enabled está desactivado")

    tx_leido = int(lc.lora.tx_power)
    if tx_leido <= 0 or tx_leido > perfil.hw_max_tx_power_dbm:
        errores.append(f"tx_power leído fuera de rango permitido: {tx_leido} dBm (1..{perfil.hw_max_tx_power_dbm})")
    else:
        eirp_leido = round(tx_leido + perfil.antena_ganancia_dbi - perfil.perdida_cable_db, 2)
        if eirp_leido > perfil.eirp_max_dbm:
            msg_eirp = f"EIRP leído excede SUBTEL: {eirp_leido:.2f} dBm > {perfil.eirp_max_dbm:.2f} dBm"
            if perfil.modo_normativo_eirp:
                errores.append(msg_eirp)
            else:
                advertencias.append(f"{msg_eirp} (permitido en modo prototipo permisivo D98)")

    if lc.device.role != esp_role:
        errores.append(f"rol incorrecto ({lc.device.role} != {perfil.role})")
    if lc.device.rebroadcast_mode != esp_rebroadcast:
        errores.append(f"rebroadcast_mode incorrecto ({lc.device.rebroadcast_mode} != {perfil.rebroadcast_mode})")
    if perfil.button_gpio is not None and lc.device.button_gpio != perfil.button_gpio:
        errores.append(f"button_gpio incorrecto ({lc.device.button_gpio} != {perfil.button_gpio})")

    if not nodo.channels:
        errores.append("el nodo no reportó canales")
    else:
        ch0 = nodo.channels[0]
        if ch0.role != channel_pb2.Channel.Role.PRIMARY:
            errores.append("el canal 0 no está marcado como PRIMARY")
        if ch0.settings.name != perfil.canal_nombre:
            errores.append(f"nombre de canal primario incorrecto ({ch0.settings.name!r} != {perfil.canal_nombre!r})")
        if ch0.settings.psk == PSK_DEFECTO or len(ch0.settings.psk) == 0:
            errores.append("canal primario usa clave por defecto (AQ==) o vacía (prohibido)")
        elif ch0.settings.psk != psk:
            errores.append("la PSK leída del canal primario no coincide con la clave privada configurada")

        for idx, ch in enumerate(nodo.channels[1:], start=1):
            if ch.role != channel_pb2.Channel.Role.DISABLED:
                errores.append(f"canal secundario {idx} sigue activo (role={ch.role})")
            if ch.settings.psk == PSK_DEFECTO:
                errores.append(f"canal secundario {idx} conserva clave por defecto AQ==")

    fw_ver = _extraer_fw_version(interfaz)
    if fw_ver is None:
        advertencias.append("el nodo no informó metadata.firmware_version")
    elif not fw_ver.startswith(perfil.version_fw_esperada_prefijo):
        msg = f"firmware {fw_ver!r} no comienza con {perfil.version_fw_esperada_prefijo!r}"
        if permitir_stock:
            advertencias.append(msg)
        else:
            errores.append(msg)

    return ResultadoVerificacion(
        node_id=_extraer_node_id(interfaz),
        firmware_version=fw_ver,
        errores=errores,
        advertencias=advertencias,
    )


def actualizar_inventario(
    ruta_csv: Path,
    *,
    etiqueta: str,
    tipo: str,
    node_id: int | None,
    hw_version: str | None = None,
    reasignar_node_id: bool = False,
) -> str:
    """Actualiza o agrega una fila en `config/nodos/inventario.csv` preservando comentarios `#`."""
    etiqueta = etiqueta.strip()
    tipo = tipo.strip().lower()
    if not etiqueta:
        raise ErrorConfiguracion("la etiqueta no puede estar vacía")
    if tipo not in TIPOS_INVENTARIO_VALIDOS:
        raise ErrorConfiguracion(f"tipo inválido {tipo!r}")

    ruta = Path(ruta_csv)
    comentarios: list[str] = []
    encabezado = list(ENCABEZADO_INVENTARIO)
    filas: list[list[str]] = []

    if ruta.is_file():
        lineas = ruta.read_text(encoding="utf-8-sig").splitlines()
        vio_encabezado = False
        for linea in lineas:
            if not linea.strip() or linea.lstrip().startswith("#"):
                if not vio_encabezado:
                    comentarios.append(linea)
                continue
            fila = [c.strip() for c in next(csv.reader([linea]))]
            if not vio_encabezado:
                if tuple(c.lower() for c in fila[:4]) != ENCABEZADO_INVENTARIO:
                    raise ErrorConfiguracion(f"{ruta}: encabezado inválido {fila!r}")
                encabezado = list(ENCABEZADO_INVENTARIO)
                vio_encabezado = True
                continue
            fila_norm = (fila + ["", "", "", ""])[:4]
            filas.append(fila_norm)
    else:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        comentarios.append("# Inventario versionado de equipos LoRa Beacon (D27, D72, D79). SIN datos personales.")

    node_hex = formatear_node_id(node_id) if node_id is not None else ""

    # Validar colisión de node_id con otra etiqueta
    if node_id is not None:
        for fila in filas:
            otro_nid = parsear_node_id(fila[2])
            if otro_nid == node_id and fila[0] != etiqueta:
                if reasignar_node_id:
                    fila[2] = ""
                else:
                    raise ErrorConfiguracion(
                        f"el node_id {node_hex} ya está asignado a {fila[0]!r} en {ruta} "
                        "(usa --reasignar-node-id si corresponde moverlo)"
                    )

    encontrada = False
    accion = "alta"
    for fila in filas:
        if fila[0] == etiqueta:
            encontrada = True
            fila[1] = tipo
            if node_id is not None:
                anterior = fila[2]
                fila[2] = node_hex
                accion = "sin cambios" if anterior.lower() == node_hex.lower() else f"actualizado ({anterior or 'vacío'} -> {node_hex})"
            else:
                accion = "sin cambios (sin node_id)"
            if hw_version:
                fila[3] = hw_version.strip()
            break

    if not encontrada:
        filas.append([etiqueta, tipo, node_hex, (hw_version or "").strip()])
        accion = f"alta ({node_hex or 'sin node_id'})"

    salida_lineas = list(comentarios)
    salida_lineas.append(",".join(encabezado))
    for fila in filas:
        salida_lineas.append(",".join(fila))
    ruta.write_text("\n".join(salida_lineas) + "\n", encoding="utf-8")
    return accion


def _conectar(puerto: str | None, tcp: str | None) -> Any:
    if tcp:
        from meshtastic.tcp_interface import TCPInterface

        if ":" in tcp:
            host, puerto_str = tcp.rsplit(":", 1)
            return TCPInterface(hostname=host, portNumber=int(puerto_str))
        return TCPInterface(hostname=tcp)

    from meshtastic.serial_interface import SerialInterface

    return SerialInterface(devPath=puerto)


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Configura y verifica un nodo LoRa Beacon (RAK4631 / Meshtastic 2.7.26) según perfil versionado."
    )
    parser.add_argument("--modo", required=True, choices=MODOS_VALIDOS, help="Perfil de operación del nodo.")
    parser.add_argument("--etiqueta", required=True, help="Etiqueta física impresa en carcasa (ej. LB-01).")
    parser.add_argument("--puerto", default=None, help="Puerto serie del nodo (ej. COM5). Autodetecta si se omite.")
    parser.add_argument("--tcp", default=None, help="Host[:puerto] para conexión TCP (pruebas).")
    parser.add_argument(
        "--clave-archivo",
        type=Path,
        default=CLAVE_LOCAL_DEFECTO,
        help="Archivo TOML local con psk_base64 (por defecto config/canal.local.toml).",
    )
    parser.add_argument(
        "--inventario",
        type=Path,
        default=INVENTARIO_DEFECTO,
        help="Ruta al CSV de inventario (por defecto config/nodos/inventario.csv).",
    )
    parser.add_argument("--dir-nodos", type=Path, default=DIR_NODOS_DEFECTO, help=argparse.SUPPRESS)
    parser.add_argument("--hw-version", default=None, help="Sobreescribe hw_version en el inventario.")
    parser.add_argument("--tx-power", type=int, default=None, help="Potencia conducida en dBm (1..22).")
    parser.add_argument("--ganancia-dbi", type=float, default=None, help="Ganancia de antena en dBi.")
    parser.add_argument("--perdida-db", type=float, default=None, help="Pérdida de pigtail/cable en dB.")
    parser.add_argument("--modo-normativo-eirp", action="store_true", default=None, help="Exige EIRP <= 27 dBm (SUBTEL). Repetidor y gateway lo usan siempre (D114).")
    parser.add_argument("--permisivo-eirp", action="store_true", help="Solo wearable en pruebas de banco: permite hasta hw_max_tx_power_dbm y avisa si EIRP > 27 dBm (D114).")
    parser.add_argument("--gateway-node-id", default=None, help="Node ID preferido del gateway (!xxxxxxxx, D100).")
    parser.add_argument("--espera-paso2", type=float, default=3.0, help="Espera entre paso 1 y paso 2 (s).")
    parser.add_argument("--dry-run", action="store_true", help="Valida perfil, EIRP y PSK sin conectar al nodo.")
    parser.add_argument("--solo-verificar", action="store_true", help="Solo lee y verifica el nodo sin escribir.")
    parser.add_argument("--permitir-stock", action="store_true", help="Acepta firmware distinto a 2.7.26-lb.* (ej. B-02).")
    parser.add_argument("--no-inventario", action="store_true", help="No modifica inventario.csv.")
    parser.add_argument("--reasignar-node-id", action="store_true", help="Permite reasignar un node_id ya usado.")
    return parser


def main(
    argv: list[str] | None = None,
    *,
    fabrica_conexion: Callable[[str | None, str | None], Any] | None = None,
) -> int:
    args = construir_parser().parse_args(argv)
    if args.puerto and args.tcp:
        print("ERROR: indica --puerto o --tcp, no ambos.", file=sys.stderr)
        return 2

    normativo_override: bool | None = None
    if args.modo_normativo_eirp:
        normativo_override = True
    elif args.permisivo_eirp:
        normativo_override = False

    try:
        if args.gateway_node_id is not None:
            parsear_node_id(args.gateway_node_id)
        perfil = cargar_perfil(
            args.modo,
            dir_nodos=args.dir_nodos,
            tx_power=args.tx_power,
            ganancia_dbi=args.ganancia_dbi,
            perdida_db=args.perdida_db,
            hw_version=args.hw_version,
            modo_normativo_eirp=normativo_override,
        )
        psk = cargar_psk(ruta_clave=args.clave_archivo)
    except ErrorConfiguracion as exc:
        print(f"ERROR de configuración: {exc}", file=sys.stderr)
        return 1

    modo_eirp_txt = "normativo SUBTEL" if perfil.modo_normativo_eirp else "permisivo prototipo (D98)"
    gw_txt = f" | gw_preferido={args.gateway_node_id}" if args.gateway_node_id else ""
    print(
        f"Perfil={perfil.modo} | rol={perfil.role} | rebroadcast={perfil.rebroadcast_mode} | region={perfil.region} | "
        f"preset={perfil.modem_preset} | canal={perfil.canal_nombre!r} | psk_sha256={huella_psk(psk)} | "
        f"tx={perfil.tx_power_dbm} dBm + ant={perfil.antena_ganancia_dbi} dBi - cable={perfil.perdida_cable_db} dB "
        f"=> EIRP={perfil.eirp_dbm:.2f} dBm (max {perfil.eirp_max_dbm:.2f} dBm, {modo_eirp_txt}){gw_txt}"
    )

    if args.dry_run:
        print("DRY-RUN OK: validación regulatoria y de clave privada superada.")
        return 0

    print("ATENCIÓN RF: verifica que la antena LoRa (carga 50 ohm) esté firmemente conectada antes de transmitir.")
    conectar = fabrica_conexion or _conectar
    interfaz = None
    try:
        interfaz = conectar(args.puerto, args.tcp)
        if not args.solo_verificar:
            interfaz = aplicar_configuracion(
                interfaz,
                perfil,
                psk,
                fabrica_reconexion=lambda: conectar(args.puerto, args.tcp),
                espera_paso2_s=args.espera_paso2,
            )
            if args.espera_paso2 > 0:
                time.sleep(min(args.espera_paso2, 2.0))

        resultado = verificar_configuracion(
            interfaz,
            perfil,
            psk,
            permitir_stock=args.permitir_stock,
        )
    except Exception as exc:
        print(f"ERROR comunicando con el nodo: {exc}", file=sys.stderr)
        return 1
    finally:
        if interfaz is not None:
            try:
                interfaz.close()
            except Exception:
                pass

    for adv in resultado.advertencias:
        print(f"AVISO: {adv}")

    if not resultado.ok:
        for err in resultado.errores:
            print(f"FALLO verificación: {err}", file=sys.stderr)
        return 1

    node_txt = formatear_node_id(resultado.node_id) if resultado.node_id is not None else "desconocido"
    print(f"VERIFICACIÓN OK: etiqueta={args.etiqueta} | node_id={node_txt} | fw={resultado.firmware_version or 'n/d'}")

    if not args.no_inventario:
        try:
            accion = actualizar_inventario(
                args.inventario,
                etiqueta=args.etiqueta,
                tipo=perfil.tipo_inventario,
                node_id=resultado.node_id,
                hw_version=perfil.hw_version,
                reasignar_node_id=args.reasignar_node_id,
            )
            print(f"Inventario ({args.inventario}): {accion}")
        except ErrorConfiguracion as exc:
            print(f"ERROR actualizando inventario: {exc}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
