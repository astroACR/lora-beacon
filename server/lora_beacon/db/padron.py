"""Cuerpo de Bomberos, compañías, oficialidad, especialidades, padrón offline y caracterización (D90–D93).

* Desacoplado de cualquier Cuerpo específico (D92): toda la identidad institucional, compañías
  (1..N o brigadas B1, rangos opcionales de hasta 4 dígitos), oficialidad con patrones de clave
  radial (K1, 4{cia}, {cia}01) y catálogo maestro de especialidades viven en BD y se cargan vía
  archivo `.xlsx` formato tipo.
* Soporte híbrido de personal con y sin wearable (D93): caracterización de wearables,
  incorporación nominal (`dispositivo_id = NULL`) y promoción sin fricción al entregar un beacon.
"""

from __future__ import annotations

import csv
import io
import json
import re
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

import aiosqlite

from . import bitacora, cuadrillas, incidentes, tiempo
from ._comun import exigir_tx, insertar, modificar, texto_no_vacio, todos, uno
from .conexion import ErrorDatos
from .cuerpo_xlsx import PLANTILLA_OFICIALIDAD_BASE, normalizar_clave, resolver_patron_clave
from .modelos import (
    Asignacion,
    Bombero,
    Compania,
    Cuerpo,
    Especialidad,
    Oficialidad,
    TipoBitacora,
    TipoDispositivo,
    Voluntario,
    desde_fila,
)

_RE_NUMERO = re.compile(r"(\d+)")

# Compatibilidad de constantes para pruebas heredadas (los datos reales vienen de tabla `especialidades`).
ESPECIALIDADES_CBP: tuple[str, ...] = (
    "GTO Forestal",
    "Op. Rescate",
    "Op. Trauma",
    "Investigador de Incendios",
)


def _oficialidad_por_defecto() -> tuple[Oficialidad, ...]:
    return tuple(
        Oficialidad(id=i, cargo=c, ambito=a, tipo=t, orden_mando=o, patron_clave_radial=p)
        for i, (c, a, t, o, p) in enumerate(PLANTILLA_OFICIALIDAD_BASE, start=1)
    )


def info_mando_detalle(
    rango: str | None,
    compania_id: int | None,
    *,
    clave_radial: str | None = None,
    lista_oficialidad: Sequence[Oficialidad] | None = None,
    compania_codigo: str | None = None,
) -> tuple[int, str | None, str]:
    """Devuelve `(orden_mando, codigo_oficial, ambito)` según el catálogo `oficialidad` del Cuerpo.

    * `ambito`: `'comandancia'` o `'compania'`.
    * En operación el mando se comunica exclusivamente por clave radial (D92): si `clave_radial`
      viene explícita, tiene prioridad; si no, se resuelve `patron_clave_radial` con el código
      de compañía.
    """
    catalogo = lista_oficialidad if lista_oficialidad is not None and len(lista_oficialidad) > 0 else _oficialidad_por_defecto()
    codigo_cia = compania_codigo if compania_codigo is not None else (str(compania_id) if compania_id is not None else None)
    clave_explicita = clave_radial.strip() if clave_radial and clave_radial.strip() else None

    if not rango:
        return 99, clave_explicita, "compania"

    r_norm = normalizar_clave(rango)
    match: Oficialidad | None = None
    for od in catalogo:
        if normalizar_clave(od.cargo) == r_norm:
            match = od
            break
    # Tolerancia a abreviaturas comunes (ej. "Tte 1º", "1er Comandante")
    if match is None and (r_norm.startswith("tte") or "teniente" in r_norm):
        for n in ("1", "2", "3", "4"):
            if n in r_norm:
                for od in catalogo:
                    on = normalizar_clave(od.cargo)
                    if "teniente" in on and n in on:
                        match = od
                        break
                if match is not None:
                    break

    if match is None:
        return 99, clave_explicita, "compania"

    if match.tipo != "operativo":
        return match.orden_mando, clave_explicita, match.ambito

    clave_final = clave_explicita or resolver_patron_clave(match.patron_clave_radial, codigo_cia)
    return match.orden_mando, clave_final, match.ambito


