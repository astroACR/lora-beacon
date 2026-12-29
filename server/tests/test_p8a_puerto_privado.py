"""Pruebas del decodificador/codificador del puerto privado 300 (formatos 1 a 3; D60–D62, D99, D125)."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from lora_beacon.db.modelos import TipoEvento
from lora_beacon.ingest import _lorabeacon_pb2 as pb
from lora_beacon.ingest import puerto_privado as pp
from lora_beacon.ingest.modelo import ErrorEvento, EventoRadio
from lora_beacon.ingest.puerto_privado import EstadoLocal, Modo

RAIZ = Path(__file__).resolve().parents[2]
VECTORES_PATH = RAIZ / "proto" / "vectores" / "formato1.json"
VECTORES = json.loads(VECTORES_PATH.read_text(encoding="utf-8"))["vectores"]

NODE_ID = 0x4C420101
TS_RX = datetime(2026, 12, 15, 15, 0, 5, tzinfo=timezone(timedelta(hours=-3)))


def _iso_utc(dt: datetime | None) -> str | None:
    return None if dt is None else dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.mark.parametrize("vector", VECTORES, ids=[v["nombre"] for v in VECTORES])
def test_interpretar_crudo_coincide_con_formato1_json(vector: dict) -> None:
    crudo = bytes.fromhex(vector["hex"])
    assert pp.interpretar_crudo(crudo) == vector["esperado"]


SIN_EVENTO = ("robustez_truncado", "robustez_vacio", "legado_termica")


@pytest.mark.parametrize(
    "vector",
    [v for v in VECTORES if v["nombre"] not in SIN_EVENTO],
    ids=[v["nombre"] for v in VECTORES if v["nombre"] not in SIN_EVENTO],
)
def test_decodificar_vectores_validos_a_evento_radio(vector: dict, caplog: pytest.LogCaptureFixture) -> None:
    crudo = bytes.fromhex(vector["hex"])
    esp = vector["esperado"]

    with caplog.at_level(logging.WARNING):
        ev = pp.decodificar(crudo, node_id=NODE_ID, ts_rx=TS_RX, rssi=-88, snr=5.25, hops=1)

    assert isinstance(ev, EventoRadio)
    assert ev.node_id == NODE_ID
    assert ev.ts_rx == TS_RX
    assert ev.rssi == -88
    assert ev.snr == 5.25
    assert ev.hops == 1
    assert str(ev.tipo) == esp["tipo"]
    assert _iso_utc(ev.ts_tx) == esp["ts_tx"]

    if ev.tipo in (TipoEvento.MAYDAY, TipoEvento.CANCELACION):
        assert ev.mayday_id == esp["mayday_id"]
        assert ev.n_envio == esp["n_envio"]
        assert ev.lat == esp["lat"]
        assert ev.lon == esp["lon"]
        assert ev.alt_m == esp["alt_m"]
        assert _iso_utc(ev.ts_fix) == esp["ts_fix"]
    elif ev.tipo is TipoEvento.LATIDO:
        assert str(ev.modo) == esp["modo"]
        assert str(ev.estado_local) == esp["estado_local"]
        assert ev.contador == esp["contador"]
        assert ev.tiene_clave_gw == esp["tiene_clave_gw"]
        assert ev.mayday_id == esp["mayday_id"]
        assert ev.temp_c is None  # D125
        assert ev.numero_servicio == esp.get("numero_servicio")
        assert ev.bat_pct == esp.get("bat_pct")
    elif ev.tipo is TipoEvento.INMOVIL:
        assert ev.seg_quieto == esp["seg_quieto"]
        assert _iso_utc(ev.ts_ultimo_movimiento) == esp["ts_ultimo_movimiento"]
    elif ev.tipo is TipoEvento.CONFIRMACION:
        assert ev.mayday_id == esp["mayday_id"]

    if vector["nombre"] == "formato_futuro":
        assert "formato 4 mayor" in caplog.text


def test_robustez_truncado_y_vacio() -> None:
    assert issubclass(pp.ErrorFormato, ErrorEvento)

    truncado = bytes.fromhex(next(v["hex"] for v in VECTORES if v["nombre"] == "robustez_truncado"))
    assert pp.interpretar_crudo(truncado) == {"error": "DecodeError"}
    with pytest.raises(pp.ErrorFormato):
        pp.decodificar(truncado, node_id=NODE_ID, ts_rx=TS_RX)

    assert pp.interpretar_crudo(b"") == {"tipo": None, "formato": 0, "ts_tx": None, "nota": "payload vacío"}
    with pytest.raises(pp.ErrorFormato):
        pp.decodificar(b"", node_id=NODE_ID, ts_rx=TS_RX)


def test_paquete_sin_cuerpo_o_mayday_id_cero_fallan() -> None:
    solo_sobre = pb.Paquete(formato=1, ts_tx=1_797_357_600).SerializeToString()
    assert pp.interpretar_crudo(solo_sobre)["tipo"] is None
    with pytest.raises(pp.ErrorFormato, match="sin cuerpo"):
        pp.decodificar(solo_sobre, node_id=NODE_ID, ts_rx=TS_RX)

    p_mayday_cero = pb.Paquete(formato=1, ts_tx=1_797_357_600)
    p_mayday_cero.mayday.mayday_id = 0
    p_mayday_cero.mayday.SetInParent()
    with pytest.raises(pp.ErrorFormato, match="mayday_id"):
        pp.decodificar(p_mayday_cero.SerializeToString(), node_id=NODE_ID, ts_rx=TS_RX)


def test_ida_y_vuelta_de_todos_los_codificadores() -> None:
    t_tx = datetime(2026, 12, 15, 18, 0, 0, tzinfo=UTC)
    t_fix = datetime(2026, 12, 15, 17, 59, 45, tzinfo=UTC)

    # Mayday con posición y sin posición
    crudo_m1 = pp.codificar_mayday(
        ts_tx=t_tx, mayday_id=0xA1B2C3D4, n_envio=2, lat=-33.0472001, lon=-71.6127003, alt_m=412, ts_fix=t_fix
    )
    ev_m1 = pp.decodificar(crudo_m1, node_id=NODE_ID, ts_rx=TS_RX)
    assert (ev_m1.tipo, ev_m1.mayday_id, ev_m1.n_envio, ev_m1.lat, ev_m1.lon, ev_m1.alt_m, ev_m1.ts_fix) == (
        TipoEvento.MAYDAY, 0xA1B2C3D4, 2, -33.0472001, -71.6127003, 412, t_fix
    )

    crudo_m2 = pp.codificar_mayday(ts_tx=None, mayday_id=0x13572468)
    ev_m2 = pp.decodificar(crudo_m2, node_id=NODE_ID, ts_rx=TS_RX)
    assert (ev_m2.tipo, ev_m2.ts_tx, ev_m2.lat, ev_m2.lon, ev_m2.ts_fix) == (
        TipoEvento.MAYDAY, None, None, None, None
    )

    # Cancelación
    crudo_c = pp.codificar_cancelacion(
        ts_tx=t_tx, mayday_id=0xA1B2C3D4, n_envio=1, lat=-33.0475, lon=-71.6131, alt_m=405, ts_fix=None
    )
    ev_c = pp.decodificar(crudo_c, node_id=NODE_ID, ts_rx=TS_RX)
    assert (ev_c.tipo, ev_c.mayday_id, ev_c.n_envio, ev_c.ts_fix) == (TipoEvento.CANCELACION, 0xA1B2C3D4, 1, None)

    crudo_l0 = pp.codificar_latido(
        ts_tx=t_tx, modo=Modo.WEARABLE, estado=EstadoLocal.QUIETO, contador=0, clave_gateway=False
    )
    ev_l0 = pp.decodificar(crudo_l0, node_id=NODE_ID, ts_rx=TS_RX)
    assert ev_l0.temp_c is None and ev_l0.mayday_id is None and ev_l0.tiene_clave_gw is False

    crudo_ln = pp.codificar_latido(
        ts_tx=t_tx, modo=Modo.REPETIDOR, estado=EstadoLocal.SIN_DATO, contador=15, clave_gateway=True
    )
    ev_ln = pp.decodificar(crudo_ln, node_id=NODE_ID, ts_rx=TS_RX)
    assert ev_ln.temp_c is None and ev_ln.modo is Modo.REPETIDOR and ev_ln.numero_servicio is None

    # Latido con numero_servicio y bat_pct (campos 7 y 8, Formato 2 D91/D99)
    crudo_ls = pp.codificar_latido(
        ts_tx=t_tx,
        modo=Modo.WEARABLE,
        estado=EstadoLocal.MOVIMIENTO,
        contador=4,
        clave_gateway=True,
        numero_servicio=623,
        bat_pct=77,
    )
    ev_ls = pp.decodificar(crudo_ls, node_id=NODE_ID, ts_rx=TS_RX)
    assert ev_ls.numero_servicio == 623
    assert ev_ls.bat_pct == 77
    assert pp.interpretar_crudo(crudo_ls)["numero_servicio"] == 623
    assert pp.interpretar_crudo(crudo_ls)["bat_pct"] == 77

    # Confirmacion de Mayday (Formato 2, D99)
    crudo_conf = pp.codificar_confirmacion(ts_tx=t_tx, mayday_id=0xA1B2C3D4)
    ev_conf = pp.decodificar(crudo_conf, node_id=NODE_ID, ts_rx=TS_RX)
    assert ev_conf.tipo is TipoEvento.CONFIRMACION and ev_conf.mayday_id == 0xA1B2C3D4
    assert pp.interpretar_crudo(crudo_conf)["mayday_id"] == 0xA1B2C3D4

    # Inmovilidad y apagado térmico (D125, D126)
    crudo_inm = pp.codificar_inmovilidad(ts_tx=t_tx, seg_quieto=165, ts_inicio=t_fix)
    ev_inm = pp.decodificar(crudo_inm, node_id=NODE_ID, ts_rx=TS_RX)
    assert (ev_inm.tipo, ev_inm.seg_quieto, ev_inm.ts_ultimo_movimiento) == (TipoEvento.INMOVIL, 165, t_fix)

    crudo_ap = pp.codificar_apagado_termico(ts_tx=t_tx)
    ev_ap = pp.decodificar(crudo_ap, node_id=NODE_ID, ts_rx=TS_RX)
    assert (ev_ap.tipo, ev_ap.ts_tx, ev_ap.temp_c) == (TipoEvento.APAGADO_TERMICO, t_tx, None)


def test_d125_termica_antigua_no_genera_evento() -> None:
    crudo = bytes.fromhex(next(v["hex"] for v in VECTORES if v["nombre"] == "legado_termica"))
    with pytest.raises(pp.ErrorFormato, match="sin cuerpo"):
        pp.decodificar(crudo, node_id=NODE_ID, ts_rx=TS_RX)


def test_copia_proto_y_vectores_en_firmware_coinciden() -> None:
    lb_dir = RAIZ / "firmware" / "src" / "modules" / "lorabeacon"
    if not lb_dir.exists():
        pytest.skip("Submódulo firmware/ no inicializado")
    fw_proto_dir = lb_dir / "proto"
    # Como texto: en Windows Git puede dejar CRLF en una copia y LF en la otra.
    for copia, original in (
        (fw_proto_dir / "lorabeacon.proto", RAIZ / "proto" / "lorabeacon.proto"),
        (fw_proto_dir / "formato1.json", VECTORES_PATH),
    ):
        assert copia.read_text(encoding="utf-8") == original.read_text(encoding="utf-8")
