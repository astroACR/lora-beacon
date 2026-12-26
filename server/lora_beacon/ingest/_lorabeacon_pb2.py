"""Clases protobuf de proto/lorabeacon.proto (formato 3; D60–D62, D99, D125), armadas solo con `google.protobuf`.

No hay código generado por protoc: el servidor no depende de `grpcio-tools` (que es solo del script
de vectores, proto/vectores/generar.py). El descriptor se arma aquí, campo por campo, con los mismos
nombres, números y tipos del .proto; así los bytes que produce y acepta son idénticos a los de nanopb
en el firmware. Las pruebas (tests/test_p8a_puerto_privado.py) lo comprueban contra todos los
vectores de proto/vectores/formato1.json.

Si cambia el .proto, este archivo cambia en el mismo commit (y sube `formato`, ver el .proto).
"""

from __future__ import annotations

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory

_F = descriptor_pb2.FieldDescriptorProto

PAQUETE_PROTO = "lorabeacon"
ARCHIVO_PROTO = "lorabeacon.proto"


def _campo(
    msg: descriptor_pb2.DescriptorProto,
    nombre: str,
    numero: int,
    tipo: int,
    *,
    tipo_nombre: str | None = None,
    oneof: int | None = None,
    opcional_proto3: bool = False,
) -> None:
    f = msg.field.add()
    f.name = nombre
    f.number = numero
    f.type = tipo
    f.label = _F.LABEL_OPTIONAL
    f.json_name = "".join(p if i == 0 else p.capitalize() for i, p in enumerate(nombre.split("_")))
    if tipo_nombre is not None:
        f.type_name = f".{PAQUETE_PROTO}.{tipo_nombre}"
    if oneof is not None:
        f.oneof_index = oneof
    if opcional_proto3:
        f.proto3_optional = True


def _enum(archivo: descriptor_pb2.FileDescriptorProto, nombre: str, valores: list[tuple[str, int]]) -> None:
    e = archivo.enum_type.add()
    e.name = nombre
    for n, v in valores:
        ev = e.value.add()
        ev.name = n
        ev.number = v


