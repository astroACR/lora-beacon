"""La foto del estado como entidades JSON, una por clave (contrato B4; plan, sección 7).

Lo que la interfaz recibe es un mapa `clave → entidad`:

    incidente                     el incidente abierto (no está si no hay)
    salud                         enlace gateway–servidor (SIS-INT-03)
    bombero:<id>                  una fila de la lista por bombero enlazado (un equipo a la vez, D63;
                                  la clave no cambia al cambiar de equipo)
    cuadrilla:<id>                cuadrillas vigentes, con su orden (D57) y despliegue (D56)
    alarma:<id>                   maydays sin cerrar (SIS-CON-02, D31)
    mayday_danado:<node_id>       maydays que llegaron dañados: notificación, no alarma (D112)
    sin_enlazar:<equipo>          wearables registrados sin asignación que reportan (SW-ASG-05)
    no_identificado:<node_id>     node_id que no son de ningún equipo registrado (D47)
    infra:<equipo>                repetidores y gateway (SIS-CON-08)

Cada entidad lleva su `tipo` y solo datos que el servidor calculó: el estado, las insignias y las
alertas salen del motor (SW-CON-03); la interfaz no los deriva.

**Sin edades.** Las entidades llevan horas (último contacto, posición, despliegue), no edades: si
llevaran edades, cambiarían cada segundo y el SSE tendría que reenviar todo. Cada mensaje trae la
hora del servidor (`ahora`) y la interfaz calcula la antigüedad que muestra contra esa hora, así no
depende de que el reloj de la tablet coincida con el de la laptop. Las transiciones (SIN REPORTE,
alerta de T_zona) sí las decide el servidor y llegan como un cambio de la entidad.

Horas: ISO 8601 con desfase (db/tiempo.py). Posiciones: lat/lon y su UTM (D36), en metros.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ..config import Parametros
from ..db import tiempo
from ..db.modelos import Clima, InfraPosicion, PmPosicion, TipoDispositivo
from ..engine.foto import FilaBombero, FilaNodo, Foto, VistaAlarma, VistaCuadrilla, etiqueta_node_id
from ..engine.motor import Estado, EstadoCalculado, EstadoNodo, Posicion
from ..geo.utm import a_utm

Entidad = dict[str, Any]


def hora(ts: datetime | None) -> str | None:
    return None if ts is None else tiempo.a_texto(ts)


def avisos_enlace(fila: FilaBombero) -> list[str]:
    """Avisos antes del despliegue (SIS-CON-07, SW-INT-03, D32): no impiden el enlace. Van en la
    respuesta de enlazar y en cada bombero, para que la pantalla de enlace previo no los derive."""
    if fila.dispositivo_id is None:
        return []
    avisos = []
    if Estado.SIN_REPORTE in fila.calculado.condiciones:
        avisos.append("sin_reporte")
    if Estado.BATERIA_BAJA in fila.calculado.condiciones:
        avisos.append("bateria_baja")
    clave = None if fila.nodo is None else fila.nodo.tiene_clave_gw  # campo del latido (D62, A22)
    if clave is False:
        avisos.append("sin_clave_gateway")
    elif clave is None:
        avisos.append("clave_gateway_sin_informar")
    return avisos


class Serializador:
    def __init__(self, p: Parametros) -> None:
        self._zona_defecto = p.geo.zona_utm
        self._zona: int | None = p.geo.zona_utm
        self._hemisferio = p.geo.hemisferio

    def _aplicar_zona_cuerpo(self, foto: Foto) -> None:
        if foto.cuerpo is None:
            self._zona = self._zona_defecto
            return
        z = foto.cuerpo.zona_utm
        if z == "18S":
            self._zona = 18
        elif z == "19S":
            self._zona = 19
        else:
            self._zona = None  # auto por GPS (D92)

    def posicion(self, pos: Posicion | None) -> Entidad | None:
        if pos is None:
            return None
        u = a_utm(pos.lat, pos.lon, self._zona, self._hemisferio)
        return {
            "lat": pos.lat,
            "lon": pos.lon,
            "alt_m": pos.alt_m,
            "ts": hora(pos.ts),  # None: antigüedad desconocida (última posición del mayday, B2)
            "utm": {"zona": u.zona, "letra": u.letra, "este": u.este, "norte": u.norte},
        }

    def _estado(self, calc: EstadoCalculado, n: EstadoNodo | None) -> Entidad:
        return {
            "estado": calc.estado.value,  # D43
            "insignias": [i.value for i in calc.insignias],
            "alimentacion_externa": calc.alimentacion_externa,
            "primer_contacto": None if n is None else hora(n.primer_contacto),
            "ultimo_contacto": None if n is None else hora(n.ultimo_contacto),  # SIS-CON-01
            "posicion": None if n is None else self.posicion(n.posicion),  # SIS-UBI-02 (A8)
            "inmovil_desde": None if n is None else hora(n.inmovil_desde),
            "bat_pct": None if n is None else n.bat_pct,
            "temp_c": None if n is None else n.temp_c,
            "temp_ambiente_c": None if n is None else n.temp_ambiente_c,
            "modo": None if n is None or n.modo is None else n.modo.value,  # SIS-CON-08
            "estado_local": None if n is None or n.estado_local is None else n.estado_local.value,
            "tiene_clave_gw": None if n is None else n.tiene_clave_gw,  # SW-INT-03 (A22, PV)
            "rssi": None if n is None else n.rssi,
            "snr": None if n is None else n.snr,
            "hops": None if n is None else n.hops,
            "channel_utilization": None if n is None else n.channel_utilization,
            "air_util_tx": None if n is None else n.air_util_tx,
        }

    def bombero(self, b: FilaBombero, orden: int) -> Entidad:
        return {
            "tipo": "bombero",
            "orden": orden,  # posición en la lista: cuadrillas en el orden del CI, líder primero
            "bombero_id": b.bombero_id,
            "nombre": b.nombre,
            "dispositivo_id": b.dispositivo_id,
            "node_id": b.node_id,
            "node_id_texto": None if b.node_id is None else etiqueta_node_id(b.node_id),
            "asignado_desde": hora(b.asignado_desde),
            "cuadrilla_id": b.cuadrilla_id,
            "lider": b.lider,
            "desplegado_desde": hora(b.desplegado_desde),  # SIS-CON-05 (D56, D58)
            "alerta_t_zona": b.alerta_t_zona,
            "hora_llegada": hora(b.hora_llegada),  # D64, SIS-CON-04
            "avisos_enlace": avisos_enlace(b),  # enlace previo (SW-UI-07, SIS-CON-07, SW-INT-03)
            # Rediseño operativo + D92/D93
            "caracterizado": b.caracterizado,
            "compania_id": b.compania_id,
            "compania_nombre": b.compania_nombre,
            "compania_nombre_corto": b.compania_nombre_corto,
            "compania_color": b.compania_color,
            "numero_servicio": b.numero_servicio,
            "rango": b.rango,
            "codigo_oficial": b.codigo_oficial,
            "orden_mando": b.orden_mando,
            "ambito_mando": b.ambito_mando,
            "especialidades": list(b.especialidades),
            "origen_caracterizacion": b.origen_caracterizacion,
            "reinicio_sugerencia": (
                None
                if b.reinicio_sugerencia is None
                else {"numero_servicio": b.reinicio_sugerencia[0], "nombre": b.reinicio_sugerencia[1]}
            ),
            "conflicto_servicio": (
                None
                if b.conflicto_servicio is None
                else {"numero_servicio": b.conflicto_servicio[0], "nombre": b.conflicto_servicio[1]}
            ),
            **self._estado(b.calculado, b.nodo),
        }

    def cuadrilla(self, c: VistaCuadrilla) -> Entidad:
        cu = c.cuadrilla
        return {
            "tipo": "cuadrilla",
            "id": cu.id,
            "nombre": cu.nombre,
            "orden": cu.orden,  # D57
            "unidad_sci": cu.unidad_sci,
            "tarea": c.tarea,
            "lider_bombero_id": cu.lider_bombero_id,
            "miembros": list(c.miembros),
            "desplegada_desde": hora(c.desplegada_desde),  # D56; None: replegada
            "alerta_t_zona": c.alerta_t_zona,  # "Rotar"
            # D93: coexistencia wearable individual, por cuadrilla y sin wearable
            "sin_nominar": c.sin_nominar,
            "con_wearable": c.con_wearable,
            "sin_wearable": c.sin_wearable,
            "dotacion_total": c.dotacion_total,
            "sin_tracking_rf": c.sin_tracking_rf,
        }

    def alarma(self, v: VistaAlarma) -> Entidad:
        a = v.alarma
        return {
            "tipo": "alarma",
            "id": a.id,
            "estado": v.estado.value,  # activa, reconocida o cancelada (D31)
            "incidente_id": a.incidente_id,  # None: llegó sin incidente abierto (D48)
            "node_id": a.node_id,
            "node_id_texto": etiqueta_node_id(a.node_id),
            "mayday_id": a.mayday_id,
            "dispositivo_id": a.dispositivo_id,  # None: nodo no identificado (D47)
            "bombero_id": v.bombero_id,
            "nombre": v.nombre,
            "cuadrilla": v.cuadrilla,
            "ultimo_usuario": v.ultimo_usuario,  # D63: equipo ya sin enlace
            "desenlazado": hora(v.desenlazado),
            "posicion": self.posicion(v.posicion),  # SIS-CON-02, SIS-UBI-07
            "ts_inicio": hora(a.ts_inicio),
            "ts_ack": hora(a.ts_ack),
            "ack_por": a.ack_por,
            "ts_cancelacion": hora(a.ts_cancelacion),
            "cancelado_por": None if a.cancelado_por is None else etiqueta_node_id(a.cancelado_por),
            "cuadrilla_dotacion": v.cuadrilla_dotacion,
            "cuadrilla_sin_wearable": v.cuadrilla_sin_wearable,
            "posible_reinicio_nodo": v.posible_reinicio_nodo,
        }

    def nodo(self, tipo: str, n: FilaNodo) -> Entidad:
        return {
            "tipo": tipo,
            "dispositivo_id": n.dispositivo_id,
            "tipo_dispositivo": n.tipo,
            "node_id": n.node_id,
            "node_id_texto": None if n.node_id is None else etiqueta_node_id(n.node_id),
            # D77, solo para un nodo no identificado: la marca "ajeno" y la pista automática.
            "ajeno": n.ajeno,
            "pistas": [
                {
                    "dispositivo_id": x.dispositivo_id,
                    "nombre": x.nombre,
                    "segundos_antes": round(x.segundos_antes),
                    "distancia_m": None if x.distancia_m is None else round(x.distancia_m),
                }
                for x in n.pistas
            ],
            **self._estado(n.calculado, n.nodo),
        }

    def clima(self, c: Clima) -> Entidad:
        return {
            "tipo": "clima",
            "id": c.id,
            "incidente_id": c.incidente_id,
            "temp_c": c.temp_c,
            "humedad_pct": c.humedad_pct,
            "viento_kmh": c.viento_kmh,
            "viento_dir": c.viento_dir,
            "observacion": c.observacion,
            "fuente": c.fuente,
            "ts_lectura": hora(c.ts_lectura),
            "ts_registro": hora(c.ts_registro),
            "perfil": c.perfil,
        }

    def infra(
        self, n: FilaNodo, *, pm_manual: PmPosicion | None, infra_manual: InfraPosicion | None
    ) -> Entidad:
        base = self.nodo("infra", n)
        pos_gnss = base["posicion"]
        base["posicion_gnss"] = pos_gnss
        if n.tipo == TipoDispositivo.GATEWAY:
            if pm_manual is not None and pm_manual.modo == "manual" and pm_manual.lat is not None and pm_manual.lon is not None:
                base["posicion"] = self.posicion(Posicion(pm_manual.lat, pm_manual.lon, pm_manual.alt_m, pm_manual.ts))
                base["posicion_fuente"] = "manual"
            else:
                base["posicion_fuente"] = "gnss" if pos_gnss is not None else None
        else:
            if infra_manual is not None and infra_manual.modo == "manual" and infra_manual.lat is not None and infra_manual.lon is not None:
                base["posicion"] = self.posicion(
                    Posicion(infra_manual.lat, infra_manual.lon, infra_manual.alt_m, infra_manual.ts)
                )
                base["posicion_fuente"] = "manual"
            else:
                base["posicion_fuente"] = "gnss" if pos_gnss is not None else None
        return base

    def pm(self, foto: Foto) -> Entidad | None:
        """Posición efectiva del PM (D76, D86): manual si fue corregida; si no, GNSS del gateway."""
        gw = next((n for n in foto.infraestructura if n.tipo == TipoDispositivo.GATEWAY), None)
        pos_gw = None if gw is None or gw.nodo is None else self.posicion(gw.nodo.posicion)
        m = foto.pm_manual
        if m is not None and m.modo == "manual" and m.lat is not None and m.lon is not None:
            return {
                "tipo": "pm",
                "fuente": "manual",
                "posicion": self.posicion(Posicion(m.lat, m.lon, m.alt_m, m.ts)),
                "posicion_gateway": pos_gw,
                "dispositivo_gateway": None if gw is None else gw.dispositivo_id,
                "ts": hora(m.ts),
                "perfil": m.perfil,
            }
        if pos_gw is not None:
            assert gw is not None
            return {
                "tipo": "pm",
                "fuente": "gateway_gnss",
                "posicion": pos_gw,
                "posicion_gateway": pos_gw,
                "dispositivo_gateway": gw.dispositivo_id,
                "ts": pos_gw["ts"],
                "perfil": None,
            }
        return None

    def entidades(self, foto: Foto, salud: Entidad) -> dict[str, Entidad]:
        self._aplicar_zona_cuerpo(foto)
        r: dict[str, Entidad] = {"salud": salud}
        inc = foto.incidente
        if inc is not None:
            r["incidente"] = {
                "tipo": "incidente",
                "id": inc.id,
                "nombre": inc.nombre,
                "tipo_incidente": inc.tipo,
                "inicio": hora(inc.inicio),
                "modo_sombra": inc.modo_sombra,  # SIS-SEG-01
                "t_zona_min": inc.t_zona_min,
                "t_rastro": inc.t_rastro,
            }
        if foto.clima is not None:
            r["clima"] = self.clima(foto.clima)
        pm_ent = self.pm(foto)
        if pm_ent is not None:
            r["pm"] = pm_ent
        for i, b in enumerate(foto.bomberos):
            r[f"bombero:{b.bombero_id}"] = self.bombero(b, i)
        for c in foto.cuadrillas:
            r[f"cuadrilla:{c.cuadrilla.id}"] = self.cuadrilla(c)
        for v in foto.alarmas:
            r[f"alarma:{v.alarma.id}"] = self.alarma(v)
        for n in foto.sin_enlazar:
            r[f"sin_enlazar:{n.dispositivo_id}"] = self.nodo("sin_enlazar", n)
        for n in foto.no_identificados:
            r[f"no_identificado:{n.node_id}"] = self.nodo("no_identificado", n)
        for m in foto.maydays_danados:
            # D112: notificación, no alarma. La clave es por nodo: un segundo paquete dañado del mismo
            # nodo actualiza la hora.
            r[f"mayday_danado:{m.node_id}"] = {
                "tipo": "mayday_danado",
                "node_id": m.node_id,
                "node_id_texto": etiqueta_node_id(m.node_id),
                "dispositivo_id": m.dispositivo_id,
                "nombre": m.nombre,
                "ts": hora(m.ts),
            }
        for n in foto.infraestructura:
            assert n.dispositivo_id is not None
            r[f"infra:{n.dispositivo_id}"] = self.infra(
                n, pm_manual=foto.pm_manual, infra_manual=foto.infra_manual.get(n.dispositivo_id)
            )
        return r


def parametros_interfaz(p: Parametros) -> Entidad:
    """Los parámetros que la interfaz necesita para mostrar (no para calcular estados)."""
    e = p.estados
    return {
        "t_latido_s": e.t_latido_s,
        "umbral_sin_reporte_s": e.k_latido * e.t_latido_s + e.t_gracia_s,  # D42
        "b_baja_pct": e.b_baja_pct,
        "u_term_c": e.u_term_c,
        "u_canal_pct": p.radio.u_canal_pct,
        "rssi_alerta_dbm": p.radio.rssi_alerta_dbm,
        "modo_sombra_defecto": p.incidente.modo_sombra_defecto,
        "n_bomberos": p.incidente.n_bomberos,
        "t_rastro_defecto": p.incidente.t_rastro_defecto,
        "t_rastro_opciones": list(p.incidente.t_rastro_opciones),
        "t_zona_opciones_min": list(p.incidente.t_zona_opciones_min),
        "n_min_cuadrilla": p.incidente.n_min_cuadrilla,  # D74, D80
        "zona_utm": p.geo.zona_utm,
        "hemisferio": p.geo.hemisferio,
        "pulso_sse_s": p.servidor.pulso_sse_s,
    }
