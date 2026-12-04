"""Padrón offline del Cuerpo de Bomberos de Peñaflor (CBP), compañías, rangos y caracterización.

* 6 compañías configurables en la tabla `companias` con sus colores oficiales y rangos X10+.
* Tabla `voluntarios` sincronizada desde `config/padron_cbp.csv` (upsert no destructivo, sin datos médicos).
* Precedencia de oficiales con voz de mando en incidente (Mapa Principal):
  1º Capitán (`4X`) → 2º Teniente 1º (`X01`) → 3º Teniente 2º (`X02`) → 4º Teniente 3º (`X03`).
* Caracterización manual o automática (telemetría), recuperación ante reinicios y resolución de conflictos.
"""

from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

import aiosqlite

from . import bitacora, incidentes, tiempo
from ._comun import exigir_tx, insertar, modificar, texto_no_vacio, todos, uno
from .conexion import ErrorDatos
from .modelos import Asignacion, Bombero, Compania, TipoBitacora, Voluntario, desde_fila

_RE_NUMERO = re.compile(r"(\d+)")

# Especialidades estándar del CBP (sin tag ERA).
ESPECIALIDADES_CBP: tuple[str, ...] = (
    "GTO Forestal",
    "Op. Rescate",
    "Op. Trauma",
    "Investigador de Incendios",
)


def _normalizar_texto(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto.strip().lower())
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def info_mando(rango: str | None, compania_id: int | None) -> tuple[int, str | None]:
    """Devuelve `(orden_mando, codigo_oficial)` según precedencia en incidente CBP Peñaflor.

    * 1º Capitán → `4X` (ej. `43` para 3ª Cía)
    * 2º Teniente 1º → `X01` (ej. `301` para 3ª Cía)
    * 3º Teniente 2º → `X02` (ej. `302`)
    * 4º Teniente 3º → `X03` (ej. `303`)
    * Resto de cargos (Director, Ayudante, Secretario, Tesorero, Maquinista, Intendente, Voluntario): `(99, None)`.
    """
    if not rango:
        return 99, None
    r = _normalizar_texto(rango)
    if r == "capitan":
        return 1, (f"4{compania_id}" if compania_id is not None else None)
    if "teniente" in r or r.startswith("tte"):
        if "1" in r:
            return 2, (f"{compania_id}01" if compania_id is not None else None)
        if "2" in r:
            return 3, (f"{compania_id}02" if compania_id is not None else None)
        if "3" in r:
            return 4, (f"{compania_id}03" if compania_id is not None else None)
    return 99, None


def inferir_compania_id(dispositivo_id: str | None, lista_companias: Sequence[Compania]) -> int | None:
    """Infiere la compañía desde la etiqueta del wearable (ej. `314`, `LB-314` → 3ª Cía)."""
    if not dispositivo_id:
        return None
    # Busca el último bloque numérico (para soportar tanto "314" como "LB-314" o "C3-314").
    coincidencias = _RE_NUMERO.findall(dispositivo_id)
    if not coincidencias:
        return None
    numero = int(coincidencias[-1])
    for c in lista_companias:
        if c.rango_inicio <= numero <= c.rango_fin:
            return c.id
    return None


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
    """Búsqueda instantánea en el padrón offline por número de servicio o nombre."""
    consulta = q.strip()
    if not consulta:
        filas = await todos(
            c,
            "SELECT * FROM voluntarios WHERE activo = 1 ORDER BY compania_id, numero_servicio LIMIT ?",
            (limite,),
        )
        return [desde_fila(Voluntario, f) for f in filas]
    if consulta.isdigit():
        filas = await todos(
            c,
            "SELECT * FROM voluntarios WHERE activo = 1 "
            "AND (numero_servicio = ? OR CAST(numero_servicio AS TEXT) LIKE ?) "
            "ORDER BY (numero_servicio = ?) DESC, numero_servicio LIMIT ?",
            (int(consulta), f"{consulta}%", int(consulta), limite),
        )
        return [desde_fila(Voluntario, f) for f in filas]
    like = f"%{consulta}%"
    filas = await todos(
        c,
        "SELECT * FROM voluntarios WHERE activo = 1 "
        "AND (lower(nombre) LIKE lower(?) OR lower(rango) LIKE lower(?) OR lower(especialidades) LIKE lower(?)) "
        "ORDER BY compania_id, numero_servicio LIMIT ?",
        (like, like, like, limite),
    )
    return [desde_fila(Voluntario, f) for f in filas]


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
    """Importa/actualiza voluntarios desde texto CSV (upsert no destructivo). Devuelve cantidad procesada."""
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
            cia = int((fila.get("compania_id") or "").strip())
        except ValueError:
            raise ErrorDatos(f"fila {n_fila}: numero_servicio y compania_id deben ser enteros") from None
        if num <= 0:
            raise ErrorDatos(f"fila {n_fila}: numero_servicio debe ser mayor que 0")
        nombre = texto_no_vacio(fila.get("nombre") or "", f"nombre (fila {n_fila})")
        rango = texto_no_vacio(fila.get("rango") or "Voluntario", f"rango (fila {n_fila})")
        esps = _parsear_especialidades(fila.get("especialidades") or "")
        await modificar(
            tx,
            "INSERT INTO voluntarios (numero_servicio, nombre, compania_id, rango, especialidades, activo) "
            "VALUES (?, ?, ?, ?, ?, 1) "
            "ON CONFLICT(numero_servicio) DO UPDATE SET "
            "nombre = excluded.nombre, "
            "compania_id = excluded.compania_id, "
            "rango = excluded.rango, "
            "especialidades = excluded.especialidades, "
            "activo = 1",
            (num, nombre, cia, rango, json.dumps(esps, ensure_ascii=False)),
        )
        total += 1
    return total