def info_mando(
    rango: str | None,
    compania_id: int | None,
    *,
    clave_radial: str | None = None,
    lista_oficialidad: Sequence[Oficialidad] | None = None,
    compania_codigo: str | None = None,
) -> tuple[int, str | None]:
    """Devuelve `(orden_mando, codigo_oficial)` (wrapper compatible)."""
    orden, codigo, _ambito = info_mando_detalle(
        rango,
        compania_id,
        clave_radial=clave_radial,
        lista_oficialidad=lista_oficialidad,
        compania_codigo=compania_codigo,
    )
    return orden, codigo


def inferir_compania_id(dispositivo_id: str | None, lista_companias: Sequence[Compania]) -> int | None:
    """Infiere la compañía desde la etiqueta del wearable si la compañía define rango (1..9999).

    Si las compañías no definen rangos (pool común) o el número no coincide, devuelve `None`
    ("Sin compañía" hasta caracterizar).
    """
    if not dispositivo_id:
        return None
    coincidencias = _RE_NUMERO.findall(dispositivo_id)
    if not coincidencias:
        return None
    numero = int(coincidencias[-1])
    for c in lista_companias:
        if c.tiene_rango and c.rango_inicio <= numero <= c.rango_fin:
            return c.id
    return None


async def obtener_cuerpo(c: aiosqlite.Connection) -> Cuerpo | None:
    fila = await uno(c, "SELECT * FROM cuerpo WHERE id = 1")
    return None if fila is None else desde_fila(Cuerpo, fila)


async def oficialidad(c: aiosqlite.Connection) -> list[Oficialidad]:
    filas = await todos(c, "SELECT * FROM oficialidad ORDER BY orden_mando, id")
    return [desde_fila(Oficialidad, f) for f in filas]


async def especialidades(c: aiosqlite.Connection) -> list[Especialidad]:
    filas = await todos(c, "SELECT * FROM especialidades ORDER BY id")
    return [desde_fila(Especialidad, f) for f in filas]


async def companias(c: aiosqlite.Connection) -> list[Compania]:
    filas = await todos(c, "SELECT * FROM companias ORDER BY id")
    return [desde_fila(Compania, f) for f in filas]


async def obtener_compania(c: aiosqlite.Connection, compania_id: int) -> Compania | None:
    fila = await uno(c, "SELECT * FROM companias WHERE id = ?", (compania_id,))
    return None if fila is None else desde_fila(Compania, fila)


async def obtener_voluntario(c: aiosqlite.Connection, numero_servicio: int) -> Voluntario | None:
    fila = await uno(c, "SELECT * FROM voluntarios WHERE numero_servicio = ?", (numero_servicio,))
    return None if fila is None else desde_fila(Voluntario, fila)


async def buscar_voluntarios(c: aiosqlite.Connection, q: str = "", limite: int = 30) -> list[Voluntario]:
    """Búsqueda instantánea en el padrón offline activo por número de servicio, nombre o clave radial."""
    consulta = q.strip()
    if not consulta:
        filas = await todos(
            c,
            "SELECT * FROM voluntarios WHERE activo = 1 ORDER BY coalesce(compania_id, 0), numero_servicio LIMIT ?",
            (limite,),
        )
        return [desde_fila(Voluntario, f) for f in filas]
    if consulta.isdigit():
        filas = await todos(
            c,
            "SELECT * FROM voluntarios WHERE activo = 1 "
            "AND (numero_servicio = ? OR CAST(numero_servicio AS TEXT) LIKE ? OR lower(coalesce(clave_radial, '')) LIKE lower(?)) "
            "ORDER BY (numero_servicio = ?) DESC, numero_servicio LIMIT ?",
            (int(consulta), f"{consulta}%", f"{consulta}%", int(consulta), limite),
        )
        return [desde_fila(Voluntario, f) for f in filas]
    like = f"%{consulta}%"
    filas = await todos(
        c,
        "SELECT * FROM voluntarios WHERE activo = 1 "
        "AND (lower(nombre) LIKE lower(?) OR lower(rango) LIKE lower(?) "
        "OR lower(coalesce(clave_radial, '')) LIKE lower(?) OR lower(especialidades) LIKE lower(?)) "
        "ORDER BY coalesce(compania_id, 0), numero_servicio LIMIT ?",
        (like, like, like, like, limite),
    )
    return [desde_fila(Voluntario, f) for f in filas]


