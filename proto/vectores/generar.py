# /// script
# requires-python = ">=3.12"
# dependencies = ["grpcio-tools>=1.66"]
# ///
"""Vectores de prueba del puerto privado, formatos 1 a 3 (proto/lorabeacon.proto; D60–D62, D99, D125).

Uso (desde la raíz del repositorio):
    uv run proto/vectores/generar.py              # escribe proto/vectores/formato1.json
    uv run proto/vectores/generar.py --verificar  # falla si el JSON no coincide con lo que genera

Cómo se generan:
1. Compila el .proto real con el protoc de grpcio-tools (en una carpeta temporal).
2. Arma cada mensaje desde una especificación en unidades humanas (grados, °C, horas UTC).
3. Codifica, decodifica de vuelta e interpreta. La interpretación se compara con lo esperado, que sale
   de la especificación y no del decodificador: si el .proto o las conversiones cambian, falla.
4. Los vectores `legado_*` son bytes fijos que mandaba el firmware antes de D125 (con temperatura). Prueban
   que el decodificador actual los acepta e ignora la temperatura; su interpretación esperada va escrita.

El nombre del archivo (formato1.json) se mantiene porque lo leen las pruebas del servidor y del firmware.

`grpcio-tools` es solo para este script: no es dependencia del servidor ni del firmware.
El firmware comprueba los mismos bytes con nanopb en su prueba nativa (docs/plan-firmware.md).
"""

from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import json
import sys
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from google.protobuf.message import DecodeError
from grpc_tools import protoc

AQUI = Path(__file__).resolve().parent
PROTO_DIR = AQUI.parent
SALIDA = AQUI / "formato1.json"

T0 = datetime(2026, 12, 15, 18, 0, 0, tzinfo=UTC)  # hora del escenario (ficticia)
ID_A = 0xA1B2C3D4  # mayday A del wearable
ID_B = 0x5E6F7081  # mayday B del mismo wearable, después de cancelar A
ID_X = 0x0BADF00D  # mayday que nunca llegó al servidor (solo llega su cancelación)


def t(seg: int) -> datetime:
    return T0 + timedelta(seconds=seg)


POS_1 = dict(lat=-33.0472001, lon=-71.6127003, alt_m=412, ts_fix=t(-20))
POS_2 = dict(lat=-33.0475120, lon=-71.6131458, alt_m=405, ts_fix=t(90))

DIRECTO = {"portnum": 300, "to": "gateway", "want_ack": True, "want_response": False,
           "nota": "El mismo payload sale además en difusión por el canal privado (D28)."}
DIFUSION = {"portnum": 300, "to": "difusión", "want_ack": False}

