"""Reproducción histórica de un incidente sobre la línea de tiempo real (SW-DAT-04, A21).

Reconstruye cuadros cronológicos desde `evento.ts_rx`, pasando cada paquete por el motor puro
(`engine/motor.py`) y componiendo la foto en cada instante `t`. Así los estados reproducidos siguen
las mismas reglas (E1–E7) que la operación en vivo.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any

import aiosqlite

from ..config import Parametros
from ..db import cuadrillas, eventos, incidentes, personal, posiciones, tiempo
from ..db._comun import todos
from ..db.cuadrillas import CuadrillaVigente
from ..db.modelos import Alarma, Cuadrilla, Despliegue, Incidente, TipoEvento, desde_fila
from ..geo.utm import a_utm
from ..ingest.modelo import EventoRadio
from .foto import componer
from .motor import EstadoNodo, ParamsMotor, Posicion, aplicar, hora_del_fix

MAX_CUADROS_REGULARES = 120


def _utm_dict(lat: float, lon: float, p: Parametros) -> dict[str, Any]:
    u = a_utm(lat, lon, p.geo.zona_utm, p.geo.hemisferio)
    return {"zona": u.zona, "letra": u.letra, "este": u.este, "norte": u.norte}


def _pos_dict(pos: Posicion | None, p: Parametros) -> dict[str, Any] | None:
    if pos is None:
        return None
    return {
        "lat": pos.lat,
        "lon": pos.lon,
        "alt_m": pos.alt_m,
        "ts": None if pos.ts is None else tiempo.a_texto(pos.ts),
        "utm": _utm_dict(pos.lat, pos.lon, p),
    }


def _alarma_en(a: Alarma, t: datetime) -> Alarma:
    """Proyecta los hitos de la alarma hasta el instante `t`."""
    return replace(
        a,
        ts_ack=a.ts_ack if a.ts_ack is not None and a.ts_ack <= t else None,
        ack_por=a.ack_por if a.ts_ack is not None and a.ts_ack <= t else None,
        ts_cancelacion=a.ts_cancelacion if a.ts_cancelacion is not None and a.ts_cancelacion <= t else None,
        cancelado_por=a.cancelado_por if a.ts_cancelacion is not None and a.ts_cancelacion <= t else None,
        ts_cierre=a.ts_cierre if a.ts_cierre is not None and a.ts_cierre <= t else None,
        cierre_por=a.cierre_por if a.ts_cierre is not None and a.ts_cierre <= t else None,
        confirmado_por=a.confirmado_por if a.ts_cierre is not None and a.ts_cierre <= t else None,
        confirmado_texto=a.confirmado_texto if a.ts_cierre is not None and a.ts_cierre <= t else None,
    )


async def construir_reproduccion(
    c: aiosqlite.Connection, inc: Incidente, p: Parametros
) -> dict[str, Any]:
    """Genera la línea de tiempo real (`evento.ts_rx`) de un incidente (abierto o cerrado)."""
    pm = ParamsMotor.desde(p)
    evs_bd = await eventos.listar(c, incidente_id=inc.id)
    evs = [EventoRadio.desde_evento(e) for e in evs_bd]
    evs.sort(key=lambda e: e.ts_rx)

    bomberos = {b.id: b for b in await personal.bomberos(c)}
    dispositivos = await personal.dispositivos(c)
    registrados = await personal.node_ids_registrados(c)
    asigs = await incidentes.asignaciones(c, inc.id)

    filas_cu = await todos(
        c, "SELECT * FROM cuadrilla WHERE incidente_id = ? ORDER BY orden, id", (inc.id,)
    )
    lista_cu = [desde_fila(Cuadrilla, f) for f in filas_cu]
    cu_ids = [cu.id for cu in lista_cu]

    miembros_por_cu: dict[int, list[tuple[int, datetime, datetime | None]]] = {}
    tareas_por_cu: dict[int, list[tuple[datetime, str]]] = {}
    despliegues_por_cu: dict[int, list[Despliegue]] = {}
    if cu_ids:
        for cu_id in cu_ids:
            for m in await todos(
                c, "SELECT bombero_id, desde, hasta FROM miembro_cuadrilla WHERE cuadrilla_id = ? ORDER BY id", (cu_id,)
            ):
                miembros_por_cu.setdefault(cu_id, []).append(
                    (m["bombero_id"], tiempo.desde_texto(m["desde"]), tiempo.opcional(m["hasta"]))
                )
            tareas_por_cu[cu_id] = [(t.desde, t.texto) for t in await cuadrillas.tareas(c, cu_id)]
            for d in await todos(c, "SELECT * FROM despliegue WHERE cuadrilla_id = ? ORDER BY id", (cu_id,)):
                despliegues_por_cu.setdefault(cu_id, []).append(desde_fila(Despliegue, d))

    alarmas_bd = [
        desde_fila(Alarma, f)
        for f in await todos(
            c, "SELECT * FROM alarma WHERE incidente_id = ? ORDER BY id", (inc.id,)
        )
    ]

    pm_manual = await posiciones.pm_actual(c, inc.id)
    infra_manual = await posiciones.infra_actuales(c)

    fin = inc.fin or (evs[-1].ts_rx if evs else inc.inicio)
    if fin < inc.inicio:
        fin = inc.inicio
    duracion_s = max(0.0, (fin - inc.inicio).total_seconds())
    paso_s = max(15.0, duracion_s / MAX_CUADROS_REGULARES) if duracion_s > 0 else 15.0

    # Instantes clave: inicio, fin, pasos regulares y cada hito operativo/alarma.
    instantes: set[datetime] = {inc.inicio, fin}
    cur = inc.inicio
    while cur < fin:
        instantes.add(cur)
        cur = cur + timedelta(seconds=paso_s)
    hitos: list[dict[str, Any]] = [{"ts": tiempo.a_texto(inc.inicio), "tipo": "inicio", "etiqueta": "Apertura del incidente"}]
    for a in alarmas_bd:
        instantes.add(a.ts_inicio)
        hitos.append({"ts": tiempo.a_texto(a.ts_inicio), "tipo": "mayday", "etiqueta": f"Mayday {a.dispositivo_id or f'!{a.node_id:08x}'}"})
        for extra_ts in (a.ts_ack, a.ts_cancelacion, a.ts_cierre):
            if extra_ts is not None:
                instantes.add(extra_ts)
    for desps in despliegues_por_cu.values():
        for d in desps:
            instantes.add(d.desde)
            if d.hasta is not None:
                instantes.add(d.hasta)
    for e in evs:
        if e.tipo in (TipoEvento.INMOVIL, TipoEvento.APAGADO_TERMICO):
            instantes.add(e.ts_rx)
    if inc.fin is not None:
        hitos.append({"ts": tiempo.a_texto(inc.fin), "tipo": "fin", "etiqueta": "Cierre del incidente"})
    hitos.sort(key=lambda h: h["ts"])

    linea_tiempo = sorted(t for t in instantes if inc.inicio <= t <= fin)

    nodos: dict[int, EstadoNodo] = {}
    idx_ev = 0
    cuadros: list[dict[str, Any]] = []

    for t in linea_tiempo:
        while idx_ev < len(evs) and evs[idx_ev].ts_rx <= t:
            ev = evs[idx_ev]
            nodos[ev.node_id] = aplicar(nodos.get(ev.node_id), ev, pm)
            idx_ev += 1

        asig_t = [a for a in asigs if a.desde <= t and (a.hasta is None or t < a.hasta)]
        vigentes_t: list[CuadrillaVigente] = []
        for cu in lista_cu:
            if cu.creada > t or (cu.disuelta is not None and t >= cu.disuelta):
                continue
            m_activos = [
                (bid, m_desde)
                for bid, m_desde, m_hasta in miembros_por_cu.get(cu.id, ())
                if m_desde <= t and (m_hasta is None or t < m_hasta)
            ]
            ids = [bid for bid, _ in m_activos]
            if cu.lider_bombero_id in ids:
                ids.remove(cu.lider_bombero_id)
                ids.insert(0, cu.lider_bombero_id)
            t_previas = [txt for ts_t, txt in tareas_por_cu.get(cu.id, ()) if ts_t <= t]
            desp_t = next(
                (d for d in despliegues_por_cu.get(cu.id, ()) if d.desde <= t and (d.hasta is None or t < d.hasta)),
                None,
            )
            vigentes_t.append(
                CuadrillaVigente(
                    cuadrilla=cu,
                    miembros=ids,
                    tarea=t_previas[-1] if t_previas else None,
                    ingreso={bid: m_desde for bid, m_desde in m_activos},
                    despliegue=desp_t,
                )
            )

        alarmas_t = [
            _alarma_en(a, t)
            for a in alarmas_bd
            if a.ts_inicio <= t and (a.ts_cierre is None or t < a.ts_cierre)
        ]

        foto = componer(
            ahora=t,
            p=pm,
            incidente=inc,
            bomberos=bomberos,
            dispositivos=dispositivos,
            asignaciones=asig_t,
            cuadrillas=vigentes_t,
            alarmas=alarmas_t,
            nodos=nodos,
            node_ids_registrados=registrados,
            pm_manual=pm_manual if pm_manual and pm_manual.ts <= t else None,
            infra_manual={k: v for k, v in infra_manual.items() if v.ts <= t},
        )

        filas_b = []
        for b in foto.bomberos:
            filas_b.append(
                {
                    "bombero_id": b.bombero_id,
                    "nombre": b.nombre,
                    "dispositivo_id": b.dispositivo_id,
                    "cuadrilla": b.cuadrilla,
                    "lider": b.lider,
                    "estado": b.calculado.estado.value,
                    "posicion": _pos_dict(None if b.nodo is None else b.nodo.posicion, p),
                }
            )
        filas_i = []
        for n in foto.infraestructura:
            assert n.dispositivo_id is not None
            pos = None if n.nodo is None else n.nodo.posicion
            if n.tipo == "gateway" and foto.pm_manual and foto.pm_manual.modo == "manual" and foto.pm_manual.lat is not None and foto.pm_manual.lon is not None:
                pos = Posicion(foto.pm_manual.lat, foto.pm_manual.lon, foto.pm_manual.alt_m, foto.pm_manual.ts)
            elif n.tipo != "gateway":
                im = foto.infra_manual.get(n.dispositivo_id)
                if im and im.modo == "manual" and im.lat is not None and im.lon is not None:
                    pos = Posicion(im.lat, im.lon, im.alt_m, im.ts)
            filas_i.append(
                {
                    "dispositivo_id": n.dispositivo_id,
                    "tipo_dispositivo": n.tipo,
                    "estado": n.calculado.estado.value,
                    "bat_pct": None if n.nodo is None else n.nodo.bat_pct,
                    "alimentacion_externa": n.calculado.alimentacion_externa,
                    "posicion": _pos_dict(pos, p),
                }
            )
        if not any(f["tipo_dispositivo"] == "gateway" for f in filas_i) and foto.pm_manual and foto.pm_manual.modo == "manual" and foto.pm_manual.lat is not None and foto.pm_manual.lon is not None:
            filas_i.append(
                {
                    "dispositivo_id": "PM",
                    "tipo_dispositivo": "gateway",
                    "estado": "ok",
                    "bat_pct": None,
                    "alimentacion_externa": True,
                    "posicion": _pos_dict(Posicion(foto.pm_manual.lat, foto.pm_manual.lon, foto.pm_manual.alt_m, foto.pm_manual.ts), p),
                }
            )
        filas_a = [
            {
                "id": v.alarma.id,
                "estado": v.estado.value,
                "nombre": v.nombre or v.alarma.dispositivo_id or f"!{v.alarma.node_id:08x}",
                "posicion": _pos_dict(v.posicion, p),
            }
            for v in foto.alarmas
        ]
        cuadros.append(
            {
                "ts": tiempo.a_texto(t),
                "bomberos": filas_b,
                "infraestructura": filas_i,
                "alarmas": filas_a,
            }
        )

    # Recorridos por bombero hasta cada instante (lat/lon + ts) para dibujar rastros durante la reproducción.
    rastros = await eventos.recorridos(
        c,
        inc.id,
        None,
        lambda e: e.ts_rx if e.tipo == TipoEvento.POS.value else hora_del_fix(EventoRadio.desde_evento(e)),
    )

    return {
        "incidente": {
            "id": inc.id,
            "nombre": inc.nombre,
            "tipo": inc.tipo,
            "inicio": tiempo.a_texto(inc.inicio),
            "fin": tiempo.a_texto(fin),
            "cerrado": inc.fin is not None,
            "modo_sombra": inc.modo_sombra,
            "t_zona_min": inc.t_zona_min,
            "t_rastro": inc.t_rastro,
        },
        "duracion_s": round(duracion_s, 1),
        "hitos": hitos,
        "cuadros": cuadros,
        "rastros": {
            str(bid): [[tiempo.a_texto(ts), lat, lon] for ts, lat, lon in pts]
            for bid, pts in rastros.items()
        },
    }