async def buscar_voluntarios_con_mando(
    c: aiosqlite.Connection,
    *,
    q: str = "",
    limite: int = 30,
    companias_lista: Sequence[Compania] | None = None,
    oficialidad_lista: Sequence[Oficialidad] | None = None,
) -> list[tuple[Voluntario, int, str | None, str]]:
    """Búsqueda en el padrón activo por nombre, número de servicio y clave radial/cargo resuelta (ej. '43', 'K1')."""
    comps = companias_lista if companias_lista is not None else await companias(c)
    ofs = oficialidad_lista if oficialidad_lista is not None else await oficialidad(c)
    comp_por_id = {comp.id: comp for comp in comps}

    filas = await todos(
        c,
        "SELECT * FROM voluntarios WHERE activo = 1 ORDER BY coalesce(compania_id, 0), numero_servicio",
    )
    todos_vols = [desde_fila(Voluntario, f) for f in filas]

    consulta = normalizar_clave(q)
    resultados: list[tuple[tuple[int, int, int, int], tuple[Voluntario, int, str | None, str]]] = []

    for v in todos_vols:
        cia = comp_por_id.get(v.compania_id) if v.compania_id is not None else None
        orden_m, cod_of, ambito = info_mando_detalle(
            v.rango,
            v.compania_id,
            clave_radial=v.clave_radial,
            lista_oficialidad=ofs,
            compania_codigo=None if cia is None else cia.codigo_efectivo,
        )
        cia_ord = v.compania_id if v.compania_id is not None else 0

        if not consulta:
            resultados.append(((0, cia_ord, orden_m, v.numero_servicio), (v, orden_m, cod_of, ambito)))
            continue

        cod_norm = normalizar_clave(cod_of) if cod_of else ""
        num_txt = str(v.numero_servicio)
        nombre_norm = normalizar_clave(v.nombre)
        rango_norm = normalizar_clave(v.rango or "")
        esp_norm = normalizar_clave(" ".join(v.especialidades))

        prioridad: int | None = None
        if num_txt == consulta:
            prioridad = 0
        elif cod_norm and cod_norm == consulta:
            prioridad = 1
        elif cod_norm and cod_norm.startswith(consulta):
            prioridad = 2
        elif num_txt.startswith(consulta):
            prioridad = 3
        elif nombre_norm.startswith(consulta) or any(pal.startswith(consulta) for pal in nombre_norm.split()):
            prioridad = 4
        elif consulta in nombre_norm or consulta in rango_norm or (cod_norm and consulta in cod_norm) or consulta in esp_norm:
            prioridad = 5

        if prioridad is not None:
            resultados.append(((prioridad, orden_m, cia_ord, v.numero_servicio), (v, orden_m, cod_of, ambito)))

    resultados.sort(key=lambda item: item[0])
    return [item[1] for item in resultados[:limite]]


def _parsear_especialidades(crudo: str) -> list[str]:
    if not crudo or not crudo.strip():
        return []
    txt = crudo.strip()
    if txt.startswith("["):
        try:
            datos = json.loads(txt)
            if isinstance(datos, list):
                return [str(x).strip() for x in datos if str(x).strip()]
        except json.JSONDecodeError:
            pass
    sep = ";" if ";" in txt else "|"
    return [p.strip() for p in txt.split(sep) if p.strip()]


