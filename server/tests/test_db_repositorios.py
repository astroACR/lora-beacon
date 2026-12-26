"""Repositorios y reglas del modelo de datos (Anexo B3, D27, D31, D41)."""

from __future__ import annotations

import sqlite3
from dataclasses import replace
from datetime import datetime

import pytest
from conftest import MAYDAY_ID, T0, mayday, t

from lora_beacon.db import ErrorDatos, alarmas, bitacora, cuadrillas, eventos, incidentes, personal, tiempo
from lora_beacon.db.alarmas import ResultadoCancelacion
from lora_beacon.db.modelos import ConfirmadoPor, EventoNuevo, Perfil, TipoBitacora, TipoEvento

pytestmark = pytest.mark.anyio


async def _incidente(bd, *, modo_sombra: bool = True) -> int:
    async with bd.escribir() as tx:
        return await incidentes.abrir(
            tx,
            nombre="Forestal · Sector cerro norte",
            tipo="forestal",
            modo_sombra=modo_sombra,
            t_zona_min=120,
            t_rastro="30m",
            ts=T0,
            perfil="ci",
        )


async def _bomberos_con_equipo(bd, inc: int, n: int = 3) -> list[int]:
    nombres = ["P. Rojas", "J. Soto", "C. Mendoza", "V. Morales", "Ñ. Muñoz"]
    ids = []
    async with bd.escribir() as tx:
        for i in range(n):
            b = await personal.crear_bombero(tx, nombres[i])
            etiqueta = f"LB-{i + 1:02d}"
            await personal.registrar_dispositivo(tx, etiqueta, "wearable", T0, node_id=0xA000_0000 + i)
            await incidentes.asignar(tx, incidente_id=inc, bombero_id=b, dispositivo_id=etiqueta, ts=t(1), perfil="ci")
            ids.append(b)
    return ids


# --- Transacciones y conexión -------------------------------------------------------------


async def test_escritura_fuera_de_transaccion_falla(bd):
    with pytest.raises(ErrorDatos, match="fuera de una transacción"):
        await personal.crear_bombero(bd.lector, "P. Rojas")


async def test_transaccion_atomica_se_deshace_entera(bd):
    with pytest.raises(RuntimeError):
        async with bd.escribir() as tx:
            await personal.crear_bombero(tx, "P. Rojas")
            raise RuntimeError("falla a mitad de camino")
    async with bd.lector.execute("SELECT count(*) FROM bombero") as cur:
        assert (await cur.fetchone())[0] == 0


async def test_lector_no_escribe_ni_ve_lo_no_confirmado(bd):
    with pytest.raises(sqlite3.OperationalError):
        await bd.lector.execute("INSERT INTO bombero (nombre) VALUES ('X')")
    async with bd.escribir() as tx:
        await personal.crear_bombero(tx, "P. Rojas")
        async with bd.lector.execute("SELECT count(*) FROM bombero") as cur:
            assert (await cur.fetchone())[0] == 0  # aún sin COMMIT
    async with bd.lector.execute("SELECT count(*) FROM bombero") as cur:
        assert (await cur.fetchone())[0] == 1


async def test_hora_sin_zona_se_rechaza(bd):
    with pytest.raises(tiempo.ErrorHora):
        async with bd.escribir() as tx:
            await personal.registrar_dispositivo(tx, "LB-01", "wearable", datetime(2026, 11, 30, 11, 20), node_id=1)


async def test_horas_en_hora_local_con_desfase(bd):
    # B3: hora local del servidor. Se guarda con desfase para que no sea ambigua.
    inc = await _incidente(bd)
    async with bd.lector.execute("SELECT inicio FROM incidente WHERE id = ?", (inc,)) as cur:
        texto = (await cur.fetchone())[0]
    leida = datetime.fromisoformat(texto)
    assert leida == T0
    assert leida.utcoffset() == T0.astimezone().utcoffset()


# --- Evento (SIS-DAT-03) ------------------------------------------------------------------


async def test_sis_dat_03_evento_guarda_ts_tx_ts_rx_rssi_snr_y_saltos(bd):
    inc = await _incidente(bd)
    await _bomberos_con_equipo(bd, inc, 1)
    nuevo = EventoNuevo(
        node_id=0xA000_0000,
        tipo=TipoEvento.POS,
        incidente_id=inc,
        ts_rx=t(5),
        ts_tx=t(4.95),
        lat=-33.0412,
        lon=-71.6190,
        alt_m=412.5,
        rssi=-97,
        snr=6.25,
        hops=2,
    )
    async with bd.escribir() as tx:
        eid = await eventos.guardar(tx, nuevo)
    (e,) = await eventos.listar(bd.lector, incidente_id=inc)
    assert e.id == eid
    assert (e.node_id, e.dispositivo_id) == (0xA000_0000, "LB-01")
    assert (e.ts_rx, e.ts_tx, e.rssi, e.snr, e.hops) == (t(5), t(4.95), -97, 6.25, 2)
    assert (e.lat, e.lon, e.alt_m) == (-33.0412, -71.6190, 412.5)


async def test_d41_telemetria_guarda_uso_del_canal_en_extra(bd):
    inc = await _incidente(bd)
    await _bomberos_con_equipo(bd, inc, 1)
    async with bd.escribir() as tx:
        await eventos.guardar(
            tx,
            EventoNuevo(
                node_id=0xA000_0000,
                tipo="telemetria",
                incidente_id=inc,
                ts_rx=t(5),
                bat_pct=76,
                temp_c=31.5,
                extra={"channel_utilization": 14.2, "air_util_tx": 1.1},
            ),
        )
    (e,) = await eventos.listar(bd.lector, dispositivo_id="LB-01")
    assert e.extra == {"channel_utilization": 14.2, "air_util_tx": 1.1}
    assert (e.bat_pct, e.temp_c) == (76, 31.5)


