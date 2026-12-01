"""Datos del servidor local: SQLite en modo WAL, migraciones y repositorios (Anexo B3, D41).

Uso:
    bd = await conexion.abrir(config.RUTA_BD)          # crea o migra data/lora_beacon.db
    async with bd.escribir() as tx:                    # un solo escritor, transacción atómica
        await incidentes.abrir(tx, ..., ts=reloj(), perfil="ci")
    inc = await incidentes.abierto(bd.lector)          # lecturas sin bloquear al escritor

Repositorios: personal (bomberos, dispositivos, node_id), incidentes (incidente y asignaciones),
eventos, alarmas, cuadrillas y bitacora.
"""

from .conexion import BaseDatos, ErrorDatos, abrir

__all__ = ["BaseDatos", "ErrorDatos", "abrir"]
