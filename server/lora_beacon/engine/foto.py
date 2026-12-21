"""Foto del estado: une el motor con el personal, las cuadrillas y las alarmas. Función pura.

Es lo que P3 serializa en `GET /api/estado` y lo que se compara para difundir cambios por SSE. Aquí
no hay E/S: el procesador (ingest/procesador.py) junta los datos de la BD y llama a `componer`.

Grupos:
* bomberos: un renglón por asignación abierta, agrupados por cuadrilla en el orden que fija el CI
  (D57) con el líder primero (SW-UI-06) y al final los que no tienen cuadrilla ("Sin asignar · en
  PM"). Cada uno con su tiempo desplegado y la alerta de T_zona (SIS-CON-05, D56, D58).
* cuadrillas: las vigentes, en el orden del CI, con tarea, integrantes y despliegue en curso.
* alarmas: cada mayday sin cerrar con nombre, cuadrilla y última posición (SIS-CON-02). Las de un
  nodo no identificado (D47) o recibidas sin incidente (D48) van igual, sin nombre si no lo hay.
  El orden de los banners (D44) lo da la interfaz.
* sin_enlazar: wearables registrados que reportan y no tienen asignación (SW-ASG-05).
* no_identificados: node_id que reportan y no son de ningún equipo registrado (D47), con la marca
  "ajeno" y la pista automática (D77).
* infraestructura: repetidores y gateway registrados (SIS-CON-08, vista RF).
"""

from __future__ import annotations

from collections.abc import Container, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime

from ..db.cuadrillas import CuadrillaVigente
from ..db.padron import inferir_compania_id, info_mando_detalle
from ..geo.distancia import distancia_m
from ..db.modelos import (
    Alarma,
    Asignacion,
    Bombero,
    Clima,
    Compania,
    Cuadrilla,
    Cuerpo,
    Dispositivo,
    Especialidad,
    Incidente,
    InfraPosicion,
    Oficialidad,
    PmPosicion,
    TipoDispositivo,
)
from .motor import Estado, EstadoAlarma, EstadoCalculado, EstadoNodo, ParamsMotor, Posicion, alarmas_de, calcular, estado_alarma


def etiqueta_node_id(node_id: int) -> str:
    """El node_id en el formato de Meshtastic (!0badcafe)."""
    return f"!{node_id:08x}"


@dataclass(frozen=True)
class FilaBombero:
    bombero_id: int
    nombre: str
    dispositivo_id: str | None  # D93: None para personal nominal sin wearable
    node_id: int | None
    asignado_desde: datetime
    cuadrilla_id: int | None
    cuadrilla: str | None
    tarea: str | None
    lider: bool
    calculado: EstadoCalculado
    nodo: EstadoNodo | None
    # SIS-CON-05 (D56, D58): desde el despliegue en curso de su cuadrilla o desde que entró a ella,
    # lo que ocurra después. None: no está desplegado.
    desplegado_desde: datetime | None = None
    alerta_t_zona: bool = False  # el tiempo desplegado supera T_zona
    hora_llegada: datetime | None = None  # D64, SIS-CON-04: primer paquete en el incidente
    # Rediseño operativo + D92/D93: caracterización, compañía, mando, ámbito y notificaciones
    caracterizado: bool = True
    compania_id: int | None = None
    compania_nombre: str | None = None
    compania_nombre_corto: str | None = None
    compania_color: str | None = None
    numero_servicio: int | None = None
    rango: str | None = None
    codigo_oficial: str | None = None
    orden_mando: int = 99
    ambito_mando: str = "compania"  # 'comandancia' | 'compania' (D92)
    especialidades: tuple[str, ...] = ()
    origen_caracterizacion: str | None = None
    reinicio_sugerencia: tuple[int, str] | None = None
    conflicto_servicio: tuple[int, str] | None = None