async def test_d41_evento_sin_incidente_abierto(bd):
    async with bd.escribir() as tx:
        await personal.registrar_dispositivo(tx, "LB-01", "wearable", T0, node_id=1)
        await eventos.guardar(tx, EventoNuevo(node_id=1, tipo="latido", ts_rx=T0))
    (e,) = await eventos.listar(bd.lector)
    assert e.incidente_id is None


async def test_d41_tipos_de_evento_segun_b2(bd):
    async with bd.escribir() as tx:
        await personal.registrar_dispositivo(tx, "LB-01", "wearable", T0, node_id=1)
        for tipo in TipoEvento:
            if tipo is TipoEvento.CONFIRMACION:
                continue
            await eventos.guardar(tx, EventoNuevo(node_id=1, tipo=tipo, ts_rx=T0))
    assert {e.tipo for e in await eventos.listar(bd.lector)} == {
        "pos", "latido", "mayday", "cancelacion", "inmovil", "termica", "telemetria", "apagado_termico"
    }
    # "acceso" salió de los eventos con D38 y "bateria" pasó a "telemetria" (D41).
    for tipo in ("acceso", "bateria"):
        with pytest.raises(ErrorDatos):
            async with bd.escribir() as tx:
                await eventos.guardar(tx, EventoNuevo(node_id=1, tipo=tipo, ts_rx=T0))  # type: ignore[arg-type]
        with pytest.raises(ErrorDatos, match="CHECK"):
            async with bd.escribir() as tx:
                await tx.execute(
                    "INSERT INTO evento (node_id, tipo, ts_rx) VALUES (1, ?, '2026-11-30T11:20:00.000-03:00')",
                    (tipo,),
                )


async def test_sis_dat_03_evento_no_se_modifica(bd):
    async with bd.escribir() as tx:
        await personal.registrar_dispositivo(tx, "LB-01", "wearable", T0, node_id=1)
        await eventos.guardar(tx, EventoNuevo(node_id=1, tipo="latido", ts_rx=T0, rssi=-100))
    with pytest.raises(ErrorDatos, match="no se modifica"):
        async with bd.escribir() as tx:
            await tx.execute("UPDATE evento SET rssi = -50")
    (e,) = await eventos.listar(bd.lector)
    assert e.rssi == -100


# --- Dispositivos y node_id (D27) ---------------------------------------------------------


async def test_d27_historial_de_node_id(bd):
    async with bd.escribir() as tx:
        await personal.registrar_dispositivo(tx, "LB-01", "wearable", T0, node_id=0xA1B2_C3D4, hw_version="rev-a")
        await personal.cambiar_node_id(tx, "LB-01", 0xA1B2_C3D4, t(1))  # mismo: no cambia nada
        await personal.cambiar_node_id(tx, "LB-01", 0x0BAD_CAFE, t(2))
    d = await personal.dispositivo_por_node_id(bd.lector, 0x0BAD_CAFE)
    assert d is not None and d.id == "LB-01"
    assert await personal.dispositivo_por_node_id(bd.lector, 0xA1B2_C3D4) is None
    h = await personal.historial_node_id(bd.lector, "LB-01")
    assert [(x.node_id, x.desde, x.hasta) for x in h] == [(0xA1B2_C3D4, T0, t(2)), (0x0BAD_CAFE, t(2), None)]


async def test_d27_dos_equipos_no_comparten_node_id(bd):
    async with bd.escribir() as tx:
        await personal.registrar_dispositivo(tx, "LB-01", "wearable", T0, node_id=7)
        await personal.registrar_dispositivo(tx, "LB-02", "wearable", T0)
    with pytest.raises(ErrorDatos, match="ya lo usa"):
        async with bd.escribir() as tx:
            await personal.cambiar_node_id(tx, "LB-02", 7, t(1))


async def test_tipo_de_dispositivo_segun_b3(bd):
    async with bd.escribir() as tx:
        for i, tipo in enumerate(("wearable", "rit", "repetidor", "gateway")):
            await personal.registrar_dispositivo(tx, f"EQ-{i}", tipo, T0)
    with pytest.raises(ErrorDatos, match="tipo de dispositivo"):
        async with bd.escribir() as tx:
            await personal.registrar_dispositivo(tx, "EQ-9", "infraestructura", T0)


# --- Incidente ----------------------------------------------------------------------------


async def test_a4_un_solo_incidente_abierto(bd):
    inc = await _incidente(bd)
    with pytest.raises(ErrorDatos, match="ya hay un incidente abierto"):
        await _incidente(bd)
    with pytest.raises(ErrorDatos, match="UNIQUE"):  # también lo impide el esquema
        async with bd.escribir() as tx:
            await tx.execute(
                "INSERT INTO incidente (nombre, tipo, inicio, modo_sombra, t_zona_min, t_rastro) "
                "VALUES ('Otro', 'forestal', '2026-11-30T12:00:00.000-03:00', 1, 60, '30m')"
            )
    assert (await incidentes.abierto(bd.lector)).id == inc