async def importar_csv_texto(tx: aiosqlite.Connection, contenido: str) -> int:
    """Importa/actualiza voluntarios desde texto CSV heredado (compatibilidad). Devuelve cantidad procesada."""
    exigir_tx(tx)
    lector = csv.DictReader(io.StringIO(contenido))
    if not lector.fieldnames:
        raise ErrorDatos("el CSV del padrón está vacío o no tiene encabezados")
    requeridas = {"numero_servicio", "nombre", "compania_id", "rango"}
    presentes = {c.strip() for c in lector.fieldnames if c}
    faltantes = requeridas - presentes
    if faltantes:
        raise ErrorDatos(f"faltan columnas en el CSV del padrón: {', '.join(sorted(faltantes))}")

    total = 0
    for n_fila, fila in enumerate(lector, start=2):
        num_txt = (fila.get("numero_servicio") or "").strip()
        if not num_txt:
            continue
        try:
            num = int(num_txt)
            cia_txt = (fila.get("compania_id") or "").strip()
            cia = int(cia_txt) if cia_txt else None
        except ValueError:
            raise ErrorDatos(f"fila {n_fila}: numero_servicio y compania_id deben ser enteros") from None
        if num <= 0:
            raise ErrorDatos(f"fila {n_fila}: numero_servicio debe ser mayor que 0")
        nombre = texto_no_vacio(fila.get("nombre") or "", f"nombre (fila {n_fila})")
        rango = texto_no_vacio(fila.get("rango") or "Voluntario", f"rango (fila {n_fila})")
        clave = (fila.get("clave_radial") or "").strip() or None
        esps = _parsear_especialidades(fila.get("especialidades") or "")
        await modificar(
            tx,
            "INSERT INTO voluntarios (numero_servicio, nombre, compania_id, rango, clave_radial, especialidades, activo) "
            "VALUES (?, ?, ?, ?, ?, ?, 1) "
            "ON CONFLICT(numero_servicio) DO UPDATE SET "
            "nombre = excluded.nombre, "
            "compania_id = excluded.compania_id, "
            "rango = excluded.rango, "
            "clave_radial = excluded.clave_radial, "
            "especialidades = excluded.especialidades, "
            "activo = 1",
            (num, nombre, cia, rango, clave, json.dumps(esps, ensure_ascii=False)),
        )
        total += 1
    return total


async def sincronizar_csv(tx: aiosqlite.Connection, ruta: Path) -> int:
    """Sincroniza un archivo CSV de padrón si existe (compatibilidad)."""
    exigir_tx(tx)
    if not ruta.exists():
        return 0
    return await importar_csv_texto(tx, ruta.read_text(encoding="utf-8-sig"))


async def asegurar_operativo(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int,
    dispositivo_id: str,
    ts: datetime,
    perfil: str = "ci",
    forzar: bool = False,
) -> Asignacion | None:
    """Asegura que un wearable conocido tenga un registro operativo (asignación abierta) en el incidente."""
    exigir_tx(tx)
    abierta = await incidentes.asignacion_abierta(tx, incidente_id, dispositivo_id)
    if abierta is not None:
        return abierta
    if not forzar:
        previa = await uno(
            tx,
            "SELECT 1 FROM asignacion WHERE incidente_id = ? AND dispositivo_id = ? LIMIT 1",
            (incidente_id, dispositivo_id),
        )
        if previa is not None:
            return None
    comps = await companias(tx)
    cia_id = inferir_compania_id(dispositivo_id, comps)
    etiqueta_nombre = dispositivo_id if dispositivo_id.lower().startswith("nodo") else f"Nodo {dispositivo_id}"
    bombero_id = await insertar(
        tx,
        "INSERT INTO bombero (nombre, rol, activo, caracterizado, compania_id, especialidades) "
        "VALUES (?, NULL, 1, 0, ?, '[]')",
        (etiqueta_nombre, cia_id),
    )
    asg_id = await incidentes.asignar(
        tx,
        incidente_id=incidente_id,
        bombero_id=bombero_id,
        dispositivo_id=dispositivo_id,
        ts=ts,
        perfil=perfil,
    )
    fila = await uno(tx, "SELECT * FROM asignacion WHERE id = ?", (asg_id,))
    assert fila is not None
    return desde_fila(Asignacion, fila)


