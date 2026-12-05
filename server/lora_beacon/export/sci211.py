"""Exportación SCI 211 (Control de Recursos / Llegadas) en CSV provisorio (A12, A13, D64)."""

from __future__ import annotations

from typing import Any

import aiosqlite

from ..config import Parametros
from ..db import eventos, incidentes, padron, personal, tiempo
from ..db._comun import todos
from ..db.modelos import Incidente
from . import MARCA_PROVISORIA_SCI, a_csv, hora_local, texto_utm


async def datos_sci211(
    c: aiosqlite.Connection, inc: Incidente, p: Parametros
) -> list[dict[str, Any]]:
    """Una fila por bombero que participó en el incidente (D64: cambio de equipo no duplica llegada)."""
    llegadas = await eventos.llegadas_bomberos(c, inc.id)
    asigs = await incidentes.asignaciones(c, inc.id)
    bomberos = {b.id: b for b in await personal.bomberos(c)}
    comp_por_id = {co.id: co for co in await padron.companias(c)}

    por_bombero: dict[int, list[Any]] = {}
    for a in asigs:
        por_bombero.setdefault(a.bombero_id, []).append(a)

    # Última posición atribuida a cada bombero (respetando cambios de equipo D63).
    eventos_inc = await todos(
        c,
        "SELECT dispositivo_id, ts_rx, lat, lon FROM evento "
        "WHERE incidente_id = ? AND dispositivo_id IS NOT NULL AND lat IS NOT NULL ORDER BY id",
        (inc.id,),
    )
    asig_por_eq: dict[str, list[tuple[int, Any, Any]]] = {}
    for a in asigs:
        if a.dispositivo_id is not None:
            asig_por_eq.setdefault(a.dispositivo_id, []).append((a.bombero_id, a.desde, a.hasta))

    ult_pos: dict[int, tuple[float, float, str]] = {}
    for ev in eventos_inc:
        ts_rx = tiempo.desde_texto(ev["ts_rx"])
        for bid, desde, hasta in asig_por_eq.get(ev["dispositivo_id"], ()):
            if desde <= ts_rx and (hasta is None or ts_rx < hasta):
                ult_pos[bid] = (ev["lat"], ev["lon"], ev["ts_rx"])
                break

    # Cuadrilla más reciente o vigente del bombero en el incidente.
    filas_cu = await todos(
        c,
        "SELECT m.bombero_id, c.nombre, m.hasta FROM miembro_cuadrilla m "
        "JOIN cuadrilla c ON c.id = m.cuadrilla_id "
        "WHERE c.incidente_id = ? ORDER BY m.id",
        (inc.id,),
    )
    cuadrilla_de: dict[int, str] = {}
    for f in filas_cu:
        cuadrilla_de[f["bombero_id"]] = f["nombre"]

    filas = []
    for bid, lista in sorted(por_bombero.items(), key=lambda kv: (kv[1][0].desde, kv[0])):
        b = bomberos.get(bid)
        equipos = list(dict.fromkeys(a.dispositivo_id for a in lista if a.dispositivo_id is not None))
        if b is None:
            nombre = f"Bombero {bid}"
        elif not b.caracterizado:
            cia = comp_por_id.get(b.compania_id) if b.compania_id is not None else None
            eq_txt = equipos[0] if equipos else str(bid)
            nombre = (
                f"Sin caracterizar ({cia.nombre_corto} · Nodo {eq_txt})"
                if cia is not None
                else f"Sin caracterizar (Nodo {eq_txt})"
            )
        else:
            nombre = b.nombre
        llegada = llegadas.get(bid)
        pos = ult_pos.get(bid)
        zb, este, norte, utm_txt = texto_utm(pos[0] if pos else None, pos[1] if pos else None, p)
        sin_equipo = len(equipos) == 0
        estado_enlace = "Enlazado al cierre" if any(a.hasta is None for a in lista) else "Desenlazado"
        if inc.fin is not None and all(a.hasta is not None and a.hasta == inc.fin for a in lista):
            estado_enlace = "Cerrado con el incidente"
        rol_txt = (b.rango or b.rol) if b else None
        filas.append(
            {
                "bombero_id": bid,
                "nombre": nombre,
                "rol": rol_txt or "Bombero",
                "equipos": " -> ".join(equipos) if equipos else "Sin dispositivo",
                "cuadrilla": cuadrilla_de.get(bid, "Sin asignar (PM)"),
                "hora_enlace": hora_local(lista[0].desde),
                "hora_llegada": hora_local(llegada),
                "hora_salida": "" if lista[-1].hasta is None else hora_local(lista[-1].hasta),
                "utm_zona": zb,
                "utm_este": este,
                "utm_norte": norte,
                "ultima_posicion_utm": utm_txt,
                "estado": (
                    f"{estado_enlace} (sin dispositivo)"
                    if sin_equipo
                    else (estado_enlace if llegada is not None else f"{estado_enlace} (sin reporte)")
                ),
            }
        )
    return filas


async def exportar_sci211(c: aiosqlite.Connection, inc: Incidente, p: Parametros) -> bytes:
    """Genera el CSV SCI 211 (provisorio CONAFOR, UTF-8 con BOM, UTM WGS-84)."""
    datos = await datos_sci211(c, inc, p)
    filas: list[list[Any]] = [
        [MARCA_PROVISORIA_SCI],
        [
            "Formulario",
            "SCI 211 · Control de Recursos (Llegadas)",
            "Incidente",
            inc.nombre,
            "Tipo",
            inc.tipo,
            "Inicio",
            hora_local(inc.inicio),
            "Fin",
            hora_local(inc.fin),
            "Modo sombra",
            "Sí" if inc.modo_sombra else "No",
        ],
        [
            "Bombero",
            "Rol",
            "Equipo(s)",
            "Cuadrilla",
            "Hora enlace",
            "Hora llegada (primer paquete)",
            "Hora salida",
            "UTM Zona",
            "UTM Este (m)",
            "UTM Norte (m)",
            "Última posición UTM (WGS-84)",
            "Estado",
        ],
    ]
    for d in datos:
        filas.append(
            [
                d["nombre"],
                d["rol"],
                d["equipos"],
                d["cuadrilla"],
                d["hora_enlace"],
                d["hora_llegada"] or "Sin reporte",
                d["hora_salida"],
                d["utm_zona"],
                d["utm_este"],
                d["utm_norte"],
                d["ultima_posicion_utm"],
                d["estado"],
            ]
        )
    return a_csv(filas)
