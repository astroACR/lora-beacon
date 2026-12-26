"""Registros y valores permitidos del modelo de datos (Anexo B3 de la ERS, D41).

Los valores de las enumeraciones son los mismos que exigen los CHECK de migrations/0001_inicial.sql.
Son códigos en ASCII (por ejemplo, "companero"): van en la API y en la cabecera X-Perfil, y la
interfaz muestra la etiqueta con acentos.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, fields
from datetime import datetime
from enum import StrEnum
from typing import Any

from . import tiempo


class Perfil(StrEnum):
    """Perfiles sin contraseña (SW-UI-02)."""

    CI = "ci"
    AYUDANTE_GENERAL = "ayudante_general"
    OPERADOR_RF = "operador_rf"


class TipoDispositivo(StrEnum):
    WEARABLE = "wearable"
    RIT = "rit"
    REPETIDOR = "repetidor"
    GATEWAY = "gateway"


class TipoIncidente(StrEnum):
    FORESTAL = "forestal"
    ESTRUCTURAL = "estructural"
    ENTRENAMIENTO = "entrenamiento"


class TipoEvento(StrEnum):
    """Tipos de evento según los mensajes de B2 (D41)."""

    POS = "pos"
    LATIDO = "latido"
    MAYDAY = "mayday"
    CANCELACION = "cancelacion"
    INMOVIL = "inmovil"
    TERMICA = "termica"  # formatos 1 y 2; desde D125 no llega más por radio (filas antiguas)
    APAGADO_TERMICO = "apagado_termico"  # D125, D126
    TELEMETRIA = "telemetria"
    CONFIRMACION = "confirmacion"


class ConfirmadoPor(StrEnum):
    """Vía con que se confirma el cierre de un mayday (D31, SIS-CON-11)."""

    RADIOFRECUENCIA = "radiofrecuencia"
    VISUAL = "visual"
    COMPANERO = "companero"
    OTRO = "otro"


class MotivoDesenlace(StrEnum):
    """Por qué se desenlaza un equipo de un bombero (D63). Obligatorio. El cambio de equipo de un
    bombero que sigue en el incidente no es un desenlace: es `incidentes.cambiar_equipo`."""

    SALE_DEL_INCIDENTE = "sale_del_incidente"  # fin de turno, relevo, evacuado (desmovilización)
    ERROR_DE_ENLACE = "error_de_enlace"  # equipo o persona equivocados al enlazar


class TipoBitacora(StrEnum):
    """Tipos de entrada de la bitácora de acciones (D41). La columna es texto libre: se pueden
    agregar tipos sin migrar."""

    INCIDENTE_ABIERTO = "incidente_abierto"
    INCIDENTE_CERRADO = "incidente_cerrado"
    INCIDENTE_PARAMETROS = "incidente_parametros"
    ASIGNACION_ABIERTA = "asignacion_abierta"
    ASIGNACION_CERRADA = "asignacion_cerrada"
    CUADRILLA_CREADA = "cuadrilla_creada"
    CUADRILLA_DISUELTA = "cuadrilla_disuelta"
    MIEMBRO_AGREGADO = "miembro_agregado"
    MIEMBRO_RETIRADO = "miembro_retirado"
    LIDER_CAMBIADO = "lider_cambiado"
    TAREA_CAMBIADA = "tarea_cambiada"
    ALARMA_RECONOCIDA = "alarma_reconocida"
    ALARMA_CERRADA = "alarma_cerrada"
    NODO_IDENTIFICADO = "nodo_identificado"
    CUADRILLA_DESPLEGADA = "cuadrilla_desplegada"
    CUADRILLA_REPLEGADA = "cuadrilla_replegada"
    CUADRILLAS_ORDENADAS = "cuadrillas_ordenadas"
    EQUIPO_CAMBIADO = "equipo_cambiado"
    NODO_AJENO = "nodo_ajeno"  # D77: marcar o desmarcar un nodo no identificado como ajeno
    CLIMA_ACTUALIZADO = "clima_actualizado"  # A15: registro manual o de estación portátil
    PM_POSICION_CAMBIADA = "pm_posicion_cambiada"  # D76, D86: fijar PM manual o volver a GNSS
    INFRA_POSICION_CAMBIADA = "infra_posicion_cambiada"  # D46: posición manual o GNSS de repetidor
    NODO_CARACTERIZADO = "nodo_caracterizado"  # Rediseño CBP: caracterización manual o por telemetría
    REINICIO_RESUELTO = "reinicio_resuelto"  # Rediseño CBP: sugerencia de reinicio aceptada/ignorada
    CONFLICTO_RESUELTO = "conflicto_resuelto"  # Rediseño CBP: conflicto telemetría vs. manual resuelto
    CUADRILLA_RENOMBRADA = "cuadrilla_renombrada"  # Rediseño CBP: edición inline de nombre de cuadrilla
    CUERPO_IMPORTADO = "cuerpo_importado"  # D92: carga/actualización de .xlsx de Cuerpo de Bomberos
    NOMINAL_AGREGADO = "nominal_agregado"  # D93: incorporación de bombero nominal sin wearable
    NOMINAL_PROMOVIDO = "nominal_promovido"  # D93: enlace de wearable a bombero nominal existente
    SIN_NOMINAR_CAMBIADO = "sin_nominar_cambiado"  # D93: ajuste de conteo +N sin nominar en cuadrilla


TIPO_ALARMA_MAYDAY = "mayday"


@dataclass(frozen=True)
class Cuerpo:
    """Identidad y configuración geográfica del Cuerpo de Bomberos instalado (D92)."""

    id: int
    nombre: str
    sigla: str
    comuna: str | None
    region: str | None
    color_institucional: str | None
    zona_utm: str = "auto"  # '18S' | '19S' | 'auto'


@dataclass(frozen=True)
class Oficialidad:
    """Catálogo configurable de cargos, jerarquía y patrón de clave radial (D92)."""

    id: int
    cargo: str
    ambito: str  # 'comandancia' | 'compania'
    tipo: str  # 'operativo' | 'administrativo'
    orden_mando: int = 99
    patron_clave_radial: str | None = None


@dataclass(frozen=True)
class Especialidad:
    """Catálogo maestro de especialidades del Cuerpo (D92)."""

    id: int
    nombre: str
    abreviatura: str
    mostrar_en_filtro: bool = True


@dataclass(frozen=True)
class Compania:
    id: int
    nombre: str
    nombre_corto: str
    color_hex: str
    rango_inicio: int
    rango_fin: int
    codigo: str | None = None

    @property
    def codigo_efectivo(self) -> str:
        return self.codigo if self.codigo else str(self.id)

    @property
    def tiene_rango(self) -> bool:
        return self.rango_inicio > 0 and self.rango_fin >= self.rango_inicio


@dataclass(frozen=True)
class Voluntario:
    numero_servicio: int
    nombre: str
    compania_id: int | None
    rango: str
    clave_radial: str | None = None
    especialidades: tuple[str, ...] = ()
    activo: bool = True


@dataclass(frozen=True)
class Bombero:
    id: int
    nombre: str
    rol: str | None
    activo: bool
    caracterizado: bool = True
    numero_servicio: int | None = None
    compania_id: int | None = None
    rango: str | None = None
    clave_radial: str | None = None
    especialidades: tuple[str, ...] = ()
    origen_caracterizacion: str | None = None


@dataclass(frozen=True)
class Dispositivo:
    id: str
    node_id: int | None
    tipo: str
    hw_version: str | None


@dataclass(frozen=True)
class NodoHistorial:
    id: int
    dispositivo_id: str
    node_id: int
    desde: datetime
    hasta: datetime | None


@dataclass(frozen=True)
class Incidente:
    id: int
    nombre: str
    tipo: str
    inicio: datetime
    fin: datetime | None
    modo_sombra: bool
    t_zona_min: int
    t_rastro: str


@dataclass(frozen=True)
class Asignacion:
    id: int
    incidente_id: int
    bombero_id: int
    dispositivo_id: str | None
    desde: datetime
    hasta: datetime | None
    reinicio_sugerido_servicio: int | None = None
    reinicio_sugerido_nombre: str | None = None
    conflicto_servicio: int | None = None
    conflicto_nombre: str | None = None


@dataclass(frozen=True)
class EventoNuevo:
    """Lo que la ingesta guarda de cada paquete (SIS-DAT-03). Sin id: lo pone la BD.

    Lleva el node_id de origen, no el equipo: el repositorio busca qué equipo tiene ese node_id
    al guardarlo, y lo deja vacío si nadie lo tiene (nodo no identificado, D47)."""

    node_id: int
    tipo: TipoEvento
    ts_rx: datetime
    incidente_id: int | None = None
    ts_tx: datetime | None = None
    lat: float | None = None
    lon: float | None = None
    alt_m: float | None = None
    presion_hpa: float | None = None
    temp_c: float | None = None
    bat_pct: int | None = None
    rssi: int | None = None
    snr: float | None = None
    hops: int | None = None
    extra: dict[str, Any] | None = None


@dataclass(frozen=True)
class Evento:
    id: int
    incidente_id: int | None
    node_id: int
    dispositivo_id: str | None
    tipo: str
    ts_rx: datetime
    ts_tx: datetime | None
    lat: float | None
    lon: float | None
    alt_m: float | None
    presion_hpa: float | None
    temp_c: float | None
    bat_pct: int | None
    rssi: int | None
    snr: float | None
    hops: int | None
    extra: dict[str, Any] | None


@dataclass(frozen=True)
class Alarma:
    id: int
    incidente_id: int | None  # vacío: mayday recibido sin incidente abierto (D48)
    node_id: int
    mayday_id: int  # id aleatorio de 32 bits de la activación (D50)
    dispositivo_id: str | None  # vacío: nodo no identificado (D47)
    tipo: str
    ts_inicio: datetime
    ts_ack: datetime | None
    ack_por: str | None
    ts_cancelacion: datetime | None
    cancelado_por: int | None  # node_id que envió la cancelación
    ts_cierre: datetime | None
    cierre_por: str | None
    confirmado_por: str | None
    confirmado_texto: str | None

    @property
    def abierta(self) -> bool:
        return self.ts_cierre is None


@dataclass(frozen=True)
class Cuadrilla:
    id: int
    incidente_id: int
    nombre: str
    lider_bombero_id: int | None
    unidad_sci: str | None
    creada: datetime
    disuelta: datetime | None
    orden: int  # posición en la lista que fija el CI (D57)
    sin_nominar: int = 0  # D93: conteo rápido +N sin nominar


@dataclass(frozen=True)
class Despliegue:
    """Un despliegue de una cuadrilla, de "Desplegar" a "Replegar" (D56, D58). hasta vacío: en curso."""

    id: int
    cuadrilla_id: int
    desde: datetime
    perfil_desde: str
    hasta: datetime | None
    perfil_hasta: str | None


@dataclass(frozen=True)
class MiembroCuadrilla:
    id: int
    cuadrilla_id: int
    bombero_id: int
    desde: datetime
    hasta: datetime | None


@dataclass(frozen=True)
class Tarea:
    id: int
    cuadrilla_id: int
    texto: str
    desde: datetime
    perfil: str


@dataclass(frozen=True)
class EntradaBitacora:
    id: int
    incidente_id: int | None
    ts: datetime
    perfil: str
    tipo: str
    detalle: dict[str, Any] | None


@dataclass(frozen=True)
class Clima:
    id: int
    incidente_id: int | None
    temp_c: float | None
    humedad_pct: float | None
    viento_kmh: float | None
    viento_dir: str | None
    observacion: str | None
    fuente: str
    ts_lectura: datetime
    ts_registro: datetime
    perfil: str


@dataclass(frozen=True)
class PmPosicion:
    id: int
    incidente_id: int | None
    modo: str  # "manual" o "gateway"
    lat: float | None
    lon: float | None
    alt_m: float | None
    ts: datetime
    perfil: str


@dataclass(frozen=True)
class InfraPosicion:
    id: int
    dispositivo_id: str
    modo: str  # "manual" o "gnss"
    lat: float | None
    lon: float | None
    alt_m: float | None
    ts: datetime
    perfil: str


def desde_fila[T](cls: type[T], fila: Any) -> T:
    """Convierte una fila de SQLite en el registro `cls` (horas, booleanos y JSON)."""
    valores = {}
    for f in fields(cls):  # type: ignore[arg-type]
        v = fila[f.name]
        tipo = str(f.type)
        if tipo == "datetime":
            v = tiempo.desde_texto(v)
        elif tipo == "datetime | None":
            v = tiempo.opcional(v)
        elif tipo == "bool":
            v = bool(v)
        elif tipo.startswith("dict[") and v is not None:
            v = json.loads(v)
        elif tipo.startswith("tuple[") and isinstance(v, str):
            v = tuple(json.loads(v))
        valores[f.name] = v
    return cls(**valores)


def a_json(datos: dict[str, Any] | None) -> str | None:
    return None if datos is None else json.dumps(datos, ensure_ascii=False, sort_keys=True)