async def test_a3_modo_sombra_se_fija_al_abrir_y_no_cambia(bd):
    inc = await _incidente(bd, modo_sombra=True)
    assert (await incidentes.obtener(bd.lector, inc)).modo_sombra is True
    with pytest.raises(ErrorDatos, match="modo_sombra no cambia"):
        async with bd.escribir() as tx:
            await tx.execute("UPDATE incidente SET modo_sombra = 0 WHERE id = ?", (inc,))
    async with bd.escribir() as tx:
        await incidentes.cambiar_parametros(tx, inc, ts=t(30), perfil="ci", t_zona_min=90, t_rastro="1h")
    i = await incidentes.obtener(bd.lector, inc)
    assert (i.modo_sombra, i.t_zona_min, i.t_rastro) == (True, 90, "1h")
    (ultima,) = [e for e in await bitacora.listar(bd.lector, inc) if e.tipo == TipoBitacora.INCIDENTE_PARAMETROS]
    assert ultima.detalle == {"antes": {"t_zona_min": 120, "t_rastro": "30m"}, "despues": {"t_zona_min": 90, "t_rastro": "1h"}}


async def test_cerrar_incidente_cierra_asignaciones_y_cuadrillas(bd):
    inc = await _incidente(bd)
    b = await _bomberos_con_equipo(bd, inc, 2)
    async with bd.escribir() as tx:
        await cuadrillas.crear(tx, incidente_id=inc, nombre="C1", miembros=b, ts=t(5), perfil="ci")
        await incidentes.cerrar(tx, inc, ts=t(300), perfil="ci")
    assert await incidentes.abierto(bd.lector) is None
    assert (await incidentes.obtener(bd.lector, inc)).fin == t(300)
    assert all(a.hasta == t(300) for a in await incidentes.asignaciones(bd.lector, inc))
    assert await cuadrillas.vigentes(bd.lector, inc) == []
    assert all(m.hasta == t(300) for m in await cuadrillas.historial_bombero(bd.lector, b[0]))
    with pytest.raises(ErrorDatos, match="está cerrado"):
        async with bd.escribir() as tx:
            await incidentes.asignar(tx, incidente_id=inc, bombero_id=b[0], dispositivo_id="LB-01", ts=t(301), perfil="ci")
    # Después de cerrar se puede abrir otro.
    async with bd.escribir() as tx:
        await incidentes.abrir(
            tx, nombre="Entrenamiento", tipo="entrenamiento", modo_sombra=False, t_zona_min=60, t_rastro="1h", ts=t(400), perfil="ci"
        )


# --- Asignación (D41) ---------------------------------------------------------------------


async def test_d41_una_asignacion_abierta_por_dispositivo_y_reasignar_conserva_historial(bd):
    inc = await _incidente(bd)
    rojas, soto = await _bomberos_con_equipo(bd, inc, 2)
    # D63: el equipo de otro bombero no se toma en silencio, y un bombero no tiene dos equipos.
    with pytest.raises(ErrorDatos, match="desenlázalo antes"):
        async with bd.escribir() as tx:
            await incidentes.asignar(tx, incidente_id=inc, bombero_id=soto, dispositivo_id="LB-01", ts=t(10), perfil="ci")
    # El wearable LB-01 se enlazó con la persona equivocada: se desenlaza y pasa a A. Pérez.
    async with bd.escribir() as tx:
        await incidentes.desenlazar(tx, inc, "LB-01", motivo="error_de_enlace", ts=t(10), perfil="ayudante_general")
        perez = await personal.crear_bombero(tx, "A. Pérez")
        await incidentes.asignar(tx, incidente_id=inc, bombero_id=perez, dispositivo_id="LB-01", ts=t(10), perfil="ayudante_general")
    lb01 = [a for a in await incidentes.asignaciones(bd.lector, inc) if a.dispositivo_id == "LB-01"]
    assert [(a.bombero_id, a.desde, a.hasta) for a in lb01] == [(rojas, t(1), t(10)), (perez, t(10), None)]
    assert (await incidentes.asignacion_abierta(bd.lector, inc, "LB-01")).bombero_id == perez
    # El esquema impide dos asignaciones abiertas del mismo equipo en el incidente.
    with pytest.raises(ErrorDatos, match="UNIQUE"):
        async with bd.escribir() as tx:
            await tx.execute(
                "INSERT INTO asignacion (incidente_id, bombero_id, dispositivo_id, desde) VALUES (?, ?, 'LB-01', ?)",
                (inc, rojas, tiempo.a_texto(t(11))),
            )


# --- Alarmas (D31) ------------------------------------------------------------------------


async def _mayday(bd) -> tuple[int, int]:
    inc = await _incidente(bd)
    await _bomberos_con_equipo(bd, inc, 2)
    async with bd.escribir() as tx:
        alarma = await mayday(tx, incidente_id=inc, node_id=0xA000_0001, ts=t(190))
    return inc, alarma


async def test_sis_con_09_reconocer_registra_hora_y_perfil_y_no_cierra(bd):
    inc, alarma = await _mayday(bd)
    async with bd.escribir() as tx:
        assert await alarmas.reconocer(tx, alarma, ts=t(190.5), perfil="ayudante_general") is True
        assert await alarmas.reconocer(tx, alarma, ts=t(191), perfil="ci") is False  # se conserva el primero
    a = await alarmas.obtener(bd.lector, alarma)
    assert (a.ts_ack, a.ack_por) == (t(190.5), "ayudante_general")
    assert a.abierta and a.ts_cierre is None
    assert [x.id for x in await alarmas.abiertas(bd.lector)] == [alarma]
    (e,) = [e for e in await bitacora.listar(bd.lector, inc) if e.tipo == TipoBitacora.ALARMA_RECONOCIDA]
    assert (e.ts, e.perfil) == (t(190.5), "ayudante_general")