@dataclass(frozen=True)
class VistaCuadrilla:
    cuadrilla: Cuadrilla
    tarea: str | None
    miembros: tuple[int, ...]  # ids de bombero, líder primero
    desplegada_desde: datetime | None  # despliegue en curso (D56); None: replegada
    alerta_t_zona: bool  # su despliegue en curso supera T_zona ("Rotar")
    sin_nominar: int = 0  # D93: conteo rápido +N sin nominar
    con_wearable: int = 0  # D93: integrantes con wearable real
    sin_wearable: int = 0  # D93: nominales sin wearable + sin_nominar
    dotacion_total: int = 0  # D93: len(miembros) + sin_nominar
    sin_tracking_rf: bool = False  # D93: True si con_wearable == 0


@dataclass(frozen=True)
class Pista:
    """Pista automática de un nodo no identificado (D77): un equipo registrado que dejó de reportar
    poco antes del primer paquete del desconocido. Sugiere un cambio de node_id; no lo decide."""

    dispositivo_id: str
    nombre: str | None  # el bombero enlazado al equipo, si lo hay
    segundos_antes: float  # primer paquete del desconocido − último contacto del equipo
    distancia_m: float | None  # entre sus últimas posiciones; None si falta alguna


@dataclass(frozen=True)
class FilaNodo:
    node_id: int | None
    dispositivo_id: str | None
    tipo: str | None
    calculado: EstadoCalculado
    nodo: EstadoNodo | None
    ajeno: bool = False  # D77: solo para un nodo no identificado
    pistas: tuple[Pista, ...] = ()  # D77: solo para un nodo no identificado


@dataclass(frozen=True)
class VistaAlarma:
    alarma: Alarma
    estado: EstadoAlarma
    bombero_id: int | None
    nombre: str | None  # None: nodo no identificado o equipo sin asignar
    cuadrilla: str | None
    posicion: Posicion | None  # última posición conocida del nodo de origen
    # D63: si el equipo ya no está enlazado, quién lo tuvo por última vez en el incidente y hasta
    # cuándo. El equipo podría seguir en manos de esa persona.
    ultimo_usuario: str | None = None
    desenlazado: datetime | None = None
    cuadrilla_dotacion: int | None = None  # D93: total integrantes de la cuadrilla en alerta
    cuadrilla_sin_wearable: int = 0  # D93: integrantes sin wearable en esa cuadrilla
    posible_reinicio_nodo: bool = False  # D100: llegó latido mayday_activo=0 tras abrir alarma


@dataclass(frozen=True)
class VistaMaydayDanado:
    """Un mayday que llegó dañado (truncado o sin id, D112): no es una alarma, es una notificación
    con el equipo y el bombero de origen, según el node_id de la cabecera de Meshtastic."""

    node_id: int
    ts: datetime  # hora de recepción del último paquete dañado de ese nodo
    dispositivo_id: str | None
    nombre: str | None  # None: el nodo no está registrado o no tiene a nadie enlazado


@dataclass(frozen=True)
class Foto:
    ahora: datetime
    incidente: Incidente | None
    bomberos: tuple[FilaBombero, ...]
    cuadrillas: tuple[VistaCuadrilla, ...]
    alarmas: tuple[VistaAlarma, ...]
    sin_enlazar: tuple[FilaNodo, ...]
    no_identificados: tuple[FilaNodo, ...]
    infraestructura: tuple[FilaNodo, ...]
    clima: Clima | None = None
    pm_manual: PmPosicion | None = None
    infra_manual: Mapping[str, InfraPosicion] = field(default_factory=dict)
    companias: tuple[Compania, ...] = ()
    cuerpo: Cuerpo | None = None
    oficialidad: tuple[Oficialidad, ...] = ()
    especialidades: tuple[Especialidad, ...] = ()
    maydays_danados: tuple[VistaMaydayDanado, ...] = ()  # D112; los agrega el procesador