def _descriptor_archivo() -> descriptor_pb2.FileDescriptorProto:
    a = descriptor_pb2.FileDescriptorProto()
    a.name = ARCHIVO_PROTO
    a.package = PAQUETE_PROTO
    a.syntax = "proto3"

    # message Paquete { uint32 formato = 1; fixed32 ts_tx = 2; oneof cuerpo { ... } }
    m = a.message_type.add()
    m.name = "Paquete"
    m.oneof_decl.add().name = "cuerpo"
    _campo(m, "formato", 1, _F.TYPE_UINT32)
    _campo(m, "ts_tx", 2, _F.TYPE_FIXED32)
    _campo(m, "mayday", 3, _F.TYPE_MESSAGE, tipo_nombre="Mayday", oneof=0)
    _campo(m, "cancelacion", 4, _F.TYPE_MESSAGE, tipo_nombre="Cancelacion", oneof=0)
    _campo(m, "latido", 5, _F.TYPE_MESSAGE, tipo_nombre="Latido", oneof=0)
    _campo(m, "inmovilidad", 6, _F.TYPE_MESSAGE, tipo_nombre="Inmovilidad", oneof=0)
    _campo(m, "confirmacion", 8, _F.TYPE_MESSAGE, tipo_nombre="Confirmacion", oneof=0)
    _campo(m, "apagado_termico", 9, _F.TYPE_MESSAGE, tipo_nombre="ApagadoTermico", oneof=0)
    m.reserved_range.add(start=7, end=8)  # Termica (formatos 1 y 2), D125
    m.reserved_name.append("termica")

    # message Posicion { sfixed32 lat_i = 1; sfixed32 lon_i = 2; sint32 alt_m = 3; fixed32 ts_fix = 4; }
    m = a.message_type.add()
    m.name = "Posicion"
    _campo(m, "lat_i", 1, _F.TYPE_SFIXED32)
    _campo(m, "lon_i", 2, _F.TYPE_SFIXED32)
    _campo(m, "alt_m", 3, _F.TYPE_SINT32)
    _campo(m, "ts_fix", 4, _F.TYPE_FIXED32)

    # message Mayday / Cancelacion { fixed32 mayday_id = 1; Posicion ultima_pos = 2; uint32 n_envio = 3; }
    for nombre in ("Mayday", "Cancelacion"):
        m = a.message_type.add()
        m.name = nombre
        _campo(m, "mayday_id", 1, _F.TYPE_FIXED32)
        _campo(m, "ultima_pos", 2, _F.TYPE_MESSAGE, tipo_nombre="Posicion")
        _campo(m, "n_envio", 3, _F.TYPE_UINT32)

    # message Latido { Modo modo = 1; EstadoLocal estado = 2; uint32 contador = 3; bool clave_gateway = 4;
    #                  fixed32 mayday_activo = 5; uint32 numero_servicio = 7; optional uint32 bat_pct = 8;
    #                  reserved 6 (temp_dc, D125); }
    m = a.message_type.add()
    m.name = "Latido"
    _campo(m, "modo", 1, _F.TYPE_ENUM, tipo_nombre="Modo")
    _campo(m, "estado", 2, _F.TYPE_ENUM, tipo_nombre="EstadoLocal")
    _campo(m, "contador", 3, _F.TYPE_UINT32)
    _campo(m, "clave_gateway", 4, _F.TYPE_BOOL)
    _campo(m, "mayday_activo", 5, _F.TYPE_FIXED32)
    _campo(m, "numero_servicio", 7, _F.TYPE_UINT32)
    m.oneof_decl.add().name = "_bat_pct"  # oneof sintético del `optional` de proto3
    _campo(m, "bat_pct", 8, _F.TYPE_UINT32, oneof=0, opcional_proto3=True)
    m.reserved_range.add(start=6, end=7)
    m.reserved_name.append("temp_dc")

    # message Inmovilidad { uint32 seg_quieto = 1; fixed32 ts_inicio = 2; }
    m = a.message_type.add()
    m.name = "Inmovilidad"
    _campo(m, "seg_quieto", 1, _F.TYPE_UINT32)
    _campo(m, "ts_inicio", 2, _F.TYPE_FIXED32)

    # message ApagadoTermico {}  (D125, D126)
    m = a.message_type.add()
    m.name = "ApagadoTermico"

    # message Confirmacion { fixed32 mayday_id = 1; }
    m = a.message_type.add()
    m.name = "Confirmacion"
    _campo(m, "mayday_id", 1, _F.TYPE_FIXED32)

    _enum(a, "Modo", [("MODO_DESCONOCIDO", 0), ("WEARABLE", 1), ("REPETIDOR", 2), ("GATEWAY", 3)])
    _enum(a, "EstadoLocal", [("ESTADO_SIN_DATO", 0), ("EN_MOVIMIENTO", 1), ("QUIETO", 2), ("INMOVIL", 3)])
    return a


# Pool propio: no choca con un lorabeacon_pb2 generado por protoc que se cargue en el pool global.
_POOL = descriptor_pool.DescriptorPool()
DESCRIPTOR = _POOL.Add(_descriptor_archivo())


def _clase(nombre: str):  # noqa: ANN202 (clase de mensaje dinámica)
    return message_factory.GetMessageClass(DESCRIPTOR.message_types_by_name[nombre])


Paquete = _clase("Paquete")
Posicion = _clase("Posicion")
Mayday = _clase("Mayday")
Cancelacion = _clase("Cancelacion")
Confirmacion = _clase("Confirmacion")
Latido = _clase("Latido")
Inmovilidad = _clase("Inmovilidad")
ApagadoTermico = _clase("ApagadoTermico")

Modo = DESCRIPTOR.enum_types_by_name["Modo"]
EstadoLocal = DESCRIPTOR.enum_types_by_name["EstadoLocal"]

__all__ = [
    "DESCRIPTOR",
    "ApagadoTermico",
    "Cancelacion",
    "Confirmacion",
    "EstadoLocal",
    "Inmovilidad",
    "Latido",
    "Mayday",
    "Modo",
    "Paquete",
    "Posicion",
]