async def test_sis_con_10_cancelacion_del_bombero_no_cierra(bd):
    inc, alarma = await _mayday(bd)
    async with bd.escribir() as tx:
        await alarmas.reconocer(tx, alarma, ts=t(190.5), perfil="ci")
        # D31: el bombero puede cancelar también después del reconocimiento.
        r = await alarmas.registrar_cancelacion(tx, node_id=0xA000_0001, mayday_id=MAYDAY_ID, ts=t(191))
        assert r == (alarma, ResultadoCancelacion.CANCELADA)
        r = await alarmas.registrar_cancelacion(tx, node_id=0xA000_0001, mayday_id=MAYDAY_ID, ts=t(192))
        assert r == (alarma, ResultadoCancelacion.YA_CANCELADA)  # reintento de radio
    a = await alarmas.obtener(bd.lector, alarma)
    assert (a.ts_cancelacion, a.cancelado_por) == (t(191), 0xA000_0001)
    assert (a.node_id, a.dispositivo_id) == (0xA000_0001, "LB-02")
    assert a.abierta
    assert [x.id for x in await alarmas.abiertas(bd.lector)] == [alarma]


@pytest.mark.parametrize("desde", ["activa", "reconocida", "cancelada"])
async def test_sis_con_11_cierre_exige_confirmado_por(bd, desde):
    inc, alarma = await _mayday(bd)
    async with bd.escribir() as tx:
        if desde == "reconocida":
            await alarmas.reconocer(tx, alarma, ts=t(190.5), perfil="ci")
        if desde == "cancelada":
            await alarmas.registrar_cancelacion(tx, node_id=0xA000_0001, mayday_id=MAYDAY_ID, ts=t(191))
    with pytest.raises(ErrorDatos, match="exige un texto"):
        async with bd.escribir() as tx:
            await alarmas.cerrar(tx, alarma, confirmado_por="otro", confirmado_texto="   ", ts=t(195), perfil="ci")
    with pytest.raises(ErrorDatos, match="Confirmado por"):
        async with bd.escribir() as tx:
            await alarmas.cerrar(tx, alarma, confirmado_por="por_telefono", ts=t(195), perfil="ci")
    assert (await alarmas.obtener(bd.lector, alarma)).abierta

    async with bd.escribir() as tx:
        await alarmas.cerrar(
            tx, alarma, confirmado_por=ConfirmadoPor.OTRO, confirmado_texto="Lo vio el jefe de la C2", ts=t(195), perfil="operador_rf"
        )
    a = await alarmas.obtener(bd.lector, alarma)
    assert (a.ts_cierre, a.cierre_por, a.confirmado_por, a.confirmado_texto) == (
        t(195), "operador_rf", "otro", "Lo vio el jefe de la C2"
    )
    assert await alarmas.abiertas(bd.lector) == []
    (e,) = [e for e in await bitacora.listar(bd.lector, inc) if e.tipo == TipoBitacora.ALARMA_CERRADA]
    assert (e.ts, e.perfil, e.detalle["confirmado_por"]) == (t(195), "operador_rf", "otro")
    with pytest.raises(ErrorDatos, match="ya está cerrada"):
        async with bd.escribir() as tx:
            await alarmas.cerrar(tx, alarma, confirmado_por="visual", ts=t(196), perfil="ci")


async def test_sis_con_11_el_esquema_impide_cerrar_sin_confirmado_por(bd):
    _, alarma = await _mayday(bd)
    for sql in (
        "UPDATE alarma SET ts_cierre = '2026-11-30T14:40:00.000-03:00', cierre_por = 'ci' WHERE id = ?",
        "UPDATE alarma SET ts_cierre = '2026-11-30T14:40:00.000-03:00', cierre_por = 'ci', "
        "confirmado_por = 'otro' WHERE id = ?",
        "UPDATE alarma SET ts_ack = '2026-11-30T14:40:00.000-03:00' WHERE id = ?",  # sin perfil
    ):
        with pytest.raises(ErrorDatos, match="CHECK"):
            async with bd.escribir() as tx:
                await tx.execute(sql, (alarma,))


# --- Cuadrillas (SW-ASG-01, 03, 04) -------------------------------------------------------


async def test_sw_asg_01_cuadrilla_con_lider_primero_y_tarea_libre(bd):
    inc = await _incidente(bd)
    rojas, soto, mendoza = await _bomberos_con_equipo(bd, inc, 3)
    async with bd.escribir() as tx:
        c1 = await cuadrillas.crear(
            tx,
            incidente_id=inc,
            nombre="C1",
            miembros=[soto, mendoza, rojas],
            lider_bombero_id=rojas,
            tarea="Línea de contención norte",
            ts=t(14),
            perfil="ci",
        )
    (v,) = await cuadrillas.vigentes(bd.lector, inc)
    assert v.cuadrilla.id == c1
    assert v.miembros == [rojas, soto, mendoza]  # líder primero (SW-UI-06)
    assert v.tarea == "Línea de contención norte"


async def test_sw_asg_01_lider_debe_ser_integrante(bd):
    inc = await _incidente(bd)
    rojas, soto, _ = await _bomberos_con_equipo(bd, inc, 3)
    with pytest.raises(ErrorDatos, match="el líder debe ser integrante"):
        async with bd.escribir() as tx:
            await cuadrillas.crear(tx, incidente_id=inc, nombre="C1", miembros=[soto], lider_bombero_id=rojas, ts=t(14), perfil="ci")
    assert await cuadrillas.vigentes(bd.lector, inc) == []  # la transacción se deshizo entera