async def caracterizar_nodo(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int,
    dispositivo_id: str,
    ts: datetime,
    perfil: str,
    origen: str = "manual",
    numero_servicio: int | None = None,
    nombre: str | None = None,
    compania_id: int | None = None,
    rango: str | None = None,
    clave_radial: str | None = None,
    especialidades: Sequence[str] | None = None,
) -> tuple[int, int]:
    """Caracteriza un wearable (creando su registro operativo si aún no existía)."""
    exigir_tx(tx)
    if numero_servicio is None and not (nombre and nombre.strip()):
        raise ErrorDatos("indica numero_servicio o nombre para caracterizar el nodo")
    if origen not in ("manual", "telemetria"):
        raise ErrorDatos(f"origen de caracterización inválido: {origen!r}")

    asg = await asegurar_operativo(
        tx, incidente_id=incidente_id, dispositivo_id=dispositivo_id, ts=ts, perfil=perfil, forzar=True
    )
    assert asg is not None

    comps = await companias(tx)
    cia_final = compania_id if compania_id is not None else inferir_compania_id(dispositivo_id, comps)
    nombre_final = nombre.strip() if nombre and nombre.strip() else None
    rango_final = rango.strip() if rango and rango.strip() else None
    clave_final = clave_radial.strip() if clave_radial and clave_radial.strip() else None
    esps_final: list[str] = list(especialidades) if especialidades is not None else []

    if numero_servicio is not None:
        if numero_servicio <= 0:
            raise ErrorDatos("numero_servicio debe ser mayor que 0")
        # Evitar duplicar un voluntario ya incorporado en el incidente (X-06 / D93).
        otra_asg = await uno(
            tx,
            "SELECT a.id AS asg_id, a.bombero_id, a.dispositivo_id "
            "FROM asignacion a JOIN bombero b ON b.id = a.bombero_id "
            "WHERE a.incidente_id = ? AND a.hasta IS NULL AND b.numero_servicio = ? AND a.id != ? LIMIT 1",
            (incidente_id, numero_servicio, asg.id),
        )
        if otra_asg is not None:
            if otra_asg["dispositivo_id"] is not None:
                raise ErrorDatos(
                    f"el voluntario #{numero_servicio} ya está activo con el equipo {otra_asg['dispositivo_id']}"
                )
            # La asignación previa es nominal sin equipo: promover transfiriendo dispositivo_id y cerrando
            # la asignación provisional anónima del wearable para conservar cuadrilla, llegada y T_zona.
            t_txt = tiempo.a_texto(ts)
            await modificar(tx, "UPDATE asignacion SET hasta = ? WHERE id IN (?, ?)", (t_txt, asg.id, otra_asg["asg_id"]))
            await modificar(
                tx,
                "UPDATE bombero SET activo = 0 WHERE id = ? AND caracterizado = 0",
                (asg.bombero_id,),
            )
            nueva_asg_id = await insertar(
                tx,
                "INSERT INTO asignacion (incidente_id, bombero_id, dispositivo_id, desde) VALUES (?, ?, ?, ?)",
                (incidente_id, otra_asg["bombero_id"], dispositivo_id, t_txt),
            )
            await bitacora.registrar(
                tx,
                incidente_id=incidente_id,
                ts=ts,
                perfil=perfil,
                tipo=TipoBitacora.NOMINAL_PROMOVIDO,
                detalle={
                    "bombero_id": otra_asg["bombero_id"],
                    "dispositivo_id": dispositivo_id,
                    "numero_servicio": numero_servicio,
                    "asignacion_anterior": otra_asg["asg_id"],
                    "asignacion_nueva": nueva_asg_id,
                    "origen": origen,
                },
            )
            return int(otra_asg["bombero_id"]), nueva_asg_id

        vol = await obtener_voluntario(tx, numero_servicio)
        if vol is not None:
            nombre_final = nombre_final or vol.nombre
            cia_final = compania_id if compania_id is not None else vol.compania_id
            rango_final = rango_final or vol.rango
            clave_final = clave_final or vol.clave_radial
            if especialidades is None:
                esps_final = list(vol.especialidades)
        else:
            nombre_final = nombre_final or f"Voluntario #{numero_servicio}"
            rango_final = rango_final or "Voluntario"

    assert nombre_final is not None
    await modificar(
        tx,
        "UPDATE bombero SET nombre = ?, caracterizado = 1, numero_servicio = ?, compania_id = ?, "
        "rango = ?, clave_radial = ?, especialidades = ?, origen_caracterizacion = ? WHERE id = ?",
        (
            nombre_final,
            numero_servicio,
            cia_final,
            rango_final,
            clave_final,
            json.dumps(esps_final, ensure_ascii=False),
            origen,
            asg.bombero_id,
        ),
    )
    await modificar(
        tx,
        "UPDATE asignacion SET reinicio_sugerido_servicio = NULL, reinicio_sugerido_nombre = NULL, "
        "conflicto_servicio = NULL, conflicto_nombre = NULL WHERE id = ?",
        (asg.id,),
    )
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.NODO_CARACTERIZADO,
        detalle={
            "dispositivo_id": dispositivo_id,
            "bombero_id": asg.bombero_id,
            "numero_servicio": numero_servicio,
            "compania_id": cia_final,
            "rango": rango_final,
            "clave_radial": clave_final,
            "origen": origen,
        },
    )
    return asg.bombero_id, asg.id


