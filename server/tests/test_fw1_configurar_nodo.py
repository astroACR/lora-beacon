"""Pruebas automatizadas de configuración versionada FW1 (D72, FMEA-03, B-02)."""

from __future__ import annotations

import base64
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from meshtastic.protobuf import channel_pb2, config_pb2, localonly_pb2, mesh_pb2

from lora_beacon.ingest.inventario import leer_inventario

RAIZ = Path(__file__).resolve().parents[2]
SCRIPT_CONFIG = RAIZ / "scripts" / "configurar_nodo.py"
DIR_NODOS = RAIZ / "config" / "nodos"


def _cargar_modulo():
    spec = importlib.util.spec_from_file_location("configurar_nodo", SCRIPT_CONFIG)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules["configurar_nodo"] = mod
    spec.loader.exec_module(mod)
    return mod


cn = _cargar_modulo()
PSK_VALIDA = bytes(range(1, 33))
PSK_VALIDA_B64 = base64.b64encode(PSK_VALIDA).decode("ascii")


class _FakeNode:
    def __init__(self, *, simular_bug_router: bool = False) -> None:
        self.localConfig = localonly_pb2.LocalConfig()
        self.moduleConfig = localonly_pb2.LocalModuleConfig()
        self.channels = [channel_pb2.Channel(index=i) for i in range(8)]
        self.channels[0].role = channel_pb2.Channel.Role.PRIMARY
        self.channels[0].settings.psk = b"\x01"
        self.channels[1].role = channel_pb2.Channel.Role.SECONDARY
        self.channels[1].settings.name = "LongFast"
        self.channels[1].settings.psk = b"\x01"
        self.simular_bug_router = simular_bug_router
        self.escrituras_config: list[str] = []
        self.escrituras_canal: list[int] = []
        self._bug_disparado = False

    def writeConfig(self, config_name: str) -> None:
        self.escrituras_config.append(config_name)
        if config_name == "device" and self.simular_bug_router and not self._bug_disparado:
            if self.localConfig.device.role == config_pb2.Config.DeviceConfig.Role.ROUTER:
                # Simula NodeDB.cpp:949-955 de Meshtastic 2.7.26 al cambiar a ROUTER
                self.localConfig.device.rebroadcast_mode = (
                    config_pb2.Config.DeviceConfig.RebroadcastMode.CORE_PORTNUMS_ONLY
                )
                self._bug_disparado = True

    def writeChannel(self, channelIndex: int, adminIndex: int = 0) -> None:
        self.escrituras_canal.append(channelIndex)

    def requestConfig(self) -> None:
        pass

    def requestChannels(self) -> None:
        pass


class _FakeInterfaz:
    def __init__(
        self,
        *,
        node_num: int = 0x4C420001,
        fw_version: str = "2.7.26-lb.0",
        simular_bug_router: bool = False,
    ) -> None:
        self.localNode = _FakeNode(simular_bug_router=simular_bug_router)
        self.myInfo = mesh_pb2.MyNodeInfo(my_node_num=node_num)
        self.metadata = SimpleNamespace(firmware_version=fw_version)
        self.cerrada = False

    def close(self) -> None:
        self.cerrada = True


@pytest.mark.parametrize(
    ("modo", "rol", "rebroadcast", "tx", "eirp"),
    [
        ("wearable", "CLIENT_MUTE", "NONE", 22, 24.0),
        ("repetidor", "ROUTER", "ALL", 21, 26.3),
        ("gateway", "CLIENT", "ALL", 21, 26.3),
    ],
)
def test_perfiles_versionados_validos(modo: str, rol: str, rebroadcast: str, tx: int, eirp: float) -> None:
    perfil = cn.cargar_perfil(modo, dir_nodos=DIR_NODOS)
    assert perfil.region == "ANZ"
    assert perfil.modem_preset == "SHORT_SLOW"
    assert perfil.canal_nombre == "cbpmesh"
    assert perfil.role == rol
    assert perfil.rebroadcast_mode == rebroadcast
    assert perfil.device_telemetry_enabled is False
    assert perfil.button_gpio == 31
    assert perfil.tx_power_dbm == tx
    assert perfil.eirp_dbm == pytest.approx(eirp)
    assert perfil.eirp_dbm <= 27.0