async def test_sw_asg_03_cambio_de_cuadrilla_conserva_historial(bd):
    inc = await _incidente(bd)
    rojas, soto, mendoza = await _bomberos_con_equipo(bd, inc, 3)
    async with bd.escribir() as tx:
        c1 = await cuadrillas.crear(tx, incidente_id=inc, nombre="C1", miembros=[rojas, soto], lider_bombero_id=rojas, ts=t(14), perfil="ci")
        c2 = await cuadrillas.crear(tx, incidente_id=inc, nombre="C2", miembros=[mendoza], ts=t(15), perfil="ci")
        await cuadrillas.agregar_miembro(tx, c2, rojas, ts=t(60), perfil="ayudante_general")
    h = await cuadrillas.historial_bombero(bd.lector, rojas)
    assert [(m.cuadrilla_id, m.desde, m.hasta) for m in h] == [(c1, t(14), t(60)), (c2, t(60), None)]
    vig = {v.cuadrilla.id: v for v in await cuadrillas.vigentes(bd.lector, inc)}
    assert vig[c1].miembros == [soto]
    assert vig[c1].cuadrilla.lider_bombero_id is None  # el líder salió
    assert vig[c2].miembros == [mendoza, rojas]
    with pytest.raises(ErrorDatos, match="UNIQUE"):  # el esquema impide estar en dos a la vez
        async with bd.escribir() as tx:
            await tx.execute(
                "INSERT INTO miembro_cuadrilla (cuadrilla_id, bombero_id, desde) VALUES (?, ?, ?)",
                (c1, rojas, tiempo.a_texto(t(61))),
            )


async def test_sw_asg_04_bitacora_registra_hora_y_perfil_de_cada_cambio(bd):
    inc = await _incidente(bd)
    rojas, soto, mendoza = await _bomberos_con_equipo(bd, inc, 3)
    async with bd.escribir() as tx:
        c1 = await cuadrillas.crear(tx, incidente_id=inc, nombre="C1", miembros=[rojas, soto], ts=t(14), perfil="ci")
    pasos = [
        (lambda tx: cuadrillas.cambiar_lider(tx, c1, soto, ts=t(20), perfil="ayudante_general"), TipoBitacora.LIDER_CAMBIADO),
        (lambda tx: cuadrillas.cambiar_tarea(tx, c1, "Liquidación quebrada este", ts=t(21), perfil="operador_rf"), TipoBitacora.TAREA_CAMBIADA),
        (lambda tx: cuadrillas.agregar_miembro(tx, c1, mendoza, ts=t(22), perfil="ci"), TipoBitacora.MIEMBRO_AGREGADO),
        (lambda tx: cuadrillas.retirar_miembro(tx, c1, rojas, ts=t(23), perfil="ayudante_general"), TipoBitacora.MIEMBRO_RETIRADO),
        (lambda tx: cuadrillas.disolver(tx, c1, ts=t(24), perfil="ci"), TipoBitacora.CUADRILLA_DISUELTA),
    ]
    for i, (paso, tipo) in enumerate(pasos):
        async with bd.escribir() as tx:
            await paso(tx)
        ultima = (await bitacora.listar(bd.lector, inc))[-1]
        assert ultima.tipo == tipo
        assert ultima.ts == t(20 + i)
        assert ultima.perfil in set(Perfil)
    assert [x.texto for x in await cuadrillas.tareas(bd.lector, c1)] == ["Liquidación quebrada este"]
    tipos = [e.tipo for e in await bitacora.listar(bd.lector, inc)]
    assert tipos[0] == TipoBitacora.INCIDENTE_ABIERTO
    assert tipos.count(TipoBitacora.ASIGNACION_ABIERTA) == 3


async def test_bitacora_rechaza_perfil_desconocido_y_no_se_modifica(bd):
    inc = await _incidente(bd)
    with pytest.raises(ErrorDatos, match="perfil desconocido"):
        async with bd.escribir() as tx:
            await cuadrillas.crear(tx, incidente_id=inc, nombre="C1", ts=t(1), perfil="admin")
    with pytest.raises(ErrorDatos, match="no se modifica"):
        async with bd.escribir() as tx:
            await tx.execute("UPDATE bitacora SET perfil = 'ci'")


async def test_sw_asg_02_texto_libre_con_acentos_sin_datos_previos(bd):
    # Nombre, tarea y unidad se escriben en el momento; Svelte los escapa al mostrarlos (A19).
    inc = await _incidente(bd)
    async with bd.escribir() as tx:
        b = await personal.crear_bombero(tx, "  Ñ. Muñoz <b>  ")
        c = await cuadrillas.crear(
            tx, incidente_id=inc, nombre="C3 · Quebrada", miembros=[b], tarea="Enfriar borde \"sur\"", unidad_sci="Div. Ñ", ts=t(5), perfil="ci"
        )
    assert (await personal.obtener_bombero(bd.lector, b)).nombre == "Ñ. Muñoz <b>"
    (v,) = await cuadrillas.vigentes(bd.lector, inc)
    assert (v.cuadrilla.id, v.cuadrilla.unidad_sci, v.tarea) == (c, "Div. Ñ", 'Enfriar borde "sur"')
    with pytest.raises(ErrorDatos, match="no puede quedar vacío"):
        async with bd.escribir() as tx:
            await personal.crear_bombero(tx, "   ")


# --- Nodo no identificado (D47) -----------------------------------------------------------

DESCONOCIDO = 0x0BAD_CAFE


async def test_d47_paquete_de_nodo_no_identificado_se_guarda_sin_equipo(bd):
    inc = await _incidente(bd)
    async with bd.escribir() as tx:
        await eventos.guardar(tx, EventoNuevo(node_id=DESCONOCIDO, tipo="pos", incidente_id=inc, ts_rx=t(5), lat=-33.04, lon=-71.62, rssi=-110, snr=-3.5, hops=2))
        await eventos.guardar(tx, EventoNuevo(node_id=DESCONOCIDO, tipo="latido", incidente_id=inc, ts_rx=t(6)))
    evs = await eventos.listar(bd.lector, node_id=DESCONOCIDO)
    assert [(e.dispositivo_id, e.rssi) for e in evs] == [(None, -110), (None, None)]
    (n,) = await personal.nodos_no_identificados(bd.lector)
    assert (n.node_id, n.primer_paquete, n.ultimo_paquete, n.paquetes, n.alarmas_abiertas) == (DESCONOCIDO, t(5), t(6), 2, 0)