def componer(
    *,
    ahora: datetime,
    p: ParamsMotor,
    incidente: Incidente | None,
    bomberos: Mapping[int, Bombero],
    dispositivos: Iterable[Dispositivo],
    asignaciones: Iterable[Asignacion],
    cuadrillas: Iterable[CuadrillaVigente],
    alarmas: Iterable[Alarma],
    nodos: Mapping[int, EstadoNodo],
    node_ids_registrados: Iterable[int],
    asignaciones_cerradas: Iterable[Asignacion] = (),
    ajenos: Iterable[int] = (),
    ventana_pista_s: float | None = None,
    llegadas: Mapping[int, datetime] | None = None,
    clima: Clima | None = None,
    pm_manual: PmPosicion | None = None,
    infra_manual: Mapping[str, InfraPosicion] | None = None,
    companias: Iterable[Compania] = (),
    cuerpo: Cuerpo | None = None,
    oficialidad: Iterable[Oficialidad] = (),
    especialidades: Iterable[Especialidad] = (),
) -> Foto:
    """`asignaciones`: las abiertas del incidente abierto. `cuadrillas`: las vigentes, en el orden que
    fija el CI (D57). `node_ids_registrados`: todos los node_id que tuvo algún equipo
    (nodo_historial), para no confundir un node_id antiguo con uno ajeno. `ajenos`: node_id marcados
    como ajenos (D77). `ventana_pista_s`: la ventana de la pista automática (D77); None la apaga."""
    alarmas = [a for a in alarmas if a.abierta]
    cuadrillas = list(cuadrillas)
    t_zona_s = None if incidente is None else incidente.t_zona_min * 60

    def pasa_t_zona(desde: datetime | None) -> bool:
        # SIS-CON-05: "CUANDO supere T_zona".
        return desde is not None and t_zona_s is not None and (ahora - desde).total_seconds() > t_zona_s
    equipos = {d.id: d for d in dispositivos}
    # C-007: una asignación sin su bombero (lectura a medias de una acción concurrente) no puede
    # tumbar la foto; se omite y sale en la próxima evaluación.
    asign = [a for a in asignaciones if a.bombero_id in bomberos]

    def estado_equipo(d: Dispositivo) -> tuple[EstadoNodo | None, EstadoCalculado]:
        nodo = None if d.node_id is None else nodos.get(d.node_id)
        return nodo, calcular(nodo, alarmas_de(alarmas, dispositivo_id=d.id, node_id=d.node_id), p, ahora)

    # Cuadrilla de cada bombero (a lo más una vigente, SW-ASG-03).
    cuadrilla_de: dict[int, CuadrillaVigente] = {}
    orden: dict[int, int] = {}  # bombero → posición en la lista
    for cv in cuadrillas:
        for b in cv.miembros:
            cuadrilla_de[b] = cv
            orden[b] = len(orden)
    asign.sort(key=lambda a: (orden.get(a.bombero_id, len(orden)), a.id))

    lista_companias = tuple(companias)
    lista_oficialidad = tuple(oficialidad)
    lista_especialidades = tuple(especialidades)
    comp_por_id = {c.id: c for c in lista_companias}

    filas = []
    for a in asign:
        if a.dispositivo_id is not None:
            d = equipos[a.dispositivo_id]
            nodo, calc = estado_equipo(d)
            disp_id: str | None = d.id
            node_id = d.node_id
        else:
            nodo = None
            calc = EstadoCalculado(
                estado=Estado.SIN_EQUIPO,
                condiciones=frozenset(),
                edad_contacto_s=None,
                edad_posicion_s=None,
                alimentacion_externa=False,
            )
            disp_id = None
            node_id = None
        cv = cuadrilla_de.get(a.bombero_id)
        desplegado = None
        if cv is not None and cv.despliegue is not None:
            ingreso = cv.ingreso.get(a.bombero_id, cv.despliegue.desde)
            desplegado = max(cv.despliegue.desde, ingreso)  # D56: quien se suma cuenta desde que entra
        b = bomberos[a.bombero_id]
        cia_id = b.compania_id if b.compania_id is not None else inferir_compania_id(disp_id, lista_companias)
        cia = comp_por_id.get(cia_id) if cia_id is not None else None
        orden_mando, codigo_oficial, ambito_mando = info_mando_detalle(
            b.rango,
            cia_id,
            clave_radial=b.clave_radial,
            lista_oficialidad=lista_oficialidad,
            compania_codigo=None if cia is None else cia.codigo_efectivo,
        )
        reinicio_sug = (
            (a.reinicio_sugerido_servicio, a.reinicio_sugerido_nombre)
            if a.reinicio_sugerido_servicio is not None and a.reinicio_sugerido_nombre
            else None
        )
        conflicto_sug = (
            (a.conflicto_servicio, a.conflicto_nombre)
            if a.conflicto_servicio is not None and a.conflicto_nombre
            else None
        )
        filas.append(
            FilaBombero(
                bombero_id=a.bombero_id,
                nombre=b.nombre,
                dispositivo_id=disp_id,
                node_id=node_id,
                asignado_desde=a.desde,
                cuadrilla_id=None if cv is None else cv.cuadrilla.id,
                cuadrilla=None if cv is None else cv.cuadrilla.nombre,
                tarea=None if cv is None else cv.tarea,
                lider=cv is not None and cv.cuadrilla.lider_bombero_id == a.bombero_id,
                calculado=calc,
                nodo=nodo,
                desplegado_desde=desplegado,
                alerta_t_zona=pasa_t_zona(desplegado),
                hora_llegada=None if llegadas is None else llegadas.get(a.bombero_id),
                caracterizado=b.caracterizado,
                compania_id=cia_id,
                compania_nombre=None if cia is None else cia.nombre,
                compania_nombre_corto=None if cia is None else cia.nombre_corto,
                compania_color=None if cia is None else cia.color_hex,
                numero_servicio=b.numero_servicio,
                rango=b.rango,
                codigo_oficial=codigo_oficial,
                orden_mando=orden_mando,
                ambito_mando=ambito_mando,
                especialidades=b.especialidades,
                origen_caracterizacion=b.origen_caracterizacion,
                reinicio_sugerencia=reinicio_sug,
                conflicto_servicio=conflicto_sug,
            )
        )

    fila_por_bombero = {f.bombero_id: f for f in filas}
    vistas_cuadrilla_lista: list[VistaCuadrilla] = []
    for cv in cuadrillas:
        con_w = sum(1 for bid in cv.miembros if (fb := fila_por_bombero.get(bid)) is not None and fb.dispositivo_id is not None)
        sin_w_nom = sum(1 for bid in cv.miembros if (fb := fila_por_bombero.get(bid)) is not None and fb.dispositivo_id is None)
        sin_nom = cv.cuadrilla.sin_nominar
        dotacion = len(cv.miembros) + sin_nom
        vistas_cuadrilla_lista.append(
            VistaCuadrilla(
                cuadrilla=cv.cuadrilla,
                tarea=cv.tarea,
                miembros=tuple(cv.miembros),
                desplegada_desde=None if cv.despliegue is None else cv.despliegue.desde,
                alerta_t_zona=pasa_t_zona(None if cv.despliegue is None else cv.despliegue.desde),
                sin_nominar=sin_nom,
                con_wearable=con_w,
                sin_wearable=sin_w_nom + sin_nom,
                dotacion_total=dotacion,
                sin_tracking_rf=(con_w == 0),
            )
        )
    vistas_cuadrilla = tuple(vistas_cuadrilla_lista)
    vista_cu_por_id = {vc.cuadrilla.id: vc for vc in vistas_cuadrilla}

    asignados = {a.dispositivo_id for a in asign if a.dispositivo_id is not None}
    sin_enlazar, infraestructura = [], []
    for d in equipos.values():
        nodo, calc = estado_equipo(d)
        fila = FilaNodo(d.node_id, d.id, d.tipo, calc, nodo)
        if d.tipo == TipoDispositivo.WEARABLE and d.id not in asignados and nodo is not None:
            sin_enlazar.append(fila)
        elif d.tipo in (TipoDispositivo.REPETIDOR, TipoDispositivo.GATEWAY):
            infraestructura.append(fila)

    registrados = set(node_ids_registrados) | {d.node_id for d in equipos.values() if d.node_id is not None}
    marcados = set(ajenos)
    nombre_de_equipo = {f.dispositivo_id: f.nombre for f in filas if f.dispositivo_id is not None}
    # "Dejó de reportar" = el equipo está SIN REPORTE (D42): uno que sigue latiendo no es candidato.
    callados = {d.id for d in equipos.values() if Estado.SIN_REPORTE in estado_equipo(d)[1].condiciones}
    no_identificados = [
        FilaNodo(
            nid,
            None,
            None,
            calcular(n, alarmas_de(alarmas, node_id=nid), p, ahora),
            n,
            ajeno=nid in marcados,
            pistas=pistas(n, equipos.values(), nodos, nombre_de_equipo, callados, ventana_pista_s),
        )
        for nid, n in sorted(nodos.items(), key=lambda kv: (kv[1].primer_contacto or ahora, kv[0]))
        if nid not in registrados
    ]

    fila_de_equipo = {f.dispositivo_id: f for f in filas if f.dispositivo_id is not None}
    ultima_cerrada: dict[str, Asignacion] = {}
    for a in asignaciones_cerradas:
        if a.dispositivo_id is None:
            continue
        previa = ultima_cerrada.get(a.dispositivo_id)
        if a.hasta is not None and (previa is None or previa.hasta is None or a.hasta >= previa.hasta):
            ultima_cerrada[a.dispositivo_id] = a
    vistas = []
    for al in alarmas:
        dispositivo = al.dispositivo_id
        if dispositivo is None and al.node_id in registrados:
            dispositivo = next((d.id for d in equipos.values() if d.node_id == al.node_id), None)
        f = fila_de_equipo.get(dispositivo) if dispositivo is not None else None
        nodo = nodos.get(al.node_id)
        previa = ultima_cerrada.get(dispositivo) if f is None and dispositivo is not None else None
        anterior = None if previa is None else bomberos.get(previa.bombero_id)
        vc_al = vista_cu_por_id.get(f.cuadrilla_id) if (f is not None and f.cuadrilla_id is not None) else None
        posible_reinicio = bool(
            al.ts_cancelacion is None
            and nodo is not None
            and nodo.latido_sin_mayday_ts is not None
            and nodo.latido_sin_mayday_ts > al.ts_inicio
        )
        vistas.append(
            VistaAlarma(
                alarma=al,
                estado=estado_alarma(al),
                bombero_id=None if f is None else f.bombero_id,
                nombre=None if f is None else f.nombre,
                cuadrilla=None if f is None else f.cuadrilla,
                posicion=None if nodo is None else nodo.posicion,
                ultimo_usuario=None if anterior is None else anterior.nombre,
                desenlazado=None if previa is None else previa.hasta,
                cuadrilla_dotacion=None if vc_al is None else vc_al.dotacion_total,
                cuadrilla_sin_wearable=0 if vc_al is None else vc_al.sin_wearable,
                posible_reinicio_nodo=posible_reinicio,
            )
        )

    return Foto(
        ahora=ahora,
        incidente=incidente,
        bomberos=tuple(filas),
        cuadrillas=vistas_cuadrilla,
        alarmas=tuple(vistas),
        sin_enlazar=tuple(sorted(sin_enlazar, key=lambda f: f.dispositivo_id or "")),
        no_identificados=tuple(no_identificados),
        infraestructura=tuple(sorted(infraestructura, key=lambda f: f.dispositivo_id or "")),
        clima=clima,
        pm_manual=pm_manual,
        infra_manual=dict(infra_manual) if infra_manual else {},
        companias=lista_companias,
        cuerpo=cuerpo,
        oficialidad=lista_oficialidad,
        especialidades=lista_especialidades,
    )