# Cada vector: nombre, descripción, paquete Meshtastic de contexto, lo que debe hacer el servidor
# (reglas ya decididas) y el contenido en unidades humanas.
VECTORES: list[dict] = [
    dict(nombre="mayday_primer_envio", paquete=DIRECTO,
         descripcion="Mayday A, primer envío, con última posición y hora válidas.",
         servidor="D50 regla 1: alarma nueva con clave (node_id, 0xA1B2C3D4). La copia en difusión es regla 2.",
         formato=1, ts_tx=t(0), cuerpo="mayday", mayday_id=ID_A, n_envio=0, pos=POS_1),
    dict(nombre="latido_en_mayday", paquete=DIFUSION,
         descripcion="Latido del mismo wearable durante el mayday A: inmóvil y con el mayday activo.",
         servidor="D51: el mayday activo es una copia más (regla 2). D55: 'inmóvil' inicia la inmovilidad si no había.",
         formato=1, ts_tx=t(30), cuerpo="latido", modo="WEARABLE", estado="INMOVIL", contador=42,
         clave_gateway=True, mayday_activo=ID_A),
    dict(nombre="mayday_copia", paquete=DIRECTO,
         descripcion="Repetición del firmware del mayday A (cada T_latido, sin ACK): mismo id, n_envio 1.",
         servidor="D50 regla 2: copia; se registra para medir la entrega, no crea alarma ni reabre una cerrada.",
         formato=1, ts_tx=t(60), cuerpo="mayday", mayday_id=ID_A, n_envio=1, pos=POS_1),
    dict(nombre="cancelacion", paquete=DIRECTO,
         descripcion="Cancelación del mayday A, con una posición más nueva.",
         servidor="D50 regla 3: cancela la alarma A y ninguna otra. D67: antigüedad = ts_rx − (ts_tx − ts_fix) = ts_rx − 5 s.",
         formato=1, ts_tx=t(95), cuerpo="cancelacion", mayday_id=ID_A, n_envio=0, pos=POS_2),
    dict(nombre="cancelacion_copia", paquete=DIRECTO,
         descripcion="Repetición de la cancelación A (sin ACK todavía).",
         servidor="D50 regla 3: clave conocida y ya cancelada; no cambia nada.",
         formato=1, ts_tx=t(155), cuerpo="cancelacion", mayday_id=ID_A, n_envio=1, pos=POS_2),
    dict(nombre="mayday_nuevo_tras_cancelar", paquete=DIRECTO,
         descripcion="Mayday B del mismo wearable, después de cancelar A: id nuevo.",
         servidor="D50 regla 1: alarma nueva. Una copia atrasada de la cancelación A no la cancela (regla 3).",
         formato=1, ts_tx=t(400), cuerpo="mayday", mayday_id=ID_B, n_envio=0, pos=POS_2),
    dict(nombre="cancelacion_sin_mayday", paquete=DIRECTO,
         descripcion="Cancelación de un mayday X que nunca llegó al servidor.",
         servidor="D50 regla 4: crea la alarma ya 'cancelada por bombero', con la posición de la cancelación.",
         formato=1, ts_tx=t(500), cuerpo="cancelacion", mayday_id=ID_X, n_envio=0, pos=POS_1),
    dict(nombre="mayday_sin_fix_sin_hora", paquete=DIRECTO,
         descripcion="Mayday de un nodo sin fix desde que arrancó y sin hora válida.",
         servidor="D51/D62: ts_tx y posición desconocidas (None); la alarma se crea igual (regla 1). D67: sin antigüedad.",
         formato=1, ts_tx=None, cuerpo="mayday", mayday_id=0x13572468, n_envio=0, pos=None),
    dict(nombre="latido_normal", paquete=DIFUSION,
         descripcion="Latido de un wearable en movimiento, con la clave del gateway.",
         servidor="Renueva el último contacto; 'movimiento' termina una inmovilidad (E4).",
         formato=1, ts_tx=t(0), cuerpo="latido", modo="WEARABLE", estado="EN_MOVIMIENTO", contador=41,
         clave_gateway=True, mayday_activo=0),
    dict(nombre="latido_quieto_sin_clave", paquete=DIFUSION,
         descripcion="Wearable quieto, sin la clave del gateway.",
         servidor="SW-INT-03: avisar la falta de clave.",
         formato=1, ts_tx=t(0), cuerpo="latido", modo="WEARABLE", estado="QUIETO", contador=7,
         clave_gateway=False, mayday_activo=0),
    dict(nombre="latido_tras_reinicio", paquete=DIFUSION,
         descripcion="Primer latido tras un reinicio: contador 0 y aún sin lectura del acelerómetro.",
         servidor="D62: si el contador baja respecto del anterior, el equipo se reinició. 'Sin dato' no cambia el estado.",
         formato=1, ts_tx=None, cuerpo="latido", modo="WEARABLE", estado="ESTADO_SIN_DATO", contador=0,
         clave_gateway=True, mayday_activo=0),
    dict(nombre="latido_repetidor", paquete=DIFUSION,
         descripcion="Latido de infraestructura de un repetidor, sin acelerómetro ni dato de batería.",
         servidor="SIS-CON-08 y D123: modo repetidor; sin batería informada, bat_pct = None.",
         formato=1, ts_tx=t(0), cuerpo="latido", modo="REPETIDOR", estado="ESTADO_SIN_DATO", contador=300,
         clave_gateway=False, mayday_activo=0),
    dict(nombre="latido_gateway", paquete=DIFUSION,
         descripcion="Anuncio del gateway (infraestructura con USB de datos): su único latido por radio (D123).",
         servidor="SIS-CON-08: modo gateway. SW-INT-04: los wearables aprenden de aquí el node_id y la clave del gateway.",
         formato=1, ts_tx=t(0), cuerpo="latido", modo="GATEWAY", estado="ESTADO_SIN_DATO", contador=12,
         clave_gateway=False, mayday_activo=0),
    dict(nombre="latido_con_numero_servicio", paquete=DIFUSION,
         descripcion="Latido de un wearable caracterizado con número de servicio del padrón CBP (D91).",
         servidor="D90/D91: identifica automáticamente al voluntario contra el padrón offline (0 = sin asignar, volátil).",
         formato=1, ts_tx=t(60), cuerpo="latido", modo="WEARABLE", estado="EN_MOVIMIENTO", contador=43,
         clave_gateway=True, mayday_activo=0, numero_servicio=319),
    dict(nombre="inmovilidad", paquete=DIFUSION,
         descripcion="Inmovilidad al cumplirse T_inmóvil = 150 s, con hora válida.",
         servidor="SIS-CON-03: estado inmóvil desde ts_ultimo_movimiento.",
         formato=1, ts_tx=t(150), cuerpo="inmovilidad", seg_quieto=150, ts_inicio=t(0)),
    dict(nombre="inmovilidad_sin_hora", paquete=DIFUSION,
         descripcion="Inmovilidad de un nodo sin hora válida, enviada a los 210 s quieto.",
         servidor="D62: inicio aproximado = ts_rx − seg_quieto.",
         formato=1, ts_tx=None, cuerpo="inmovilidad", seg_quieto=210, ts_inicio=None),
    dict(nombre="latido_con_bateria", paquete=DIFUSION,
         descripcion="Latido Formato 2 con batería en mallas sin TELEMETRY_APP RF (D99).",
         servidor="D99: bat_pct viaja en Latido cada 60 s y alimenta Estado.BATERIA_BAJA sin saturar canal.",
         formato=2, ts_tx=t(120), cuerpo="latido", modo="WEARABLE", estado="EN_MOVIMIENTO", contador=45,
         clave_gateway=True, mayday_activo=0, numero_servicio=319, bat_pct=84),
    dict(nombre="latido_alimentacion_externa", paquete=DIFUSION,
         descripcion="Latido Formato 2 de repetidor conectado a alimentación externa (bat_pct = 101).",
         servidor="D99 / SIS-CON-08: bat_pct = 101 indica alimentación externa sin TELEMETRY_APP.",
         formato=2, ts_tx=t(120), cuerpo="latido", modo="REPETIDOR", estado="ESTADO_SIN_DATO", contador=301,
         clave_gateway=False, mayday_activo=0, bat_pct=101),
    dict(nombre="confirmacion_mayday", paquete=DIFUSION,
         descripcion="Confirmación Formato 2 enviada por servidor/gateway tras guardar un Mayday (D99).",
         servidor="D99: wearable recibe confirmacion(mayday_id) para ACK vibratorio < 3 s incluso sin PKC.",
         formato=2, ts_tx=t(5), cuerpo="confirmacion", mayday_id=ID_A),
    dict(nombre="apagado_termico", paquete=DIFUSION,
         descripcion="Formato 3: el nodo avisa que se apaga por calor (escalón 2 de su protección térmica, D118).",
         servidor="D126: estado 'apagado térmico' (aviso, no mayday) hasta el próximo paquete del nodo.",
         formato=3, ts_tx=t(200), cuerpo="apagado_termico"),
    dict(nombre="legado_latido_con_temperatura", paquete=DIFUSION,
         descripcion="Bytes fijos de un latido Formato 2 anterior a D125, con temp_dc = 37,0 °C (campo 6, hoy reservado).",
         servidor="D125: se decodifica igual; la temperatura se ignora (no hay temp_c) y el resto del latido vale.",
         crudo_hex="0802159880216b2a1008011001182d200130e40538bf024054",
         esperado={"tipo": "latido", "formato": 2, "ts_tx": "2026-12-15T18:02:00Z", "modo": "wearable",
                   "estado_local": "movimiento", "contador": 45, "tiene_clave_gw": True, "mayday_id": None,
                   "numero_servicio": 319, "bat_pct": 84}),
    dict(nombre="legado_termica", paquete=DIFUSION,
         descripcion="Bytes fijos de una alerta Termica del formato 1 (campo 7 del sobre, hoy reservado), a 61,2 °C.",
         servidor="D125: sin cuerpo conocido; se registra como paquete sin cuerpo y no genera estado.",
         crudo_hex="0801158480216b3a0308c809",
         esperado={"tipo": None, "formato": 1, "ts_tx": "2026-12-15T18:01:40Z"}),
    dict(nombre="formato_futuro", paquete=DIRECTO,
         descripcion="Mayday con formato 4 y un campo que el formato 3 no conoce (campo 20 del sobre).",
         servidor="D62: se intenta decodificar igual y se registra; nunca se descarta un mayday por la versión.",
         formato=4, ts_tx=t(0), cuerpo="mayday", mayday_id=ID_A, n_envio=0, pos=POS_1, extra_hex="a0012a"),
    dict(nombre="robustez_truncado", paquete=DIRECTO,
         descripcion="Los primeros 20 bytes del mayday_primer_envio (paquete truncado).",
         servidor="Por decidir en P8. Propuesta: no se cae, guarda el evento crudo y lo muestra en la vista técnica.",
         crudo_de="mayday_primer_envio", truncar=20),
    dict(nombre="robustez_vacio", paquete=DIFUSION,
         descripcion="Payload vacío: protobuf lo decodifica como formato 0 y sin cuerpo.",
         servidor="Por decidir en P8. Propuesta: igual que el truncado.",
         crudo_hex=""),
]