async def test_d47_mayday_de_nodo_no_identificado_se_acepta(bd):
    inc = await _incidente(bd)
    async with bd.escribir() as tx:
        await eventos.guardar(tx, EventoNuevo(node_id=DESCONOCIDO, tipo="mayday", incidente_id=inc, ts_rx=t(5)))
        alarma = await mayday(tx, incidente_id=inc, node_id=DESCONOCIDO, ts=t(5))
        # Reconocer y cerrar no esperan a la identificación: la prioridad es la persona.
        await alarmas.reconocer(tx, alarma, ts=t(5.5), perfil="ci")
    (a,) = await alarmas.abiertas(bd.lector)
    assert (a.id, a.node_id, a.dispositivo_id, a.ts_ack) == (alarma, DESCONOCIDO, None, t(5.5))
    assert (await personal.nodos_no_identificados(bd.lector))[0].alarmas_abiertas == 1


async def test_d47_identificar_como_equipo_nuevo(bd):
    inc = await _incidente(bd)
    async with bd.escribir() as tx:
        await eventos.guardar(tx, EventoNuevo(node_id=DESCONOCIDO, tipo="pos", incidente_id=inc, ts_rx=t(5), lat=-33.04, lon=-71.62))
        alarma = await mayday(tx, incidente_id=inc, node_id=DESCONOCIDO, ts=t(6))
    with pytest.raises(ErrorDatos, match="indica su tipo"):
        async with bd.escribir() as tx:
            await personal.identificar_nodo(tx, DESCONOCIDO, "LB-30", ts=t(10), perfil="ci")
    async with bd.escribir() as tx:
        await personal.identificar_nodo(tx, DESCONOCIDO, "LB-30", tipo="wearable", ts=t(10), perfil="operador_rf")

    assert (await personal.obtener_dispositivo(bd.lector, "LB-30")).node_id == DESCONOCIDO
    assert all(e.dispositivo_id == "LB-30" for e in await eventos.listar(bd.lector, node_id=DESCONOCIDO))
    assert (await alarmas.obtener(bd.lector, alarma)).dispositivo_id == "LB-30"
    (h,) = await personal.historial_node_id(bd.lector, "LB-30")
    assert (h.node_id, h.desde, h.hasta) == (DESCONOCIDO, t(5), None)  # desde el primer paquete
    assert await personal.nodos_no_identificados(bd.lector) == []
    e = (await bitacora.listar(bd.lector, inc))[-1]
    assert (e.tipo, e.ts, e.perfil) == (TipoBitacora.NODO_IDENTIFICADO, t(10), "operador_rf")
    assert e.detalle == {"node_id": DESCONOCIDO, "dispositivo_id": "LB-30", "equipo_nuevo": True, "eventos": 1, "alarmas": 1}
    # Lo que llegue después ya entra con su equipo.
    async with bd.escribir() as tx:
        await eventos.guardar(tx, EventoNuevo(node_id=DESCONOCIDO, tipo="latido", incidente_id=inc, ts_rx=t(11)))
    assert (await eventos.listar(bd.lector, node_id=DESCONOCIDO))[-1].dispositivo_id == "LB-30"


async def test_d47_identificar_equipo_registrado_que_cambio_de_node_id(bd):
    # D27: al actualizar el firmware, un equipo puede aparecer con otro node_id.
    inc = await _incidente(bd)
    await _bomberos_con_equipo(bd, inc, 1)  # LB-01 con node_id 0xA0000000
    async with bd.escribir() as tx:
        await eventos.guardar(tx, EventoNuevo(node_id=DESCONOCIDO, tipo="latido", incidente_id=inc, ts_rx=t(30)))
    with pytest.raises(ErrorDatos, match="no se cambian su tipo"):
        async with bd.escribir() as tx:
            await personal.identificar_nodo(tx, DESCONOCIDO, "LB-01", tipo="repetidor", ts=t(31), perfil="ci")
    async with bd.escribir() as tx:
        await personal.identificar_nodo(tx, DESCONOCIDO, "LB-01", ts=t(31), perfil="ci")
    h = await personal.historial_node_id(bd.lector, "LB-01")
    assert [(x.node_id, x.desde, x.hasta) for x in h] == [(0xA000_0000, T0, t(30)), (DESCONOCIDO, t(30), None)]
    # Su asignación sigue vigente: el bombero no cambió, solo el número de nodo.
    assert (await incidentes.asignacion_abierta(bd.lector, inc, "LB-01")) is not None
    with pytest.raises(ErrorDatos, match="ya corresponde a un equipo"):
        async with bd.escribir() as tx:
            await personal.identificar_nodo(tx, DESCONOCIDO, "LB-02", tipo="wearable", ts=t(32), perfil="ci")


async def test_d47_evento_solo_completa_el_equipo_una_vez(bd):
    async with bd.escribir() as tx:
        await personal.registrar_dispositivo(tx, "LB-01", "wearable", T0, node_id=1)
        await eventos.guardar(tx, EventoNuevo(node_id=DESCONOCIDO, tipo="latido", ts_rx=T0))
        await eventos.guardar(tx, EventoNuevo(node_id=1, tipo="latido", ts_rx=T0))
    for sql in (
        "UPDATE evento SET dispositivo_id = 'LB-01' WHERE node_id = 1",  # ya tenía equipo
        f"UPDATE evento SET node_id = 1 WHERE node_id = {DESCONOCIDO}",  # dato recibido
        f"UPDATE evento SET dispositivo_id = 'LB-01', rssi = -1 WHERE node_id = {DESCONOCIDO}",
    ):
        with pytest.raises(ErrorDatos, match="no se modifica"):
            async with bd.escribir() as tx:
                await tx.execute(sql)


