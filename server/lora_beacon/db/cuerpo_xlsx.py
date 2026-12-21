"""Ingesta, validación (dry-run), aplicación y plantilla .xlsx para cualquier Cuerpo de Bomberos (D92).

Formato tipo multi-pestaña:
1. `Cuerpo`: nombre, sigla, comuna, region, color_institucional (opcional), zona_utm (18S|19S|auto).
2. `Companias`: numero (1..N o código de Brigada ej. B1), nombre, nombre_corto, color_hex,
   rango_wearable_inicio (opcional, 1..9999), rango_wearable_fin (opcional, 1..9999).
3. `Oficialidad`: cargo, ambito (comandancia|compania), tipo (operativo|administrativo),
   orden_mando, patron_clave_radial (ej. K1, 4{cia}, {cia}01).
4. `Especialidades`: nombre, abreviatura, mostrar_en_filtro (opcional: Sí/No o 1/0).
5. `Padron`: numero_servicio (uint32 > 0), nombre, compania, cargo, clave_radial (override o
   explícito; obligatorio para todo oficial operativo), especialidades (separadas por `;`).
"""

from __future__ import annotations

import io
import json
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import aiosqlite
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from . import bitacora
from ._comun import exigir_tx, insertar, modificar, todos, uno
from .conexion import ErrorDatos
from .modelos import TipoBitacora

_RE_HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
_MAX_UINT32 = 4_294_967_295

# Plantilla base chilena de Oficialidad (pre-llenada y 100 % editable).
PLANTILLA_OFICIALIDAD_BASE: tuple[tuple[str, str, str, int, str | None], ...] = (
    ("1º Comandante", "comandancia", "operativo", 1, "K1"),
    ("2º Comandante", "comandancia", "operativo", 2, "K2"),
    ("3º Comandante", "comandancia", "operativo", 3, "K3"),
    ("4º Comandante", "comandancia", "operativo", 4, "K4"),
    ("Ayudante General", "comandancia", "operativo", 5, "AG"),
    ("Inspector", "comandancia", "operativo", 6, "INSP"),
    ("Capitán", "compania", "operativo", 10, "4{cia}"),
    ("Teniente 1º", "compania", "operativo", 11, "{cia}01"),
    ("Teniente 2º", "compania", "operativo", 12, "{cia}02"),
    ("Teniente 3º", "compania", "operativo", 13, "{cia}03"),
    ("Teniente 4º", "compania", "operativo", 14, "{cia}04"),
    ("Ayudante", "compania", "operativo", 15, "{cia}05"),
    ("Director", "compania", "administrativo", 90, None),
    ("Secretario", "compania", "administrativo", 91, None),
    ("Tesorero", "compania", "administrativo", 92, None),
    ("Intendente", "compania", "administrativo", 93, None),
    ("Maquinista", "compania", "administrativo", 95, None),
    ("Voluntario", "compania", "administrativo", 99, None),
)


def normalizar_clave(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto.strip().lower())
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def resolver_patron_clave(patron: str | None, compania_codigo: str | None) -> str | None:
    """Resuelve un patrón de clave radial como `K1`, `4{cia}`, `{cia}01`."""
    if not patron or not patron.strip():
        return None
    p = patron.strip()
    if "{cia}" in p:
        if not compania_codigo:
            return None
        return p.replace("{cia}", str(compania_codigo).strip())
    return p


@dataclass(frozen=True)
class ErrorFila:
    hoja: str
    fila: int
    campo: str
    mensaje: str

    def a_dict(self) -> dict[str, Any]:
        return {"hoja": self.hoja, "fila": self.fila, "campo": self.campo, "mensaje": self.mensaje}


@dataclass(frozen=True)
class CuerpoData:
    nombre: str
    sigla: str
    comuna: str | None
    region: str | None
    color_institucional: str | None
    zona_utm: str


@dataclass(frozen=True)
class CompaniaData:
    codigo: str
    nombre: str
    nombre_corto: str
    color_hex: str
    rango_inicio: int
    rango_fin: int


@dataclass(frozen=True)
class OficialidadData:
    cargo: str
    ambito: str
    tipo: str
    orden_mando: int
    patron_clave_radial: str | None


@dataclass(frozen=True)
class EspecialidadData:
    nombre: str
    abreviatura: str
    mostrar_en_filtro: bool


@dataclass(frozen=True)
class VoluntarioData:
    numero_servicio: int
    nombre: str
    compania_codigo: str | None
    cargo: str
    clave_radial: str | None
    especialidades: tuple[str, ...]