def compilar():
    tmp = tempfile.mkdtemp(prefix="lb_proto_")
    rc = protoc.main(["protoc", f"-I{PROTO_DIR}", f"--python_out={tmp}", str(PROTO_DIR / "lorabeacon.proto")])
    if rc != 0:
        sys.exit(f"protoc falló con código {rc}")
    sys.path.insert(0, tmp)
    return importlib.import_module("lorabeacon_pb2")


def epoch(d: datetime | None) -> int:
    return 0 if d is None else int(d.timestamp())


def iso(d: datetime | None) -> str | None:
    return None if d is None else d.strftime("%Y-%m-%dT%H:%M:%SZ")


def armar(pb, v: dict) -> bytes:
    p = pb.Paquete(formato=v["formato"], ts_tx=epoch(v["ts_tx"]))
    c = v["cuerpo"]
    if c in ("mayday", "cancelacion"):
        m = getattr(p, c)
        m.mayday_id = v["mayday_id"]
        m.n_envio = v["n_envio"]
        if v["pos"] is not None:
            pos = v["pos"]
            m.ultima_pos.lat_i = round(pos["lat"] * 1e7)
            m.ultima_pos.lon_i = round(pos["lon"] * 1e7)
            m.ultima_pos.alt_m = pos["alt_m"]
            m.ultima_pos.ts_fix = epoch(pos["ts_fix"])
        else:
            m.SetInParent()
    elif c == "latido":
        p.latido.modo = pb.Modo.Value(v["modo"])
        p.latido.estado = pb.EstadoLocal.Value(v["estado"])
        p.latido.contador = v["contador"]
        p.latido.clave_gateway = v["clave_gateway"]
        p.latido.mayday_activo = v["mayday_activo"]
        if v.get("numero_servicio"):
            p.latido.numero_servicio = v["numero_servicio"]
        if v.get("bat_pct") is not None:
            p.latido.bat_pct = v["bat_pct"]
        p.latido.SetInParent()
    elif c == "inmovilidad":
        p.inmovilidad.seg_quieto = v["seg_quieto"]
        p.inmovilidad.ts_inicio = epoch(v["ts_inicio"])
    elif c == "apagado_termico":
        p.apagado_termico.SetInParent()
    elif c == "confirmacion":
        p.confirmacion.mayday_id = v["mayday_id"]
    return p.SerializeToString() + bytes.fromhex(v.get("extra_hex", ""))


