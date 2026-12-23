"""Exportación SCI 204 (Asignaciones Tácticas / Cuadrillas) en CSV provisorio (A13)."""

from __future__ import annotations

from typing import Any

import aiosqlite

from ..config import Parametros
from ..db import cuadrillas, incidentes, padron, personal, tiempo
from ..db._comun import todos
from ..db.modelos import Cuadrilla, Incidente, desde_fila
from . import MARCA_PROVISORIA_SCI, a_csv, duracion_texto, hora_local


async def datos_sci204(c: aiosqlite.Connection, inc: Incidente) -> list[dict[str, Any]]:
    """Resumen por cuadrilla del incidente (miembros, líder, tareas y despliegues)."""
    bomberos = {b.id: b for b in await personal.bomberos(c)}
    comp_por_id = {co.id: co for co in await padron.companias(c)}
    asigs = await incidentes.asignaciones(c, inc.id)
    eq_por_bombero: dict[int, str | None] = {}
    for a in asigs:
        if a.dispositivo_id is not None:
            eq_por_bombero[a.bombero_id] = a.dispositivo_id
        else:
            eq_por_bombero.setdefault(a.bombero_id, None)

    def etiqueta_bombero(bid: int) -> str:
        b = bomberos.get(bid)
        if b is None:
            return str(bid)
        eq_id = eq_por_bombero.get(bid)
        if not b.caracterizado:
            cia = comp_por_id.get(b.compania_id) if b.compania_id is not None else None
            eq_txt = eq_id or str(bid)
            return (
                f"Sin caracterizar ({cia.nombre_corto} · Nodo {eq_txt})"
                if cia is not None
                else f"Sin caracterizar (Nodo {eq_txt})"
            )
        if eq_id is None:
            return f"{b.nombre} (Sin dispositivo)"
        return b.nombre
    filas_cu = await todos(
        c, "SELECT * FROM cuadrilla WHERE incidente_id = ? ORDER BY orden, id", (inc.id,)
    )
    resultado = []
    for f in filas_cu:
        cu = desde_fila(Cuadrilla, f)
        miembros = await todos(
            c,
            "SELECT m.bombero_id, m.desde, m.hasta FROM miembro_cuadrilla m "
            "WHERE m.cuadrilla_id = ? ORDER BY m.id",
            (cu.id,),
        )
        tareas_cu = await cuadrillas.tareas(c, cu.id)
        desps = await todos(
            c, "SELECT desde, hasta FROM despliegue WHERE cuadrilla_id = ? ORDER BY id", (cu.id,)
        )
        total_s = 0.0
        desplegada_ahora = False
        for d in desps:
            d_desde = tiempo.desde_texto(d["desde"])
            d_hasta = tiempo.opcional(d["hasta"])
            if d_hasta is None:
                desplegada_ahora = True
                if inc.fin is not None:
                    total_s += (inc.fin - d_desde).total_seconds()
            else:
                total_s += (d_hasta - d_desde).total_seconds()

        nombres_m = []
        for m in miembros:
            etq = etiqueta_bombero(m["bombero_id"])
            if m["bombero_id"] == cu.lider_bombero_id:
                etq = f"{etq} (Líder)"
            nombres_m.append(etq)
        integrantes_lista = list(dict.fromkeys(nombres_m))
        if cu.sin_nominar > 0:
            integrantes_lista.append(f"+{cu.sin_nominar} sin nominar")

        lider_txt = etiqueta_bombero(cu.lider_bombero_id) if cu.lider_bombero_id is not None else ""
        tarea_actual = tareas_cu[-1].texto if tareas_cu else ""
        n_nominados = len({m["bombero_id"] for m in miembros})
        resultado.append(
            {
                "cuadrilla_id": cu.id,
                "nombre": cu.nombre,
                "unidad_sci": cu.unidad_sci or "",
                "lider": lider_txt,
                "tarea": tarea_actual,
                "integrantes": "; ".join(integrantes_lista),
                "sin_nominar": cu.sin_nominar,
                "cantidad_integrantes": n_nominados + cu.sin_nominar,
                "despliegues": len(desps),
                "tiempo_desplegado_s": round(total_s) if desps else 0,
                "tiempo_desplegado": duracion_texto(total_s) if desps else "00:00:00",
                "creada": hora_local(cu.creada),
                "disuelta": hora_local(cu.disuelta),
                "estado": "Desplegada" if desplegada_ahora and cu.disuelta is None else ("Disuelta" if cu.disuelta else "Replegada"),
            }
        )
    return resultado


async def exportar_sci204(c: aiosqlite.Connection, inc: Incidente, _p: Parametros) -> bytes:
    """Genera el CSV SCI 204 (provisorio CONAFOR, UTF-8 con BOM)."""
    datos = await datos_sci204(c, inc)
    filas: list[list[Any]] = [
        [MARCA_PROVISORIA_SCI],
        [
            "Formulario",
            "SCI 204 · Asignaciones Tácticas",
            "Incidente",
            inc.nombre,
            "Tipo",
            inc.tipo,
            "Inicio",
            hora_local(inc.inicio),
            "Fin",
            hora_local(inc.fin),
            "Modo sombra",  # D107: la marca va en las cuatro exportaciones
            "Sí" if inc.modo_sombra else "No",
        ],
        [
            "Cuadrilla",
            "Unidad SCI",
            "Líder",
            "Tarea asignada",
            "Integrantes",
            "N° integrantes",
            "Despliegues",
            "Tiempo total desplegado",
            "Creada",
            "Disuelta",
            "Estado",
        ],
    ]
    for d in datos:
        filas.append(
            [
                d["nombre"],
                d["unidad_sci"],
                d["lider"],
                d["tarea"],
                d["integrantes"],
                d["cantidad_integrantes"],
                d["despliegues"],
                d["tiempo_desplegado"],
                d["creada"],
                d["disuelta"],
                d["estado"],
            ]
        )
    return a_csv(filas)