# --- Mayday sin incidente (D48) y cierre del incidente (D49) ------------------------------


async def test_d48_mayday_sin_incidente_abierto_se_acepta(bd):
    async with bd.escribir() as tx:
        await personal.registrar_dispositivo(tx, "LB-01", "wearable", T0, node_id=1)
        await eventos.guardar(tx, EventoNuevo(node_id=1, tipo="mayday", ts_rx=T0))
        alarma = await mayday(tx, node_id=1, ts=T0)
    (a,) = await alarmas.abiertas(bd.lector)
    assert (a.id, a.incidente_id, a.dispositivo_id) == (alarma, None, "LB-01")
    # Se gestiona igual: reconocer y cerrar sin incidente (la bitácora queda sin incidente).
    async with bd.escribir() as tx:
        await alarmas.reconocer(tx, alarma, ts=t(1), perfil="ci")
        await alarmas.cerrar(tx, alarma, confirmado_por="radiofrecuencia", ts=t(2), perfil="ci")
    assert await alarmas.abiertas(bd.lector) == []


@pytest.mark.parametrize("estado", ["activa", "reconocida", "cancelada", "sin_incidente"])
async def test_d49_no_se_cierra_el_incidente_con_maydays_sin_cerrar(bd, estado):
    inc = await _incidente(bd)
    await _bomberos_con_equipo(bd, inc, 1)
    async with bd.escribir() as tx:
        alarma = await mayday(tx, incidente_id=None if estado == "sin_incidente" else inc, node_id=0xA000_0000, ts=t(10))
        if estado == "reconocida":
            await alarmas.reconocer(tx, alarma, ts=t(11), perfil="ci")
        if estado == "cancelada":
            await alarmas.registrar_cancelacion(tx, node_id=0xA000_0000, mayday_id=MAYDAY_ID, ts=t(11))
    with pytest.raises(ErrorDatos, match="maydays sin cerrar"):
        async with bd.escribir() as tx:
            await incidentes.cerrar(tx, inc, ts=t(60), perfil="ci")
    assert (await incidentes.abierto(bd.lector)).id == inc  # nada cambió
    async with bd.escribir() as tx:
        await alarmas.cerrar(tx, alarma, confirmado_por="visual", ts=t(59), perfil="ci")
        await incidentes.cerrar(tx, inc, ts=t(60), perfil="ci")
    assert await incidentes.abierto(bd.lector) is None


async def test_d49_el_esquema_impide_cerrar_el_incidente_con_maydays_sin_cerrar(bd):
    inc = await _incidente(bd)
    await _bomberos_con_equipo(bd, inc, 1)
    async with bd.escribir() as tx:
        await mayday(tx, incidente_id=inc, node_id=0xA000_0000, ts=t(10))
    with pytest.raises(ErrorDatos, match="D49"):
        async with bd.escribir() as tx:
            await tx.execute("UPDATE incidente SET fin = '2026-11-30T15:00:00.000-03:00' WHERE id = ?", (inc,))


# --- Id del mayday y sus cuatro reglas (D50) ----------------------------------------------


async def test_d50_regla_1_y_2_copias_del_mismo_mayday_no_crean_otra_alarma(bd):
    inc = await _incidente(bd)
    await _bomberos_con_equipo(bd, inc, 1)
    async with bd.escribir() as tx:
        r1 = await alarmas.registrar_mayday(tx, node_id=0xA000_0000, mayday_id=0x1234_5678, ts=t(10), incidente_id=inc)
        # Reintento de Meshtastic, repetición cada T_latido y difusión de respaldo (D28): misma clave.
        r2 = await alarmas.registrar_mayday(tx, node_id=0xA000_0000, mayday_id=0x1234_5678, ts=t(10.1), incidente_id=inc)
        r3 = await alarmas.registrar_mayday(tx, node_id=0xA000_0000, mayday_id=0x1234_5678, ts=t(11), incidente_id=inc)
    assert r1.nueva and not r2.nueva and not r3.nueva
    assert r1.alarma_id == r2.alarma_id == r3.alarma_id
    (a,) = await alarmas.abiertas(bd.lector)
    assert (a.mayday_id, a.ts_inicio, a.dispositivo_id) == (0x1234_5678, t(10), "LB-01")  # hora de la primera copia


async def test_d50_regla_2_una_copia_tardia_no_reabre_un_mayday_cerrado(bd):
    inc = await _incidente(bd)
    await _bomberos_con_equipo(bd, inc, 1)
    async with bd.escribir() as tx:
        alarma = await mayday(tx, node_id=0xA000_0000, ts=t(10), incidente_id=inc)
        await alarmas.cerrar(tx, alarma, confirmado_por="radiofrecuencia", ts=t(12), perfil="ci")
        r = await alarmas.registrar_mayday(tx, node_id=0xA000_0000, mayday_id=MAYDAY_ID, ts=t(13), incidente_id=inc)
    assert (r.alarma_id, r.nueva) == (alarma, False)
    assert await alarmas.abiertas(bd.lector) == []