MODO = {"MODO_DESCONOCIDO": "desconocido", "WEARABLE": "wearable", "REPETIDOR": "repetidor", "GATEWAY": "gateway"}
ESTADO = {"ESTADO_SIN_DATO": "sin_dato", "EN_MOVIMIENTO": "movimiento", "QUIETO": "quieto", "INMOVIL": "inmovil"}
TIPO = {"mayday": "mayday", "cancelacion": "cancelacion", "latido": "latido",
        "inmovilidad": "inmovil", "apagado_termico": "apagado_termico", "confirmacion": "confirmacion", None: None}


def esperado(v: dict) -> dict:
    """Lo esperado, en los nombres y unidades de EventoRadio del servidor, desde la especificación."""
    e: dict = {"tipo": TIPO[v["cuerpo"]], "formato": v["formato"], "ts_tx": iso(v["ts_tx"])}
    c = v["cuerpo"]
    if c in ("mayday", "cancelacion"):
        pos = v["pos"] or {}
        e |= {"mayday_id": v["mayday_id"], "n_envio": v["n_envio"], "lat": pos.get("lat"), "lon": pos.get("lon"),
              "alt_m": pos.get("alt_m"), "ts_fix": iso(pos.get("ts_fix"))}
    elif c == "latido":
        e |= {"modo": MODO[v["modo"]], "estado_local": ESTADO[v["estado"]], "contador": v["contador"],
              "tiene_clave_gw": v["clave_gateway"], "mayday_id": v["mayday_activo"] or None}
        if v.get("numero_servicio"):
            e["numero_servicio"] = v["numero_servicio"]
        if v.get("bat_pct") is not None:
            e["bat_pct"] = v["bat_pct"]
    elif c == "inmovilidad":
        e |= {"seg_quieto": v["seg_quieto"], "ts_ultimo_movimiento": iso(v["ts_inicio"])}
    elif c == "confirmacion":
        e |= {"mayday_id": v["mayday_id"]}
    return e