@dataclass
class ResultadoAnalisis:
    valido: bool
    errores: list[ErrorFila] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)
    cuerpo: CuerpoData | None = None
    companias: list[CompaniaData] = field(default_factory=list)
    oficialidad: list[OficialidadData] = field(default_factory=list)
    especialidades: list[EspecialidadData] = field(default_factory=list)
    padron: list[VoluntarioData] = field(default_factory=list)
    resumen: dict[str, Any] = field(default_factory=dict)

    def a_dict(self) -> dict[str, Any]:
        return {
            "valido": self.valido,
            "errores": [e.a_dict() for e in self.errores],
            "advertencias": list(self.advertencias),
            "cuerpo": (
                None
                if self.cuerpo is None
                else {
                    "nombre": self.cuerpo.nombre,
                    "sigla": self.cuerpo.sigla,
                    "comuna": self.cuerpo.comuna,
                    "region": self.cuerpo.region,
                    "color_institucional": self.cuerpo.color_institucional,
                    "zona_utm": self.cuerpo.zona_utm,
                }
            ),
            "resumen": self.resumen,
        }


def _celda_texto(valor: Any) -> str:
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return "1" if valor else "0"
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor).strip()


def _celda_bool(valor: Any, defecto: bool = True) -> bool:
    txt = normalizar_clave(_celda_texto(valor))
    if not txt:
        return defecto
    if txt in ("1", "si", "true", "verdadero", "x", "yes"):
        return True
    if txt in ("0", "no", "false", "falso"):
        return False
    return defecto


def _celda_entero(valor: Any) -> int | None:
    txt = _celda_texto(valor)
    if not txt:
        return None
    try:
        return int(txt)
    except ValueError:
        return None


def _buscar_hoja(wb: Any, *alias: str) -> Any | None:
    objetivos = {normalizar_clave(a) for a in alias}
    for nombre in wb.sheetnames:
        if normalizar_clave(nombre) in objetivos:
            return wb[nombre]
    return None


def _filas_diccionario(hoja: Any) -> tuple[list[str], list[tuple[int, dict[str, Any]]]]:
    filas_iter = list(hoja.iter_rows(values_only=True))
    if not filas_iter:
        return [], []
    encabezados = [normalizar_clave(_celda_texto(c)) for c in filas_iter[0]]
    resultado: list[tuple[int, dict[str, Any]]] = []
    for idx, fila in enumerate(filas_iter[1:], start=2):
        if all(c is None or str(c).strip() == "" for c in fila):
            continue
        d = {encabezados[i]: fila[i] if i < len(fila) else None for i in range(len(encabezados)) if encabezados[i]}
        resultado.append((idx, d))
    return encabezados, resultado