def pistas(
    desconocido: EstadoNodo,
    equipos: Iterable[Dispositivo],
    nodos: Mapping[int, EstadoNodo],
    nombre_de_equipo: Mapping[str, str],
    callados: Container[str],
    ventana_s: float | None,
) -> tuple[Pista, ...]:
    """Pista automática (D77; protocolo de nodo no identificado, sección 3): los equipos registrados
    que dejaron de reportar (están SIN REPORTE, `callados`) y cuyo último contacto fue a lo más
    `ventana_s` antes del primer paquete del desconocido, del más cercano en el tiempo al más lejano.
    Así se ve un cambio de node_id (D27): el número viejo se calla justo antes de que aparezca el
    nuevo. Un equipo que sigue reportando no entra, aunque su último latido haya llegado antes: por
    eso la pista aparece recién cuando el equipo viejo pasa a SIN REPORTE (135 s, D42)."""
    primero = desconocido.primer_contacto
    if ventana_s is None or primero is None:
        return ()
    r = []
    for d in equipos:
        if d.id not in callados:
            continue
        n = None if d.node_id is None else nodos.get(d.node_id)
        if n is None or n.ultimo_contacto is None:
            continue
        antes = (primero - n.ultimo_contacto).total_seconds()
        if not 0 <= antes <= ventana_s:
            continue
        a, b = desconocido.posicion, n.posicion
        distancia = None if a is None or b is None else distancia_m(a.lat, a.lon, b.lat, b.lon)
        r.append(Pista(d.id, nombre_de_equipo.get(d.id), antes, distancia))
    return tuple(sorted(r, key=lambda x: (x.segundos_antes, x.dispositivo_id)))