def desde_epoch(s: int) -> str | None:
    return None if s == 0 else iso(datetime.fromtimestamp(s, UTC))


def interpretar(pb, crudo: bytes) -> dict:
    """Decodifica e interpreta como lo haría el servidor (reglas de D62). Es la referencia para P8."""
    p = pb.Paquete()
    try:
        p.ParseFromString(crudo)
    except DecodeError:
        return {"error": "DecodeError"}
    c = p.WhichOneof("cuerpo")
    e: dict = {"tipo": TIPO[c], "formato": p.formato, "ts_tx": desde_epoch(p.ts_tx)}
    if c in ("mayday", "cancelacion"):
        m = getattr(p, c)
        tiene = m.HasField("ultima_pos")
        q = m.ultima_pos
        e |= {"mayday_id": m.mayday_id, "n_envio": m.n_envio,
              "lat": round(q.lat_i / 1e7, 7) if tiene else None, "lon": round(q.lon_i / 1e7, 7) if tiene else None,
              "alt_m": q.alt_m if tiene else None, "ts_fix": desde_epoch(q.ts_fix) if tiene else None}
    elif c == "latido":
        la = p.latido
        e |= {"modo": MODO[pb.Modo.Name(la.modo)], "estado_local": ESTADO[pb.EstadoLocal.Name(la.estado)],
              "contador": la.contador, "tiene_clave_gw": la.clave_gateway, "mayday_id": la.mayday_activo or None}
        if la.numero_servicio:
            e["numero_servicio"] = la.numero_servicio
        if la.HasField("bat_pct"):
            e["bat_pct"] = la.bat_pct
    elif c == "inmovilidad":
        e |= {"seg_quieto": p.inmovilidad.seg_quieto, "ts_ultimo_movimiento": desde_epoch(p.inmovilidad.ts_inicio)}
    elif c == "confirmacion":
        e |= {"mayday_id": p.confirmacion.mayday_id}
    if c is None and not crudo:
        e["nota"] = "payload vacío"
    return e