async def analizar_xlsx(contenido: bytes, conn: aiosqlite.Connection | None = None) -> ResultadoAnalisis:
    """Analiza y valida un archivo `.xlsx` multi-pestaña sin modificar la BD (dry-run)."""
    errores: list[ErrorFila] = []
    advertencias: list[str] = []

    try:
        wb = load_workbook(io.BytesIO(contenido), data_only=True)
    except Exception as e:
        return ResultadoAnalisis(
            valido=False,
            errores=[ErrorFila("Archivo", 0, "xlsx", f"No se pudo abrir el archivo Excel (.xlsx): {e}")],
        )

    # 1. Hoja Cuerpo (obligatoria)
    cuerpo_data: CuerpoData | None = None
    h_cuerpo = _buscar_hoja(wb, "Cuerpo")
    if h_cuerpo is None:
        errores.append(ErrorFila("Cuerpo", 1, "hoja", "Falta la pestaña obligatoria 'Cuerpo'."))
    else:
        _, filas_c = _filas_diccionario(h_cuerpo)
        if not filas_c:
            errores.append(ErrorFila("Cuerpo", 2, "nombre", "La pestaña 'Cuerpo' no tiene filas de datos."))
        else:
            if len(filas_c) > 1:
                advertencias.append("La pestaña 'Cuerpo' tiene más de una fila; solo se usará la primera (1 Cuerpo por instalación).")
            n_f, row = filas_c[0]
            nombre = _celda_texto(row.get("nombre"))
            sigla = _celda_texto(row.get("sigla"))
            comuna = _celda_texto(row.get("comuna")) or None
            region = _celda_texto(row.get("region")) or None
            color = _celda_texto(row.get("color_institucional")) or None
            zona_raw = _celda_texto(row.get("zona_utm")) or "auto"
            zona = zona_raw.upper() if zona_raw.lower() != "auto" else "auto"

            if not nombre:
                errores.append(ErrorFila("Cuerpo", n_f, "nombre", "El nombre del Cuerpo es obligatorio."))
            if not sigla:
                errores.append(ErrorFila("Cuerpo", n_f, "sigla", "La sigla del Cuerpo es obligatoria (ej. CBP, CBS)."))
            if color and not _RE_HEX.match(color):
                errores.append(ErrorFila("Cuerpo", n_f, "color_institucional", f"Color hexadecimal inválido: {color!r} (usa #RRGGBB)."))
            if zona not in ("18S", "19S", "auto"):
                errores.append(ErrorFila("Cuerpo", n_f, "zona_utm", f"zona_utm inválida: {zona_raw!r} (usa 18S, 19S o auto)."))

            if nombre and sigla and (not color or _RE_HEX.match(color)) and zona in ("18S", "19S", "auto"):
                cuerpo_data = CuerpoData(
                    nombre=nombre,
                    sigla=sigla,
                    comuna=comuna,
                    region=region,
                    color_institucional=color,
                    zona_utm=zona,
                )

    # 2. Hoja Companias (obligatoria)
    companias_data: list[CompaniaData] = []
    codigos_cia: dict[str, CompaniaData] = {}
    rangos_usados: list[tuple[int, int, str, int]] = []
    h_cias = _buscar_hoja(wb, "Companias", "Compañías", "Compañias")
    if h_cias is None:
        errores.append(ErrorFila("Companias", 1, "hoja", "Falta la pestaña obligatoria 'Companias'."))
    else:
        _, filas_cia = _filas_diccionario(h_cias)
        if not filas_cia:
            errores.append(ErrorFila("Companias", 2, "numero", "La pestaña 'Companias' debe tener al menos una compañía o brigada."))
        for n_f, row in filas_cia:
            codigo = _celda_texto(row.get("numero") if "numero" in row else row.get("codigo"))
            nombre = _celda_texto(row.get("nombre"))
            nombre_corto = _celda_texto(row.get("nombre_corto")) or (f"{codigo}ª Cía" if codigo.isdigit() else codigo)
            color_hex = _celda_texto(row.get("color_hex")) or "#1B3A6B"
            ri_raw = _celda_texto(row.get("rango_wearable_inicio") if "rango_wearable_inicio" in row else row.get("rango_inicio"))
            rf_raw = _celda_texto(row.get("rango_wearable_fin") if "rango_wearable_fin" in row else row.get("rango_fin"))

            if not codigo:
                errores.append(ErrorFila("Companias", n_f, "numero", "Falta el número o código de compañía/brigada (ej. 1, 10, B1)."))
                continue
            clave_cod = normalizar_clave(codigo)
            if clave_cod in codigos_cia:
                errores.append(ErrorFila("Companias", n_f, "numero", f"Código de compañía duplicado: {codigo!r}."))
                continue
            if not nombre:
                errores.append(ErrorFila("Companias", n_f, "nombre", f"Falta el nombre de la compañía {codigo!r}."))
                continue
            if not _RE_HEX.match(color_hex):
                errores.append(ErrorFila("Companias", n_f, "color_hex", f"Color hexadecimal inválido: {color_hex!r} (usa #RRGGBB)."))
                continue

            ri, rf = 0, 0
            if ri_raw or rf_raw:
                ri_val = _celda_entero(ri_raw)
                rf_val = _celda_entero(rf_raw)
                if ri_val is None or rf_val is None:
                    errores.append(ErrorFila("Companias", n_f, "rango_wearable_inicio", "Si especificas rango de wearables, inicio y fin deben ser enteros."))
                    continue
                if not (1 <= ri_val <= 9999 and 1 <= rf_val <= 9999 and ri_val <= rf_val):
                    errores.append(ErrorFila("Companias", n_f, "rango_wearable_inicio", "El rango de wearables debe estar entre 1 y 9999 (hasta 4 dígitos) con inicio ≤ fin."))
                    continue
                solapado = next((r for r in rangos_usados if not (rf_val < r[0] or ri_val > r[1])), None)
                if solapado is not None:
                    errores.append(
                        ErrorFila(
                            "Companias",
                            n_f,
                            "rango_wearable_inicio",
                            f"El rango {ri_val}–{rf_val} se solapa con la compañía {solapado[2]!r} ({solapado[0]}–{solapado[1]}, fila {solapado[3]}).",
                        )
                    )
                    continue
                ri, rf = ri_val, rf_val
                rangos_usados.append((ri, rf, codigo, n_f))

            item = CompaniaData(
                codigo=codigo,
                nombre=nombre,
                nombre_corto=nombre_corto,
                color_hex=color_hex,
                rango_inicio=ri,
                rango_fin=rf,
            )
            companias_data.append(item)
            codigos_cia[clave_cod] = item

    # 3. Hoja Oficialidad (opcional: si no viene, se usa la plantilla base chilena)
    oficialidad_data: list[OficialidadData] = []
    of_por_cargo: dict[str, OficialidadData] = {}
    h_of = _buscar_hoja(wb, "Oficialidad")
    if h_of is None:
        advertencias.append("Pestaña 'Oficialidad' omitida: se usará la plantilla base chilena.")
        for cargo, ambito, tipo, orden, patron in PLANTILLA_OFICIALIDAD_BASE:
            od = OficialidadData(cargo, ambito, tipo, orden, patron)
            oficialidad_data.append(od)
            of_por_cargo[normalizar_clave(cargo)] = od
    else:
        _, filas_of = _filas_diccionario(h_of)
        if not filas_of:
            errores.append(ErrorFila("Oficialidad", 2, "cargo", "La pestaña 'Oficialidad' está vacía."))
        for n_f, row in filas_of:
            cargo = _celda_texto(row.get("cargo"))
            ambito = normalizar_clave(_celda_texto(row.get("ambito")) or "compania")
            tipo = normalizar_clave(_celda_texto(row.get("tipo")) or "administrativo")
            orden = _celda_entero(row.get("orden_mando"))
            patron = _celda_texto(row.get("patron_clave_radial")) or None

            if not cargo:
                errores.append(ErrorFila("Oficialidad", n_f, "cargo", "El nombre del cargo es obligatorio."))
                continue
            clave_cargo = normalizar_clave(cargo)
            if clave_cargo in of_por_cargo:
                errores.append(ErrorFila("Oficialidad", n_f, "cargo", f"Cargo duplicado en Oficialidad: {cargo!r}."))
                continue
            if ambito not in ("comandancia", "compania"):
                errores.append(ErrorFila("Oficialidad", n_f, "ambito", f"Ámbito inválido: {ambito!r} (usa 'comandancia' o 'compania')."))
                continue
            if tipo not in ("operativo", "administrativo"):
                errores.append(ErrorFila("Oficialidad", n_f, "tipo", f"Tipo inválido: {tipo!r} (usa 'operativo' o 'administrativo')."))
                continue
            orden_final = 99 if orden is None else orden
            od = OficialidadData(cargo, ambito, tipo, orden_final, patron)
            oficialidad_data.append(od)
            of_por_cargo[clave_cargo] = od

    # 4. Hoja Especialidades (catálogo maestro)
    especialidades_data: list[EspecialidadData] = []
    esp_por_clave: dict[str, EspecialidadData] = {}
    h_esp = _buscar_hoja(wb, "Especialidades")
    if h_esp is not None:
        _, filas_esp = _filas_diccionario(h_esp)
        for n_f, row in filas_esp:
            nombre = _celda_texto(row.get("nombre"))
            abrev = _celda_texto(row.get("abreviatura")) or (nombre[:8] if nombre else "")
            mostrar = _celda_bool(row.get("mostrar_en_filtro"), defecto=True)
            if not nombre:
                errores.append(ErrorFila("Especialidades", n_f, "nombre", "El nombre de la especialidad es obligatorio."))
                continue
            clave_e = normalizar_clave(nombre)
            if clave_e in esp_por_clave:
                errores.append(ErrorFila("Especialidades", n_f, "nombre", f"Especialidad duplicada: {nombre!r}."))
                continue
            ed = EspecialidadData(nombre=nombre, abreviatura=abrev, mostrar_en_filtro=mostrar)
            especialidades_data.append(ed)
            esp_por_clave[clave_e] = ed

    # 5. Hoja Padron (obligatoria)
    padron_data: list[VoluntarioData] = []
    servicios_vistos: set[int] = set()
    h_pad = _buscar_hoja(wb, "Padron", "Padrón")
    if h_pad is None:
        errores.append(ErrorFila("Padron", 1, "hoja", "Falta la pestaña obligatoria 'Padron'."))
    else:
        _, filas_pad = _filas_diccionario(h_pad)
        for n_f, row in filas_pad:
            num = _celda_entero(row.get("numero_servicio"))
            nombre = _celda_texto(row.get("nombre"))
            cia_raw = _celda_texto(row.get("compania") if "compania" in row else row.get("compania_id"))
            cargo_raw = _celda_texto(row.get("cargo") if "cargo" in row else row.get("rango")) or "Voluntario"
            clave_override = _celda_texto(row.get("clave_radial")) or None
            esps_raw = _celda_texto(row.get("especialidades"))

            if num is None or num <= 0 or num > _MAX_UINT32:
                errores.append(
                    ErrorFila("Padron", n_f, "numero_servicio", "numero_servicio debe ser un entero positivo (1 a 4294967295).")
                )
                continue
            if num in servicios_vistos:
                errores.append(ErrorFila("Padron", n_f, "numero_servicio", f"numero_servicio duplicado en el Padrón: {num}."))
                continue
            if not nombre:
                errores.append(ErrorFila("Padron", n_f, "nombre", f"Falta el nombre del voluntario Nº {num}."))
                continue

            of_def = of_por_cargo.get(normalizar_clave(cargo_raw))
            if of_def is None:
                errores.append(
                    ErrorFila("Padron", n_f, "cargo", f"Cargo {cargo_raw!r} no existe en la pestaña 'Oficialidad'.")
                )
                continue

            cia_codigo: str | None = None
            if cia_raw:
                cia_obj = codigos_cia.get(normalizar_clave(cia_raw))
                if cia_obj is None:
                    errores.append(
                        ErrorFila("Padron", n_f, "compania", f"Compañía {cia_raw!r} no existe en la pestaña 'Companias'.")
                    )
                    continue
                cia_codigo = cia_obj.codigo
            elif of_def.ambito != "comandancia":
                errores.append(
                    ErrorFila("Padron", n_f, "compania", f"El cargo {of_def.cargo!r} requiere indicar una compañía.")
                )
                continue

            # Validación obligatoria de clave radial para todo oficial operativo (D92).
            clave_final = clave_override or resolver_patron_clave(of_def.patron_clave_radial, cia_codigo)
            if of_def.tipo == "operativo" and not clave_final:
                errores.append(
                    ErrorFila(
                        "Padron",
                        n_f,
                        "clave_radial",
                        f"El oficial operativo {nombre!r} ({of_def.cargo}) requiere clave_radial explícita o patrón válido en Oficialidad.",
                    )
                )
                continue

            # Validación estricta de especialidades contra catálogo maestro (D92).
            esps_validadas: list[str] = []
            error_esp = False
            if esps_raw:
                sep = ";" if ";" in esps_raw else "|"
                for parte in (p.strip() for p in esps_raw.split(sep) if p.strip()):
                    ed = esp_por_clave.get(normalizar_clave(parte))
                    if ed is None:
                        errores.append(
                            ErrorFila(
                                "Padron",
                                n_f,
                                "especialidades",
                                f"Especialidad {parte!r} no está definida en la pestaña 'Especialidades'.",
                            )
                        )
                        error_esp = True
                    elif ed.nombre not in esps_validadas:
                        esps_validadas.append(ed.nombre)
            if error_esp:
                continue

            servicios_vistos.add(num)
            padron_data.append(
                VoluntarioData(
                    numero_servicio=num,
                    nombre=nombre,
                    compania_codigo=cia_codigo,
                    cargo=of_def.cargo,
                    clave_radial=clave_final,
                    especialidades=tuple(esps_validadas),
                )
            )

    # Calcular diff contra BD actual para vista previa (dry-run).
    nuevos = len(padron_data)
    actualizados = 0
    bajas_logicas = 0
    if conn is not None:
        existentes_filas = await todos(conn, "SELECT numero_servicio, activo FROM voluntarios")
        activos_actuales = {int(f["numero_servicio"]) for f in existentes_filas if f["activo"] == 1}
        todos_actuales = {int(f["numero_servicio"]) for f in existentes_filas}
        nuevos = len(servicios_vistos - todos_actuales)
        actualizados = len(servicios_vistos & todos_actuales)
        bajas_logicas = len(activos_actuales - servicios_vistos)

    valido = len(errores) == 0 and cuerpo_data is not None
    resumen = {
        "companias": len(companias_data),
        "oficialidad": len(oficialidad_data),
        "especialidades": len(especialidades_data),
        "padron_total": len(padron_data),
        "padron_nuevos": nuevos,
        "padron_actualizados": actualizados,
        "padron_bajas_logicas": bajas_logicas,
    }
    return ResultadoAnalisis(
        valido=valido,
        errores=errores,
        advertencias=advertencias,
        cuerpo=cuerpo_data,
        companias=companias_data,
        oficialidad=oficialidad_data,
        especialidades=especialidades_data,
        padron=padron_data,
        resumen=resumen,
    )