# --- Transiciones ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Transicion:
    clave: str  # "bombero:<id>:<equipo>", "cuadrilla:<id>", "alarma:<id>", "nodo:<node_id>" o "equipo:<etiqueta>"
    descripcion: str  # quién es, para el registro de la consola
    antes: str | None  # None: no estaba (apareció)
    despues: str | None  # None: ya no está (por ejemplo, alarma cerrada)


def _resumen(c: EstadoCalculado) -> str:
    return "".join([c.estado.value, *(f"+{i.value}" for i in c.insignias)])


def _estados(f: Foto) -> dict[str, tuple[str, str]]:
    r: dict[str, tuple[str, str]] = {}
    for b in f.bomberos:
        resumen = _resumen(b.calculado) + ("+t_zona" if b.alerta_t_zona else "")
        eq = b.dispositivo_id or "sin_equipo"
        # C-022: la consola y los logs llevan el id, nunca el nombre del bombero.
        r[f"bombero:{b.bombero_id}:{eq}"] = (f"bombero:{b.bombero_id} ({eq})", resumen)
    for c in f.cuadrillas:
        estado = "replegada" if c.desplegada_desde is None else "desplegada"
        r[f"cuadrilla:{c.cuadrilla.id}"] = (f"cuadrilla {c.cuadrilla.nombre}", estado + ("+rotar" if c.alerta_t_zona else ""))
    for v in f.alarmas:
        quien = f"bombero:{v.bombero_id}" if v.bombero_id is not None else None
        quien = quien or v.alarma.dispositivo_id or etiqueta_node_id(v.alarma.node_id)
        r[f"alarma:{v.alarma.id}"] = (f"mayday de {quien}", v.estado.value)
    for n in f.sin_enlazar:
        r[f"equipo:{n.dispositivo_id}"] = (f"{n.dispositivo_id} sin enlazar", _resumen(n.calculado))
    for n in f.infraestructura:
        r[f"equipo:{n.dispositivo_id}"] = (f"{n.dispositivo_id} ({n.tipo})", _resumen(n.calculado))
    for n in f.no_identificados:
        assert n.node_id is not None
        r[f"nodo:{n.node_id}"] = (f"no identificado {etiqueta_node_id(n.node_id)}", _resumen(n.calculado))
    return r


def transiciones(antes: Foto | None, despues: Foto) -> list[Transicion]:
    """Lo que cambió de estado entre dos fotos (no cuenta el paso de las edades)."""
    a = {} if antes is None else _estados(antes)
    d = _estados(despues)
    cambios = []
    for clave in [*a.keys(), *(k for k in d if k not in a)]:
        ea = a.get(clave, (None, None))
        ed = d.get(clave, (None, None))
        if ea[1] != ed[1]:
            cambios.append(Transicion(clave, ed[0] or ea[0] or clave, ea[1], ed[1]))
    return cambios