async def sincronizar_csv(tx: aiosqlite.Connection, ruta: Path) -> int:
    """Sincroniza `config/padron_cbp.csv` → tabla `voluntarios` si el archivo existe."""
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
    """Asegura que un wearable conocido tenga un registro operativo (asignación abierta) en el incidente.

    * Si ya tiene asignación abierta, la devuelve.
    * Si ya tuvo una asignación cerrada en este incidente (desenlazado explícitamente por el CI) y
      `forzar=False`, no lo re-incorpora automáticamente.
    * Si nunca tuvo asignación en este incidente (o `forzar=True`), crea un `bombero` con
      `caracterizado = 0`, `nombre = f"Nodo {dispositivo_id}"` y `compania_id` inferida.
    """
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
    especialidades: Sequence[str] | None = None,
) -> tuple[int, int]:
    """Caracteriza un wearable (creando su registro operativo si aún no existía).

    Nunca exige `cuadrilla_id`. Acepta `numero_servicio` (resuelve contra el padrón offline, o
    guarda `Voluntario #<N>` si no está en padrón) o `nombre` libre.
    Devuelve `(bombero_id, asignacion_id)`.
    """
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
    esps_final: list[str] = list(especialidades) if especialidades is not None else []

    if numero_servicio is not None:
        if numero_servicio <= 0:
            raise ErrorDatos("numero_servicio debe ser mayor que 0")
        vol = await obtener_voluntario(tx, numero_servicio)
        if vol is not None:
            nombre_final = nombre_final or vol.nombre
            cia_final = compania_id if compania_id is not None else vol.compania_id
            rango_final = rango_final or vol.rango
            if especialidades is None:
                esps_final = list(vol.especialidades)
        else:
            nombre_final = nombre_final or f"Voluntario #{numero_servicio}"
            rango_final = rango_final or "Voluntario"

    assert nombre_final is not None
    await modificar(
        tx,
        "UPDATE bombero SET nombre = ?, caracterizado = 1, numero_servicio = ?, compania_id = ?, "
        "rango = ?, especialidades = ?, origen_caracterizacion = ? WHERE id = ?",
        (
            nombre_final,
            numero_servicio,
            cia_final,
            rango_final,
            json.dumps(esps_final, ensure_ascii=False),
            origen,
            asg.bombero_id,
        ),
    )
    # Limpiar sugerencias de reinicio o conflicto tras caracterizar explícitamente.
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
            "nombre": nombre_final,
            "compania_id": cia_final,
            "rango": rango_final,
            "origen": origen,
        },
    )
    return asg.bombero_id, asg.id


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
        # Reafirma la asignación previa como manual para que la telemetría en 0 no vuelva a sugerir.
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