async def agregar_nominal(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int,
    ts: datetime,
    perfil: str,
    numero_servicio: int | None = None,
    nombre: str | None = None,
    compania_id: int | None = None,
    rango: str | None = None,
    clave_radial: str | None = None,
    especialidades: Sequence[str] | None = None,
    cuadrilla_id: int | None = None,
) -> tuple[int, int]:
    """Incorpora un bombero nominal SIN wearable (`dispositivo_id = NULL`) al incidente (D93).

    Opcionalmente lo suma directo a `cuadrilla_id`. Si el voluntario ya está activo en el
    incidente (por `numero_servicio`), reutiliza su `bombero_id` y lo suma a la cuadrilla si se indicó.
    """
    exigir_tx(tx)
    if numero_servicio is None and not (nombre and nombre.strip()):
        raise ErrorDatos("indica numero_servicio o nombre para incorporar personal sin equipo")

    nombre_final = nombre.strip() if nombre and nombre.strip() else None
    cia_final = compania_id
    rango_final = rango.strip() if rango and rango.strip() else None
    clave_final = clave_radial.strip() if clave_radial and clave_radial.strip() else None
    esps_final: list[str] = list(especialidades) if especialidades is not None else []

    if numero_servicio is not None:
        if numero_servicio <= 0:
            raise ErrorDatos("numero_servicio debe ser mayor que 0")
        # Verificar si ya existe una asignación abierta con ese numero_servicio en este incidente.
        existente = await uno(
            tx,
            "SELECT a.id AS asg_id, a.bombero_id FROM asignacion a "
            "JOIN bombero b ON b.id = a.bombero_id "
            "WHERE a.incidente_id = ? AND a.hasta IS NULL AND b.numero_servicio = ? LIMIT 1",
            (incidente_id, numero_servicio),
        )
        if existente is not None:
            bid = int(existente["bombero_id"])
            aid = int(existente["asg_id"])
            if cuadrilla_id is not None:
                await cuadrillas.agregar_miembro(tx, cuadrilla_id, bid, ts=ts, perfil=perfil)
            return bid, aid

        vol = await obtener_voluntario(tx, numero_servicio)
        if vol is not None:
            nombre_final = nombre_final or vol.nombre
            cia_final = compania_id if compania_id is not None else vol.compania_id
            rango_final = rango_final or vol.rango
            clave_final = clave_final or vol.clave_radial
            if especialidades is None:
                esps_final = list(vol.especialidades)
        else:
            nombre_final = nombre_final or f"Voluntario #{numero_servicio}"
            rango_final = rango_final or "Voluntario"

    assert nombre_final is not None
    bombero_id = await insertar(
        tx,
        "INSERT INTO bombero (nombre, rol, activo, caracterizado, numero_servicio, compania_id, rango, clave_radial, especialidades, origen_caracterizacion) "
        "VALUES (?, NULL, 1, 1, ?, ?, ?, ?, ?, 'manual')",
        (
            nombre_final,
            numero_servicio,
            cia_final,
            rango_final,
            clave_final,
            json.dumps(esps_final, ensure_ascii=False),
        ),
    )
    asg_id = await incidentes.asignar(
        tx,
        incidente_id=incidente_id,
        bombero_id=bombero_id,
        dispositivo_id=None,
        ts=ts,
        perfil=perfil,
    )
    if cuadrilla_id is not None:
        await cuadrillas.agregar_miembro(tx, cuadrilla_id, bombero_id, ts=ts, perfil=perfil)
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.NOMINAL_AGREGADO,
        detalle={
            "bombero_id": bombero_id,
            "asignacion_id": asg_id,
            "numero_servicio": numero_servicio,
            "cuadrilla_id": cuadrilla_id,
        },
    )
    return bombero_id, asg_id