async def test_d50_regla_3_una_cancelacion_atrasada_no_toca_un_mayday_nuevo(bd):
    # El caso grave: el bombero cancela el mayday A y después activa B por una emergencia real.
    # Una copia atrasada de la cancelación de A no puede cancelar B.
    inc = await _incidente(bd)
    await _bomberos_con_equipo(bd, inc, 1)
    nodo, a_id, b_id = 0xA000_0000, 0xAAAA_0001, 0xBBBB_0002
    async with bd.escribir() as tx:
        a = await mayday(tx, node_id=nodo, mayday_id=a_id, ts=t(10), incidente_id=inc)
        assert await alarmas.registrar_cancelacion(tx, node_id=nodo, mayday_id=a_id, ts=t(10.2), incidente_id=inc) == (
            a, ResultadoCancelacion.CANCELADA
        )
        b = await mayday(tx, node_id=nodo, mayday_id=b_id, ts=t(20), incidente_id=inc)
        assert await alarmas.registrar_cancelacion(tx, node_id=nodo, mayday_id=a_id, ts=t(20.5), incidente_id=inc) == (
            a, ResultadoCancelacion.YA_CANCELADA
        )
    alarma_b = await alarmas.obtener(bd.lector, b)
    assert alarma_b.ts_cancelacion is None and alarma_b.abierta
    assert [x.id for x in await alarmas.abiertas(bd.lector)] == [a, b]  # A sigue abierta hasta su cierre (D31)
    # Con A cerrada, otra copia de su cancelación no cambia nada.
    async with bd.escribir() as tx:
        await alarmas.cerrar(tx, a, confirmado_por="companero", ts=t(21), perfil="ci")
        assert await alarmas.registrar_cancelacion(tx, node_id=nodo, mayday_id=a_id, ts=t(22), incidente_id=inc) == (
            a, ResultadoCancelacion.YA_CERRADA
        )
    assert (await alarmas.obtener(bd.lector, a)).ts_cancelacion == t(10.2)


async def test_d50_regla_4_cancelacion_de_un_mayday_que_nunca_llego(bd):
    inc = await _incidente(bd)
    await _bomberos_con_equipo(bd, inc, 1)
    async with bd.escribir() as tx:
        alarma, r = await alarmas.registrar_cancelacion(tx, node_id=0xA000_0000, mayday_id=0xC0FF_EE00, ts=t(30), incidente_id=inc)
        assert r is ResultadoCancelacion.SIN_MAYDAY
        # Si después llega una copia del mayday, es la misma alarma (regla 2): no vuelve a "activa".
        copia = await alarmas.registrar_mayday(tx, node_id=0xA000_0000, mayday_id=0xC0FF_EE00, ts=t(30.5), incidente_id=inc)
        assert (copia.alarma_id, copia.nueva) == (alarma, False)
    a = await alarmas.obtener(bd.lector, alarma)
    assert (a.ts_inicio, a.ts_cancelacion, a.cancelado_por, a.dispositivo_id) == (t(30), t(30), 0xA000_0000, "LB-01")
    assert a.abierta  # el CI la cierra con "Confirmado por" (D31)
    with pytest.raises(ErrorDatos, match="maydays sin cerrar"):  # y bloquea el cierre del incidente (D49)
        async with bd.escribir() as tx:
            await incidentes.cerrar(tx, inc, ts=t(60), perfil="ci")


async def test_d50_la_misma_clave_en_otro_nodo_es_otro_mayday(bd):
    async with bd.escribir() as tx:
        r1 = await alarmas.registrar_mayday(tx, node_id=1, mayday_id=7, ts=T0)
        r2 = await alarmas.registrar_mayday(tx, node_id=2, mayday_id=7, ts=T0)
    assert r1.nueva and r2.nueva and r1.alarma_id != r2.alarma_id
    with pytest.raises(ErrorDatos, match="UNIQUE"):
        async with bd.escribir() as tx:
            await tx.execute(
                "INSERT INTO alarma (node_id, mayday_id, tipo, ts_inicio) VALUES (1, 7, 'mayday', '2026-11-30T11:20:00.000-03:00')"
            )


async def test_sis_dat_03_guardar_lote_equivale_a_guardar_uno_por_uno(bd):
    # La ingesta guarda en lotes; cada fila debe quedar igual que con `guardar`, con el equipo
    # buscado por node_id y vacío si el nodo no está registrado (D47).
    async with bd.escribir() as tx:
        await personal.registrar_dispositivo(tx, "LB-06", "wearable", T0, node_id=0xA1B2_C3D6)
    lote = [
        EventoNuevo(node_id=0xA1B2_C3D6, tipo=TipoEvento.POS, ts_rx=t(1), ts_tx=t(0.9), lat=-33.04, lon=-71.62,
                    alt_m=412.0, rssi=-97, snr=6.25, hops=1),
        EventoNuevo(node_id=0x0BAD_CAFE, tipo=TipoEvento.TELEMETRIA, ts_rx=t(2), bat_pct=55, temp_c=31.5,
                    extra={"channel_utilization": 14.2}),
    ]
    async with bd.escribir() as tx:
        for e in lote:
            await eventos.guardar(tx, e)
        await eventos.guardar_lote(tx, lote)
    uno_a_uno, por_lote = (await eventos.listar(bd.lector))[:2], (await eventos.listar(bd.lector))[2:]
    sin_id = [{k: v for k, v in vars(e).items() if k != "id"} for e in uno_a_uno]
    assert sin_id == [{k: v for k, v in vars(e).items() if k != "id"} for e in por_lote]
    assert [e.dispositivo_id for e in por_lote] == ["LB-06", None]
    with pytest.raises(ErrorDatos, match="tipo de evento"):
        async with bd.escribir() as tx:
            await eventos.guardar_lote(tx, [replace(lote[0], tipo="acceso")])
