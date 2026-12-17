"""Herramientas CLI de privacidad, anonimización dual y retención (Ley 21.719, `D101`).

1. `exportar_anonimo(ruta_bd, destino_dir)`: genera un paquete CSV técnico (`incidentes.csv`,
   `asignaciones.csv`, `eventos_rf.csv`, `alarmas.csv`, `bitacora.csv`) donde toda identidad personal
   se reemplaza por pseudónimos estables `VOL-001..VOL-NNN`, junto con un archivo separado
   `llave_pareo.local.json` (`VOL-xxx -> {bombero_id, numero_servicio}`).
2. `parear_con_padron(paquete_dir, ruta_xlsx, salida_csv)`: permite al Cuerpo de Bomberos cruzar el
   paquete anonimizado + su llave local con el padrón institucional `.xlsx` para trazabilidad
   nominal interna sin almacenar nombres en los CSVs técnicos exportados ni en análisis externos.
3. `purgar_antiguos(ruta_bd, dias)`: elimina incidentes cerrados anteriores al plazo indicado
   (incluyendo tablas hijas protegidas por triggers como `evento` y `bitacora`) y compacta SQLite.
"""

from __future__ import annotations

import csv
import json
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from .db import tiempo
from .db.cuerpo_xlsx import _buscar_hoja, _celda_entero, _celda_texto, _filas_diccionario
from .export import a_csv