async def promover_nominal(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int,
    bombero_id: int,
    dispositivo_id: str,
    ts: datetime,
    perfil: str,
) -> int:
    """Enlaza un wearable real a un bombero nominal sin perder cuadrilla, T_zona ni llegada SCI 211 (D93)."""
    exigir_tx(tx)
    fila_disp = await uno(tx, "SELECT tipo FROM dispositivo WHERE id = ?", (dispositivo_id,))
    if fila_disp is None:
        raise ErrorDatos(f"equipo desconocido: {dispositivo_id!r}")
    if fila_disp["tipo"] != TipoDispositivo.WEARABLE:
        raise ErrorDatos(f"{dispositivo_id} es un {fila_disp['tipo']}: solo se enlazan wearables a un bombero")
    if await incidentes.asignacion_abierta(tx, incidente_id, dispositivo_id) is not None:
        raise ErrorDatos(f"{dispositivo_id} ya está enlazado con otro bombero: desenlázalo antes")

    asg_actual = await uno(
        tx,
        "SELECT * FROM asignacion WHERE incidente_id = ? AND bombero_id = ? AND hasta IS NULL",
        (incidente_id, bombero_id),
    )
    if asg_actual is None:
        raise ErrorDatos(f"el bombero {bombero_id} no tiene asignación activa en el incidente")
    if asg_actual["dispositivo_id"] is not None:
        raise ErrorDatos(f"el bombero {bombero_id} ya tiene el equipo {asg_actual['dispositivo_id']}: usa cambiar_equipo")

    t = tiempo.a_texto(ts)
    await modificar(tx, "UPDATE asignacion SET hasta = ? WHERE id = ?", (t, asg_actual["id"]))
    nueva_id = await insertar(
        tx,
        "INSERT INTO asignacion (incidente_id, bombero_id, dispositivo_id, desde) VALUES (?, ?, ?, ?)",
        (incidente_id, bombero_id, dispositivo_id, t),
    )
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.NOMINAL_PROMOVIDO,
        detalle={
            "bombero_id": bombero_id,
            "dispositivo_id": dispositivo_id,
            "asignacion_anterior": asg_actual["id"],
            "asignacion_nueva": nueva_id,
        },
    )
    return nueva_id