async def aplicar_xlsx(
    tx: aiosqlite.Connection,
    analisis: ResultadoAnalisis,
    *,
    ts: datetime,
    perfil: str = "ci",
) -> dict[str, Any]:
    """Aplica un análisis válido en una transacción, con baja lógica (activo = 0) para ausentes."""
    exigir_tx(tx)
    if not analisis.valido or analisis.cuerpo is None:
        raise ErrorDatos("el archivo .xlsx contiene errores de validación y no se puede importar")

    # 1. Cuerpo (id = 1)
    cu = analisis.cuerpo
    await modificar(
        tx,
        "INSERT INTO cuerpo (id, nombre, sigla, comuna, region, color_institucional, zona_utm) "
        "VALUES (1, ?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(id) DO UPDATE SET "
        "nombre = excluded.nombre, sigla = excluded.sigla, comuna = excluded.comuna, "
        "region = excluded.region, color_institucional = excluded.color_institucional, zona_utm = excluded.zona_utm",
        (cu.nombre, cu.sigla, cu.comuna, cu.region, cu.color_institucional, cu.zona_utm),
    )

    # 2. Compañías (conserva id por código o número entero si ya existía, para no romper FKs)
    existentes_cia = await todos(tx, "SELECT id, codigo FROM companias")
    id_por_codigo: dict[str, int] = {}
    for f in existentes_cia:
        cod = f["codigo"] or str(f["id"])
        id_por_codigo[normalizar_clave(cod)] = int(f["id"])

    ids_usados: set[int] = set(id_por_codigo.values())
    codigo_a_id: dict[str, int] = {}
    for cia in analisis.companias:
        k = normalizar_clave(cia.codigo)
        cid = id_por_codigo.get(k)
        if cid is not None:
            await modificar(
                tx,
                "UPDATE companias SET nombre = ?, nombre_corto = ?, color_hex = ?, "
                "rango_inicio = ?, rango_fin = ?, codigo = ? WHERE id = ?",
                (cia.nombre, cia.nombre_corto, cia.color_hex, cia.rango_inicio, cia.rango_fin, cia.codigo, cid),
            )
        else:
            if cia.codigo.isdigit() and int(cia.codigo) > 0 and int(cia.codigo) not in ids_usados:
                cid = int(cia.codigo)
                await modificar(
                    tx,
                    "INSERT INTO companias (id, nombre, nombre_corto, color_hex, rango_inicio, rango_fin, codigo) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (cid, cia.nombre, cia.nombre_corto, cia.color_hex, cia.rango_inicio, cia.rango_fin, cia.codigo),
                )
            else:
                cid = await insertar(
                    tx,
                    "INSERT INTO companias (nombre, nombre_corto, color_hex, rango_inicio, rango_fin, codigo) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (cia.nombre, cia.nombre_corto, cia.color_hex, cia.rango_inicio, cia.rango_fin, cia.codigo),
                )
            ids_usados.add(cid)
        codigo_a_id[k] = cid

    # 3. Oficialidad (reemplazo del catálogo)
    await modificar(tx, "DELETE FROM oficialidad")
    for od in analisis.oficialidad:
        await insertar(
            tx,
            "INSERT INTO oficialidad (cargo, ambito, tipo, orden_mando, patron_clave_radial) VALUES (?, ?, ?, ?, ?)",
            (od.cargo, od.ambito, od.tipo, od.orden_mando, od.patron_clave_radial),
        )

    # 4. Especialidades (reemplazo del catálogo maestro)
    await modificar(tx, "DELETE FROM especialidades")
    for ed in analisis.especialidades:
        await insertar(
            tx,
            "INSERT INTO especialidades (nombre, abreviatura, mostrar_en_filtro) VALUES (?, ?, ?)",
            (ed.nombre, ed.abreviatura, int(ed.mostrar_en_filtro)),
        )

    # 5. Padrón: upsert de presentes + baja lógica (activo = 0) de ausentes
    presentes: set[int] = set()
    for v in analisis.padron:
        presentes.add(v.numero_servicio)
        cid = None if v.compania_codigo is None else codigo_a_id[normalizar_clave(v.compania_codigo)]
        await modificar(
            tx,
            "INSERT INTO voluntarios (numero_servicio, nombre, compania_id, rango, clave_radial, especialidades, activo) "
            "VALUES (?, ?, ?, ?, ?, ?, 1) "
            "ON CONFLICT(numero_servicio) DO UPDATE SET "
            "nombre = excluded.nombre, compania_id = excluded.compania_id, rango = excluded.rango, "
            "clave_radial = excluded.clave_radial, especialidades = excluded.especialidades, activo = 1",
            (
                v.numero_servicio,
                v.nombre,
                cid,
                v.cargo,
                v.clave_radial,
                json.dumps(list(v.especialidades), ensure_ascii=False),
            ),
        )

    if presentes:
        placeholders = ",".join("?" for _ in presentes)
        bajas = await modificar(
            tx,
            f"UPDATE voluntarios SET activo = 0 WHERE activo = 1 AND numero_servicio NOT IN ({placeholders})",
            tuple(sorted(presentes)),
        )
    else:
        bajas = await modificar(tx, "UPDATE voluntarios SET activo = 0 WHERE activo = 1")

    inc = await uno(tx, "SELECT id FROM incidente WHERE fin IS NULL")
    await bitacora.registrar(
        tx,
        incidente_id=None if inc is None else int(inc["id"]),
        ts=ts,
        perfil=perfil,
        tipo=TipoBitacora.CUERPO_IMPORTADO,
        detalle={
            "cuerpo": cu.nombre,
            "sigla": cu.sigla,
            "companias": len(analisis.companias),
            "especialidades": len(analisis.especialidades),
            "voluntarios": len(analisis.padron),
            "bajas_logicas": bajas,
        },
    )
    return {
        **analisis.resumen,
        "padron_bajas_logicas": bajas,
    }