def generar(pb) -> dict:
    hechos: dict[str, bytes] = {}
    salida = []
    for v in VECTORES:
        if "crudo_hex" in v:
            crudo = bytes.fromhex(v["crudo_hex"])
            # Los legado_* traen su interpretación escrita; el resto documenta lo que da protobuf.
            esp = v["esperado"] if "esperado" in v else interpretar(pb, crudo)
        elif "crudo_de" in v:
            crudo = hechos[v["crudo_de"]][: v["truncar"]]
            esp = {"error": "DecodeError"}
        else:
            crudo = armar(pb, v)
            esp = esperado(v)
        obtenido = interpretar(pb, crudo)
        if obtenido != esp:
            sys.exit(f"{v['nombre']}: la decodificación no coincide\n esperado {esp}\n obtenido {obtenido}")
        hechos[v["nombre"]] = crudo
        salida.append({"nombre": v["nombre"], "descripcion": v["descripcion"], "paquete_meshtastic": v["paquete"],
                       "hex": crudo.hex(), "bytes": len(crudo), "esperado": esp, "servidor": v["servidor"]})
    return {
        "formato": 3,
        "puerto": 300,
        "proto": "proto/lorabeacon.proto",
        "decisiones": "D50, D51, D55, D60, D62, D67, D91, D99, D123, D125 y D126 de la ERS",
        "generado_con": {
            "script": "proto/vectores/generar.py",
            "protobuf": importlib.metadata.version("protobuf"),
            "grpcio_tools": importlib.metadata.version("grpcio-tools"),
        },
        "convenciones": {
            "hex": "Data.payload del paquete Meshtastic (portnum 300), sin cifrado ni encabezado",
            "esperado": "nombres y unidades de EventoRadio (server/lora_beacon/ingest/modelo.py): horas UTC en ISO "
                        "8601, None = sin dato; lat y lon en grados WGS-84; mayday_id entero",
            "escenario": "Horas relativas a 2026-12-15T18:00:00Z; posiciones ficticias cerca de Valparaíso",
        },
        "vectores": salida,
    }


def _verificar_copia_firmware() -> None:
    """Verifica que las copias en el submódulo firmware/ coincidan con proto/ (P-F3 / D71)."""
    lb_dir = PROTO_DIR.parent / "firmware" / "src" / "modules" / "lorabeacon"
    fw_proto_dir = lb_dir / "proto"
    if not lb_dir.exists():
        print("Aviso: submódulo firmware/src/modules/lorabeacon no presente; se omite verificación de copia")
        return
    pares = [
        (PROTO_DIR / "lorabeacon.proto", fw_proto_dir / "lorabeacon.proto"),
        (SALIDA, fw_proto_dir / "formato1.json"),
    ]
    for src, dst in pares:
        if not dst.exists():
            sys.exit(f"Falta copia en firmware: {dst.relative_to(PROTO_DIR.parent)}")
        # Como texto: en Windows Git puede dejar CRLF en una copia y LF en la otra.
        if src.read_text(encoding="utf-8") != dst.read_text(encoding="utf-8"):
            sys.exit(f"La copia en firmware difiere de {src.relative_to(PROTO_DIR.parent)}: {dst.relative_to(PROTO_DIR.parent)}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--verificar", action="store_true", help="compara con formato1.json en vez de escribirlo")
    args = ap.parse_args()
    datos = generar(compilar())
    texto = json.dumps(datos, ensure_ascii=False, indent=2) + "\n"
    if args.verificar:
        actual = json.loads(SALIDA.read_text(encoding="utf-8"))
        if actual["vectores"] != datos["vectores"]:
            sys.exit("formato1.json no coincide con lo que genera el script: vuelve a generarlo y revisa el cambio")
        _verificar_copia_firmware()
        print(f"OK: {len(datos['vectores'])} vectores coinciden")
        return
    SALIDA.write_text(texto, encoding="utf-8", newline="\n")
    print(f"Escrito {SALIDA.relative_to(PROTO_DIR.parent)}: {len(datos['vectores'])} vectores")


if __name__ == "__main__":
    main()