async def registrar_sugerencia_reinicio(
    tx: aiosqlite.Connection, asignacion_id: int, *, numero_servicio: int | None, nombre: str
) -> None:
    exigir_tx(tx)
    await modificar(
        tx,
        "UPDATE asignacion SET reinicio_sugerido_servicio = ?, reinicio_sugerido_nombre = ? WHERE id = ?",
        (numero_servicio or 0, nombre, asignacion_id),
    )


async def registrar_conflicto_servicio(
    tx: aiosqlite.Connection, asignacion_id: int, *, numero_servicio: int, nombre: str
) -> None:
    exigir_tx(tx)
    await modificar(
        tx,
        "UPDATE asignacion SET conflicto_servicio = ?, conflicto_nombre = ? WHERE id = ?",
        (numero_servicio, nombre, asignacion_id),
    )


async def resolver_reinicio(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int,
    dispositivo_id: str,
    accion: str,
    ts: datetime,
    perfil: str,
) -> None:
    """Resuelve una sugerencia de reinicio (`restaurar` | `ignorar`)."""
    exigir_tx(tx)
    if accion not in ("restaurar", "ignorar"):
        raise ErrorDatos(f"acción inválida para reinicio: {accion!r}")
    asg = await incidentes.asignacion_abierta(tx, incidente_id, dispositivo_id)
    if asg is None:
        raise ErrorDatos(f"el equipo {dispositivo_id} no tiene asignación activa")
    if accion == "restaurar":
        await modificar(
            tx,
            "UPDATE bombero SET origen_caracterizacion = 'manual' WHERE id = ?",
            (asg.bombero_id,),
        )
    await modificar(
        tx,
        "UPDATE asignacion SET reinicio_sugerido_servicio = NULL, reinicio_sugerido_nombre = NULL WHERE id = ?",
        (asg.id,),
    )
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.REINICIO_RESUELTO,
        detalle={"dispositivo_id": dispositivo_id, "accion": accion},
    )


async def resolver_conflicto(
    tx: aiosqlite.Connection,
    *,
    incidente_id: int,
    dispositivo_id: str,
    accion: str,
    ts: datetime,
    perfil: str,
) -> None:
    """Resuelve un conflicto telemetría vs. manual (`mantener_manual` | `usar_telemetria`)."""
    exigir_tx(tx)
    if accion not in ("mantener_manual", "usar_telemetria"):
        raise ErrorDatos(f"acción inválida para conflicto: {accion!r}")
    asg = await incidentes.asignacion_abierta(tx, incidente_id, dispositivo_id)
    if asg is None:
        raise ErrorDatos(f"el equipo {dispositivo_id} no tiene asignación activa")
    if accion == "usar_telemetria":
        if asg.conflicto_servicio is None:
            raise ErrorDatos(f"el equipo {dispositivo_id} no tiene un conflicto de telemetría pendiente")
        await caracterizar_nodo(
            tx,
            incidente_id=incidente_id,
            dispositivo_id=dispositivo_id,
            ts=ts,
            perfil=perfil,
            origen="telemetria",
            numero_servicio=asg.conflicto_servicio,
        )
    else:
        await modificar(
            tx,
            "UPDATE asignacion SET conflicto_servicio = NULL, conflicto_nombre = NULL WHERE id = ?",
            (asg.id,),
        )
    await bitacora.registrar(
        tx,
        incidente_id=incidente_id,
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.CONFLICTO_RESUELTO,
        detalle={"dispositivo_id": dispositivo_id, "accion": accion},
    )