async def sincronizar_archivo_xlsx(tx: aiosqlite.Connection, ruta: Path, *, ts: datetime) -> dict[str, Any] | None:
    """Sincroniza un archivo `.xlsx` desde disco al arrancar el servidor."""
    if not ruta.exists():
        return None
    analisis = await analizar_xlsx(ruta.read_bytes(), tx)
    if not analisis.valido:
        primer = analisis.errores[0]
        raise ErrorDatos(f"{ruta.name} ({primer.hoja} fila {primer.fila}): {primer.mensaje}")
    return await aplicar_xlsx(tx, analisis, ts=ts, perfil="ci")


def _estilizar_encabezado(hoja: Any, columnas: list[str], anchos: list[int]) -> None:
    hoja.append(columnas)
    relleno = PatternFill(start_color="1B3A6B", end_color="1B3A6B", fill_type="solid")
    fuente = Font(bold=True, color="FFFFFF")
    for idx, ancho in enumerate(anchos, start=1):
        celda = hoja.cell(row=1, column=idx)
        celda.fill = relleno
        celda.font = fuente
        celda.alignment = Alignment(horizontal="left", vertical="center")
        letra = hoja.cell(row=1, column=idx).column_letter
        hoja.column_dimensions[letra].width = ancho
    hoja.freeze_panes = "A2"