def _abrir_sqlite(ruta_bd: Path, *, solo_lectura: bool) -> sqlite3.Connection:
    if not ruta_bd.is_file():
        raise FileNotFoundError(f"no existe la base de datos: {ruta_bd}")
    uri = f"file:{ruta_bd.as_posix()}?mode={'ro' if solo_lectura else 'rw'}"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def exportar_anonimo(ruta_bd: Path, destino_dir: Path) -> dict[str, Any]:
    """Exporta la BD a CSVs sin PII (`VOL-001..N`) y emite `llave_pareo.local.json` por separado."""
    destino = Path(destino_dir)
    destino.mkdir(parents=True, exist_ok=True)
    conn = _abrir_sqlite(Path(ruta_bd), solo_lectura=True)
    try:
        bomberos = conn.execute(
            "SELECT id, numero_servicio, compania_id, rango, codigo_oficial FROM bombero ORDER BY id"
            if _tiene_columna(conn, "bombero", "codigo_oficial")
            else "SELECT id, numero_servicio, compania_id, rango, clave_radial FROM bombero ORDER BY id"
        ).fetchall()

        alias: dict[int, str] = {}
        llave: dict[str, dict[str, Any]] = {}
        for idx, b in enumerate(bomberos, start=1):
            cod = f"VOL-{idx:03d}"
            bid = int(b["id"])
            alias[bid] = cod
            llave[cod] = {
                "bombero_id": bid,
                "numero_servicio": b["numero_servicio"],
                "compania_id": b["compania_id"],
                "rango": b["rango"],
            }

        incidentes_rows = conn.execute("SELECT id, nombre, tipo, inicio, fin, modo_sombra, t_zona_min, t_rastro FROM incidente ORDER BY id").fetchall()
        (destino / "incidentes.csv").write_bytes(
            a_csv(
                [
                    ["incidente_id", "codigo", "tipo", "inicio", "fin", "modo_sombra", "t_zona_min", "t_rastro"],
                    *[
                        [r["id"], f"INC-{r['id']:04d}", r["tipo"], r["inicio"], r["fin"], r["modo_sombra"], r["t_zona_min"], r["t_rastro"]]
                        for r in incidentes_rows
                    ],
                ]
            )
        )

        asg_rows = conn.execute(
            "SELECT id, incidente_id, bombero_id, dispositivo_id, desde, hasta FROM asignacion ORDER BY id"
        ).fetchall()
        (destino / "asignaciones.csv").write_bytes(
            a_csv(
                [
                    ["asignacion_id", "incidente_id", "vol_codigo", "dispositivo_id", "desde", "hasta"],
                    *[
                        [r["id"], r["incidente_id"], alias.get(int(r["bombero_id"]), f"VOL-B{r['bombero_id']}"), r["dispositivo_id"], r["desde"], r["hasta"]]
                        for r in asg_rows
                    ],
                ]
            )
        )

        ev_rows = conn.execute(
            "SELECT id, incidente_id, dispositivo_id, tipo, ts_rx, ts_tx, lat, lon, alt_m, bat_pct, temp_c, rssi, snr, hops FROM evento ORDER BY id"
        ).fetchall()
        (destino / "eventos_rf.csv").write_bytes(
            a_csv(
                [
                    ["evento_id", "incidente_id", "dispositivo_id", "tipo", "ts_rx", "ts_tx", "lat", "lon", "alt_m", "bat_pct", "temp_c", "rssi", "snr", "hops"],
                    *[[r[c] for c in ("id", "incidente_id", "dispositivo_id", "tipo", "ts_rx", "ts_tx", "lat", "lon", "alt_m", "bat_pct", "temp_c", "rssi", "snr", "hops")] for r in ev_rows],
                ]
            )
        )

        al_rows = conn.execute(
            "SELECT id, incidente_id, dispositivo_id, mayday_id, tipo, ts_inicio, ts_ack, ack_por, ts_cancelacion, ts_cierre, cierre_por, confirmado_por FROM alarma ORDER BY id"
        ).fetchall()
        (destino / "alarmas.csv").write_bytes(
            a_csv(
                [
                    ["alarma_id", "incidente_id", "dispositivo_id", "mayday_id", "tipo", "ts_inicio", "ts_ack", "ack_por", "ts_cancelacion", "ts_cierre", "cierre_por", "confirmado_por"],
                    *[[r[c] for c in ("id", "incidente_id", "dispositivo_id", "mayday_id", "tipo", "ts_inicio", "ts_ack", "ack_por", "ts_cancelacion", "ts_cierre", "cierre_por", "confirmado_por")] for r in al_rows],
                ]
            )
        )

        bit_rows = conn.execute("SELECT id, incidente_id, ts, perfil, tipo, detalle FROM bitacora ORDER BY id").fetchall()
        bit_csv_rows: list[list[Any]] = [["bitacora_id", "incidente_id", "ts", "perfil", "tipo", "vol_codigo", "detalle_sin_pii"]]
        for r in bit_rows:
            det_raw = r["detalle"]
            det_out: dict[str, Any] = {}
            vol_cod = ""
            if det_raw:
                det = json.loads(det_raw)
                bid = det.get("bombero_id")
                if isinstance(bid, int) and bid in alias:
                    vol_cod = alias[bid]
                for k, v in det.items():
                    if k in ("nombre", "bombero_nombre", "ultimo_usuario", "numero_servicio"):
                        continue
                    if k == "bombero_id" and isinstance(v, int):
                        det_out["vol_codigo"] = alias.get(v, f"VOL-B{v}")
                    else:
                        det_out[k] = v
            bit_csv_rows.append([r["id"], r["incidente_id"], r["ts"], r["perfil"], r["tipo"], vol_cod, json.dumps(det_out, ensure_ascii=False) if det_out else ""])
        (destino / "bitacora.csv").write_bytes(a_csv(bit_csv_rows))

        llave_path = destino / "llave_pareo.local.json"
        llave_path.write_text(json.dumps(llave, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return {
            "voluntarios": len(llave),
            "incidentes": len(incidentes_rows),
            "asignaciones": len(asg_rows),
            "eventos": len(ev_rows),
            "alarmas": len(al_rows),
            "llave_path": str(llave_path),
        }
    finally:
        conn.close()


def _tiene_columna(conn: sqlite3.Connection, tabla: str, col: str) -> bool:
    cols = conn.execute(f"PRAGMA table_info({tabla})").fetchall()
    return any(r["name"] == col for r in cols)


def parear_con_padron(
    paquete_dir: Path,
    ruta_xlsx: Path,
    salida_csv: Path | None = None,
    *,
    ruta_llave: Path | None = None,
) -> dict[str, Any]:
    """Cruza `asignaciones.csv` + `llave_pareo.local.json` contra el padrón `.xlsx` del Cuerpo (`D101`)."""
    pkg = Path(paquete_dir)
    llave_file = Path(ruta_llave) if ruta_llave is not None else (pkg / "llave_pareo.local.json")
    asg_file = pkg / "asignaciones.csv"
    if not llave_file.is_file():
        raise FileNotFoundError(f"falta llave de pareo: {llave_file}")
    if not asg_file.is_file():
        raise FileNotFoundError(f"falta asignaciones.csv en {pkg}")

    llave: dict[str, dict[str, Any]] = json.loads(llave_file.read_text(encoding="utf-8"))
    wb = load_workbook(Path(ruta_xlsx), read_only=True, data_only=True)
    try:
        cias_por_cod: dict[str, str] = {}
        hoja_cias = _buscar_hoja(wb, "Companias", "Compañías", "companias")
        if hoja_cias is not None:
            _, filas_cias = _filas_diccionario(hoja_cias)
            for _, f in filas_cias:
                cod = _celda_texto(f.get("numero") or f.get("codigo"))
                nom = _celda_texto(f.get("nombre_corto") or f.get("nombre"))
                if cod:
                    cias_por_cod[cod] = nom or cod

        vols_por_srv: dict[int, dict[str, str]] = {}
        hoja_pad = _buscar_hoja(wb, "Padron", "Padrón", "padron")
        if hoja_pad is not None:
            _, filas_pad = _filas_diccionario(hoja_pad)
            for _, f in filas_pad:
                srv = _celda_entero(f.get("numero_servicio"))
                if srv is None or srv <= 0:
                    continue
                vols_por_srv[srv] = {
                    "nombre": _celda_texto(f.get("nombre")),
                    "compania": _celda_texto(f.get("compania")),
                    "cargo": _celda_texto(f.get("cargo")),
                    "clave_radial": _celda_texto(f.get("clave_radial")),
                }
    finally:
        wb.close()

    salida = Path(salida_csv) if salida_csv is not None else (pkg / "reporte_nominal_pareado.local.csv")
    filas_out: list[list[Any]] = [
        ["incidente_id", "asignacion_id", "vol_codigo", "numero_servicio", "nombre", "compania", "cargo", "clave_radial", "dispositivo_id", "desde", "hasta"]
    ]
    pareados = 0
    sin_padron = 0
    with asg_file.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cod = row["vol_codigo"]
            meta = llave.get(cod, {})
            num_srv = meta.get("numero_servicio")
            vol = vols_por_srv.get(int(num_srv)) if isinstance(num_srv, int) else None
            if vol is not None:
                pareados += 1
                nombre = vol["nombre"]
                cia_cod = vol["compania"]
                cia = cias_por_cod.get(cia_cod, f"Cía {cia_cod}") if cia_cod else ""
                rango = vol["cargo"]
                clave_r = vol["clave_radial"]
            else:
                sin_padron += 1
                nombre = f"Sin empadronar ({cod})"
                cia = ""
                rango = meta.get("rango") or ""
                clave_r = ""
            filas_out.append(
                [
                    row["incidente_id"],
                    row["asignacion_id"],
                    cod,
                    "" if num_srv is None else num_srv,
                    nombre,
                    cia,
                    rango,
                    clave_r,
                    row["dispositivo_id"],
                    row["desde"],
                    row["hasta"],
                ]
            )
    salida.write_bytes(a_csv(filas_out))
    return {"salida": str(salida), "filas": len(filas_out) - 1, "pareados": pareados, "sin_padron": sin_padron}


def purgar_antiguos(ruta_bd: Path, dias: int, *, ahora: datetime | None = None) -> dict[str, int]:
    """Elimina incidentes cerrados con `fin` anterior a `ahora - dias` (`SIS-DAT-01`, `D101`)."""
    if dias < 0:
        raise ValueError("dias debe ser >= 0")
    ref = ahora if ahora is not None else datetime.now(UTC)
    corte = ref - timedelta(days=dias)
    conn = _abrir_sqlite(Path(ruta_bd), solo_lectura=False)
    try:
        cerrados = conn.execute("SELECT id, fin FROM incidente WHERE fin IS NOT NULL").fetchall()
        ids_borrar = [int(r["id"]) for r in cerrados if tiempo.desde_texto(r["fin"]) <= corte]
        if not ids_borrar:
            return {"incidentes_purgados": 0, "eventos_purgados": 0}
        placeholders = ", ".join("?" * len(ids_borrar))
        with conn:
            ev_count = conn.execute(
                f"SELECT COUNT(*) FROM evento WHERE incidente_id IN ({placeholders})", ids_borrar
            ).fetchone()[0]
            # Tablas hijas ordenadas para respetar FKs sin depender de CASCADE
            conn.execute(
                f"DELETE FROM despliegue WHERE cuadrilla_id IN (SELECT id FROM cuadrilla WHERE incidente_id IN ({placeholders}))",
                ids_borrar,
            )
            conn.execute(
                f"DELETE FROM tarea WHERE cuadrilla_id IN (SELECT id FROM cuadrilla WHERE incidente_id IN ({placeholders}))",
                ids_borrar,
            )
            conn.execute(
                f"DELETE FROM miembro_cuadrilla WHERE cuadrilla_id IN (SELECT id FROM cuadrilla WHERE incidente_id IN ({placeholders}))",
                ids_borrar,
            )
            for tabla in ("alarma", "evento", "bitacora", "clima", "pm_posicion", "cuadrilla", "asignacion"):
                conn.execute(f"DELETE FROM {tabla} WHERE incidente_id IN ({placeholders})", ids_borrar)
            conn.execute(f"DELETE FROM incidente WHERE id IN ({placeholders})", ids_borrar)
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        conn.execute("VACUUM")
        return {"incidentes_purgados": len(ids_borrar), "eventos_purgados": int(ev_count)}
    finally:
        conn.close()