def test_reglas_regulatorias_fmea_03(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(cn.ErrorConfiguracion, match="1 W"):
        cn.cargar_perfil("wearable", dir_nodos=DIR_NODOS, tx_power=0)
    with pytest.raises(cn.ErrorConfiguracion, match="tope de hardware"):
        cn.cargar_perfil("wearable", dir_nodos=DIR_NODOS, tx_power=23)
    # D114: el permisivo (solo wearable de banco) admite 22 dBm + 5,8 dBi pero avisa; normativo rechaza > 27 dBm.
    permisivo = cn.cargar_perfil("wearable", dir_nodos=DIR_NODOS, tx_power=22, ganancia_dbi=5.8, perdida_db=0.5)
    assert permisivo.eirp_dbm == pytest.approx(27.3)
    assert "AVISO D114" in capsys.readouterr().err
    with pytest.raises(cn.ErrorConfiguracion, match="SUBTEL"):
        cn.cargar_perfil(
            "wearable", dir_nodos=DIR_NODOS, tx_power=22, ganancia_dbi=5.8, perdida_db=0.5, modo_normativo_eirp=True
        )
    ok = cn.cargar_perfil("repetidor", dir_nodos=DIR_NODOS, tx_power=21, ganancia_dbi=5.8, perdida_db=0.5)
    assert ok.eirp_dbm == pytest.approx(26.3) and ok.modo_normativo_eirp
    assert capsys.readouterr().err == ""


def test_d114_repetidor_y_gateway_siempre_normativos() -> None:
    for modo in ("repetidor", "gateway"):
        # Sin bandera: el perfil versionado ya es normativo y 22 dBm con la antena de 5,8 dBi pasa de 27 dBm.
        with pytest.raises(cn.ErrorConfiguracion, match="SUBTEL"):
            cn.cargar_perfil(modo, dir_nodos=DIR_NODOS, tx_power=22, ganancia_dbi=5.8, perdida_db=0.5)
        with pytest.raises(cn.ErrorConfiguracion, match="D114"):
            cn.cargar_perfil(modo, dir_nodos=DIR_NODOS, modo_normativo_eirp=False)


def test_carga_y_validacion_psk(tmp_path: Path) -> None:
    archivo = tmp_path / "canal.local.toml"
    archivo.write_text(f'[canal]\npsk_base64 = "{PSK_VALIDA_B64}"\n', encoding="utf-8")
    assert cn.cargar_psk(ruta_clave=archivo, env={}) == PSK_VALIDA

    # Variable de entorno como respaldo
    assert cn.cargar_psk(ruta_clave=tmp_path / "no_existe.toml", env={"LORA_BEACON_PSK": PSK_VALIDA_B64}) == PSK_VALIDA

    # Clave por defecto AQ== prohibida
    archivo.write_text('[canal]\npsk_base64 = "AQ=="\n', encoding="utf-8")
    with pytest.raises(cn.ErrorConfiguracion, match="AQ=="):
        cn.cargar_psk(ruta_clave=archivo, env={})

    # Largo distinto a 32 bytes prohibido
    corta = base64.b64encode(b"1234567890123456").decode("ascii")
    archivo.write_text(f'[canal]\npsk_base64 = "{corta}"\n', encoding="utf-8")
    with pytest.raises(cn.ErrorConfiguracion, match="32 bytes"):
        cn.cargar_psk(ruta_clave=archivo, env={})


def test_dry_run_no_imprime_clave(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setenv("LORA_BEACON_PSK", PSK_VALIDA_B64)
    rc = cn.main(
        [
            "--modo",
            "wearable",
            "--etiqueta",
            "LB-01",
            "--clave-archivo",
            str(tmp_path / "inexistente.toml"),
            "--dry-run",
        ]
    )
    assert rc == 0
    salida = capsys.readouterr()
    assert PSK_VALIDA_B64 not in salida.out
    assert PSK_VALIDA_B64 not in salida.err
    assert cn.huella_psk(PSK_VALIDA) in salida.out


def test_repetidor_fuerza_paso2_rebroadcast_all_y_verifica(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LORA_BEACON_PSK", PSK_VALIDA_B64)
    inv = tmp_path / "inventario.csv"
    inv.write_text(
        "# Comentario preservado\netiqueta,tipo,node_id,hw_version\nLB-RP-01,repetidor,,\n",
        encoding="utf-8",
    )
    conexiones: list[_FakeInterfaz] = []

    def fabrica(_puerto: str | None, _tcp: str | None) -> _FakeInterfaz:
        if not conexiones:
            iface = _FakeInterfaz(node_num=0x4C420099, fw_version="2.7.26-lb.0", simular_bug_router=True)
        else:
            # En reconexión conserva lo ya escrito en el nodo
            iface = conexiones[-1]
            iface.cerrada = False
        conexiones.append(iface)
        return iface

    rc = cn.main(
        [
            "--modo",
            "repetidor",
            "--etiqueta",
            "LB-RP-01",
            "--puerto",
            "COM99",
            "--clave-archivo",
            str(tmp_path / "inexistente.toml"),
            "--inventario",
            str(inv),
            "--espera-paso2",
            "0",
        ],
        fabrica_conexion=fabrica,
    )
    assert rc == 0
    nodo = conexiones[-1].localNode
    assert nodo.escrituras_config.count("device") == 2
    assert nodo.localConfig.device.rebroadcast_mode == config_pb2.Config.DeviceConfig.RebroadcastMode.ALL
    assert nodo.channels[0].settings.name == "cbpmesh"
    assert nodo.channels[0].settings.psk == PSK_VALIDA
    assert nodo.channels[1].role == channel_pb2.Channel.Role.DISABLED

    # El inventario queda legible por server/lora_beacon/ingest/inventario.py
    equipos = leer_inventario(inv)
    assert len(equipos) == 1
    assert equipos[0].etiqueta == "LB-RP-01"
    assert equipos[0].node_id == 0x4C420099
    assert "# Comentario preservado" in inv.read_text(encoding="utf-8")


def test_verificacion_falla_si_rebroadcast_queda_en_core_o_canal_default() -> None:
    perfil = cn.cargar_perfil("repetidor", dir_nodos=DIR_NODOS)
    iface = _FakeInterfaz(fw_version="2.7.26-lb.0")
    cn.aplicar_configuracion(iface, perfil, PSK_VALIDA, espera_paso2_s=0)
    # Simula fallo regresivo en el nodo
    iface.localNode.localConfig.device.rebroadcast_mode = (
        config_pb2.Config.DeviceConfig.RebroadcastMode.CORE_PORTNUMS_ONLY
    )
    res = cn.verificar_configuracion(iface, perfil, PSK_VALIDA, refrescar=False)
    assert not res.ok
    assert any("rebroadcast_mode" in e for e in res.errores)


def test_actualizar_inventario_rechaza_node_id_duplicado(tmp_path: Path) -> None:
    inv = tmp_path / "inventario.csv"
    inv.write_text("etiqueta,tipo,node_id,hw_version\nLB-01,wearable,!4c420101,rev-a-rak4631\n", encoding="utf-8")

    with pytest.raises(cn.ErrorConfiguracion, match="LB-01"):
        cn.actualizar_inventario(inv, etiqueta="LB-02", tipo="wearable", node_id=0x4C420101)

    accion = cn.actualizar_inventario(
        inv,
        etiqueta="LB-02",
        tipo="wearable",
        node_id=0x4C420101,
        hw_version="rev-a-rak4631",
        reasignar_node_id=True,
    )
    assert "alta" in accion
    equipos = {e.etiqueta: e for e in leer_inventario(inv)}
    assert equipos["LB-01"].node_id is None
    assert equipos["LB-02"].node_id == 0x4C420101