def generar_plantilla_xlsx(*, ejemplo_penaflor: bool = False) -> bytes:
    """Genera el archivo `.xlsx` formato tipo (plantilla limpia o ejemplo CBP Peñaflor)."""
    wb = Workbook()

    # 1. Cuerpo
    h_cuerpo = wb.active
    assert h_cuerpo is not None
    h_cuerpo.title = "Cuerpo"
    _estilizar_encabezado(
        h_cuerpo,
        ["nombre", "sigla", "comuna", "region", "color_institucional", "zona_utm"],
        [36, 10, 18, 24, 20, 12],
    )
    if ejemplo_penaflor:
        h_cuerpo.append(["Cuerpo de Bomberos de Peñaflor", "CBP", "Peñaflor", "Metropolitana", "#B91C1C", "19S"])
    else:
        h_cuerpo.append(["Cuerpo de Bomberos de Ejemplo", "CBE", "Comuna", "Región", "#B91C1C", "auto"])

    # 2. Companias
    h_cias = wb.create_sheet("Companias")
    _estilizar_encabezado(
        h_cias,
        ["numero", "nombre", "nombre_corto", "color_hex", "rango_wearable_inicio", "rango_wearable_fin"],
        [10, 26, 14, 12, 22, 20],
    )
    if ejemplo_penaflor:
        for fila in [
            ["1", "1ª Compañía", "1ª Cía", "#1B3A6B", 110, 199],
            ["2", "2ª Compañía", "2ª Cía", "#C81E1E", 210, 299],
            ["3", "3ª Compañía", "3ª Cía", "#38BDF8", 310, 399],
            ["4", "4ª Compañía", "4ª Cía", "#7A1C3A", 410, 499],
            ["5", "5ª Compañía", "5ª Cía", "#1E5631", 510, 599],
            ["6", "6ª Compañía", "6ª Cía", "#111827", 610, 699],
        ]:
            h_cias.append(fila)
    else:
        h_cias.append(["1", "1ª Compañía", "1ª Cía", "#1B3A6B", 110, 199])
        h_cias.append(["2", "2ª Compañía", "2ª Cía", "#C81E1E", 210, 299])
        h_cias.append(["B1", "Brigada Juvenil / Rural", "Brig. 1", "#1E5631", "", ""])

    # 3. Oficialidad
    h_of = wb.create_sheet("Oficialidad")
    _estilizar_encabezado(
        h_of,
        ["cargo", "ambito", "tipo", "orden_mando", "patron_clave_radial"],
        [20, 14, 16, 14, 22],
    )
    for cargo, ambito, tipo, orden, patron in PLANTILLA_OFICIALIDAD_BASE:
        h_of.append([cargo, ambito, tipo, orden, patron or ""])

    # 4. Especialidades
    h_esp = wb.create_sheet("Especialidades")
    _estilizar_encabezado(
        h_esp,
        ["nombre", "abreviatura", "mostrar_en_filtro"],
        [28, 14, 18],
    )
    for nombre, abrev, mostrar in [
        ("GTO Forestal", "GTO", "Sí"),
        ("Op. Rescate", "RESCATE", "Sí"),
        ("Op. Trauma", "TRAUMA", "Sí"),
        ("Investigador de Incendios", "DII", "Sí"),
    ]:
        h_esp.append([nombre, abrev, mostrar])

    # 5. Padron
    h_pad = wb.create_sheet("Padron")
    _estilizar_encabezado(
        h_pad,
        ["numero_servicio", "nombre", "compania", "cargo", "clave_radial", "especialidades"],
        [18, 26, 12, 18, 14, 34],
    )
    if ejemplo_penaflor:
        for fila in [
            [10, "Voluntario 01", "1", "1º Comandante", "K1", "GTO Forestal;Investigador de Incendios"],
            [20, "Voluntario 02", "3", "2º Comandante", "K2", "GTO Forestal;Op. Rescate"],
            [101, "Voluntario 03", "1", "Capitán", "", "GTO Forestal;Investigador de Incendios"],
            [104, "Voluntario 04", "1", "Teniente 1º", "", "Op. Rescate"],
            [115, "Voluntario 05", "1", "Voluntario", "", "GTO Forestal"],
            [128, "Voluntario 06", "1", "Maquinista", "", "Op. Trauma"],
            [202, "Voluntario 07", "2", "Capitán", "", "Op. Rescate;Op. Trauma"],
            [209, "Voluntario 08", "2", "Teniente 3º", "", "Op. Rescate"],
            [218, "Voluntario 09", "2", "Voluntario", "", "Op. Trauma"],
            [225, "Voluntario 10", "2", "Ayudante", "", "GTO Forestal"],
            [301, "Voluntario 11", "3", "Capitán", "", "GTO Forestal;Op. Rescate"],
            [305, "Voluntario 12", "3", "Teniente 1º", "", "GTO Forestal"],
            [312, "Voluntario 13", "3", "Teniente 2º", "", "Op. Trauma"],
            [319, "Voluntario 14", "3", "Voluntario", "", "GTO Forestal;Op. Rescate"],
            [324, "Voluntario 15", "3", "Secretario", "", "Investigador de Incendios"],
            [403, "Voluntario 16", "4", "Capitán", "", "Investigador de Incendios"],
            [411, "Voluntario 17", "4", "Teniente 1º", "", "Op. Rescate"],
            [418, "Voluntario 18", "4", "Voluntario", "", "Op. Trauma"],
            [501, "Voluntario 19", "5", "Capitán", "", "GTO Forestal"],
            [514, "Voluntario 20", "5", "Teniente 2º", "", "GTO Forestal;Op. Trauma"],
            [522, "Voluntario 21", "5", "Voluntario", "", "GTO Forestal"],
            [602, "Voluntario 22", "6", "Capitán", "", "Op. Rescate;Investigador de Incendios"],
            [615, "Voluntario 23", "6", "Teniente 1º", "", "Op. Rescate"],
            [623, "Voluntario 24", "6", "Voluntario", "", "Op. Trauma"],
        ]:
            h_pad.append(fila)
    else:
        h_pad.append([1, "Nombre 1º Comandante", "1", "1º Comandante", "K1", "GTO Forestal"])
        h_pad.append([101, "Nombre Capitán 1ª Cía", "1", "Capitán", "", "GTO Forestal;Op. Rescate"])
        h_pad.append([102, "Nombre Voluntario", "1", "Voluntario", "", "Op. Trauma"])

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
