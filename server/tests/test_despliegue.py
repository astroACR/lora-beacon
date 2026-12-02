"""Despliegue de cuadrillas (D56, D58), orden de la lista (D57) y cuadrillas desplegadas al cerrar
(D59): repositorios, foto y procesador. Reloj inyectado, sin sleep."""

from __future__ import annotations

from datetime import timedelta

import pytest
from conftest import T0, t
from test_procesador import P, PERIODO, Registro, Reloj

from lora_beacon.db import bitacora, cuadrillas, incidentes, personal
from lora_beacon.db.conexion import ErrorDatos
from lora_beacon.db.cuadrillas import CuadrillasDesplegadas
from lora_beacon.db.modelos import TipoBitacora
from lora_beacon.ingest.procesador import Procesador

pytestmark = pytest.mark.anyio

T_ZONA_MIN = 60


async def preparar(bd) -> dict[str, int]:
    """Incidente con T_zona = 60 min y cuatro bomberos enlazados: Rojas, Díaz y Muñoz en C1 (Rojas
    líder) y Soto sin cuadrilla."""
    ids: dict[str, int] = {}
    async with bd.escribir() as tx:
        ids["inc"] = await incidentes.abrir(
            tx, nombre="Forestal · Sector cerro norte", tipo="forestal", modo_sombra=True,
            t_zona_min=T_ZONA_MIN, t_rastro="30m", ts=T0, perfil="ci",
        )
        for i, nombre in enumerate(("P. Rojas", "M. Díaz", "F. Muñoz", "J. Soto"), start=1):
            etiqueta = f"LB-{i:02d}"
            await personal.registrar_dispositivo(tx, etiqueta, "wearable", T0, node_id=0x1B00_0000 + i)
            ids[nombre] = await personal.crear_bombero(tx, nombre)
            await incidentes.asignar(tx, incidente_id=ids["inc"], bombero_id=ids[nombre], dispositivo_id=etiqueta,
                                     ts=T0, perfil="ci")
        ids["C1"] = await cuadrillas.crear(
            tx, incidente_id=ids["inc"], nombre="C1", miembros=[ids["P. Rojas"], ids["M. Díaz"], ids["F. Muñoz"]],
            lider_bombero_id=ids["P. Rojas"], tarea="Línea de contención norte", ts=t(1), perfil="ci",
        )
    return ids


async def _bitacora(bd, inc, tipo):
    return [e for e in await bitacora.listar(bd.lector, inc) if e.tipo == tipo]


# --- D57: orden ------------------------------------------------------------------------------


async def test_d57_una_cuadrilla_nueva_queda_al_final(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        c2 = await cuadrillas.crear(tx, incidente_id=ids["inc"], nombre="C2", ts=t(2), perfil="ci")
        c3 = await cuadrillas.crear(tx, incidente_id=ids["inc"], nombre="C3", ts=t(3), perfil="ci")
    assert [v.cuadrilla.id for v in await cuadrillas.vigentes(bd.lector, ids["inc"])] == [ids["C1"], c2, c3]


async def test_d57_el_ci_reordena_y_queda_en_la_bitacora(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        c2 = await cuadrillas.crear(tx, incidente_id=ids["inc"], nombre="C2", ts=t(2), perfil="ci")
        c3 = await cuadrillas.crear(tx, incidente_id=ids["inc"], nombre="C3", ts=t(3), perfil="ci")
        await cuadrillas.reordenar(tx, ids["inc"], [c3, ids["C1"], c2], ts=t(4), perfil="ayudante_general")
        c4 = await cuadrillas.crear(tx, incidente_id=ids["inc"], nombre="C4", ts=t(5), perfil="ci")
    assert [v.cuadrilla.nombre for v in await cuadrillas.vigentes(bd.lector, ids["inc"])] == ["C3", "C1", "C2", "C4"]
    (e,) = await _bitacora(bd, ids["inc"], TipoBitacora.CUADRILLAS_ORDENADAS)
    assert (e.ts, e.perfil, e.detalle) == (t(4), "ayudante_general", {"antes": [ids["C1"], c2, c3], "despues": [c3, ids["C1"], c2]})
    assert c4


@pytest.mark.parametrize("orden", [[], [1], [1, 1, 2], [1, 2, 99]])
async def test_d57_el_orden_debe_traer_cada_cuadrilla_vigente_una_vez(bd, orden):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        await cuadrillas.crear(tx, incidente_id=ids["inc"], nombre="C2", ts=t(2), perfil="ci")
    with pytest.raises(ErrorDatos, match="una sola vez"):
        async with bd.escribir() as tx:
            await cuadrillas.reordenar(tx, ids["inc"], orden, ts=t(3), perfil="ci")


# --- D56: desplegar y replegar ---------------------------------------------------------------


async def test_d56_desplegar_y_replegar_quedan_con_hora_y_perfil(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        d, _ = await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
    (v,) = await cuadrillas.vigentes(bd.lector, ids["inc"])
    assert v.despliegue is not None and (v.despliegue.id, v.despliegue.desde, v.despliegue.perfil_desde) == (d, t(10), "ci")
    async with bd.escribir() as tx:
        await cuadrillas.replegar(tx, ids["C1"], ts=t(70), perfil="ayudante_general")
    (v,) = await cuadrillas.vigentes(bd.lector, ids["inc"])
    assert v.despliegue is None
    (e,) = await _bitacora(bd, ids["inc"], TipoBitacora.CUADRILLA_DESPLEGADA)
    assert (e.ts, e.perfil, e.detalle["despliegue_id"]) == (t(10), "ci", d)
    (e,) = await _bitacora(bd, ids["inc"], TipoBitacora.CUADRILLA_REPLEGADA)
    assert (e.ts, e.perfil, e.detalle["duracion_s"]) == (t(70), "ayudante_general", 3600)


async def test_d56_no_se_despliega_dos_veces_ni_se_repliega_sin_desplegar(bd):
    ids = await preparar(bd)
    with pytest.raises(ErrorDatos, match="no está desplegada"):
        async with bd.escribir() as tx:
            await cuadrillas.replegar(tx, ids["C1"], ts=t(5), perfil="ci")
    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
    with pytest.raises(ErrorDatos, match="ya está desplegada"):
        async with bd.escribir() as tx:
            await cuadrillas.desplegar(tx, ids["C1"], ts=t(11), perfil="ci")
    with pytest.raises(ErrorDatos, match="anterior al despliegue"):
        async with bd.escribir() as tx:
            await cuadrillas.replegar(tx, ids["C1"], ts=t(9), perfil="ci")


async def test_d58_un_despliegue_cerrado_no_se_modifica(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
        await cuadrillas.replegar(tx, ids["C1"], ts=t(20), perfil="ci")
    with pytest.raises(ErrorDatos, match="no se modifica"):
        async with bd.escribir() as tx:
            await tx.execute("UPDATE despliegue SET hasta = ? WHERE cuadrilla_id = ?", ("2026-11-30T12:00:00.000-03:00", ids["C1"]))


# --- SIS-CON-05: tiempo por bombero y alerta de T_zona (foto) --------------------------------


async def _foto(bd, reloj):
    pr = Procesador(bd, P, reloj, periodo_evaluacion_s=PERIODO)
    await pr.iniciar()
    return pr


def _fila(foto, nombre):
    return next(b for b in foto.bomberos if b.nombre == nombre)


async def test_sis_con_05_tiempo_desde_el_despliegue_o_el_ingreso(bd):
    """D56: el tiempo cuenta desde "Desplegar"; quien se suma a una cuadrilla desplegada, desde que
    entra. Sin cuadrilla o con la cuadrilla replegada, no hay tiempo desplegado."""
    ids = await preparar(bd)
    reloj = Reloj(t(5))
    pr = await _foto(bd, reloj)
    assert all(b.desplegado_desde is None and not b.alerta_t_zona for b in pr.foto.bomberos)

    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
        await cuadrillas.agregar_miembro(tx, ids["C1"], ids["J. Soto"], ts=t(40), perfil="ci")
    reloj.t = t(41)
    foto = await pr.refrescar()
    assert _fila(foto, "P. Rojas").desplegado_desde == t(10)
    assert _fila(foto, "J. Soto").desplegado_desde == t(40)
    (c,) = foto.cuadrillas
    assert c.desplegada_desde == t(10) and c.miembros[0] == ids["P. Rojas"]

    async with bd.escribir() as tx:
        await cuadrillas.replegar(tx, ids["C1"], ts=t(50), perfil="ci")
    reloj.t = t(51)
    foto = await pr.refrescar()
    assert all(b.desplegado_desde is None for b in foto.bomberos)
    assert foto.cuadrillas[0].desplegada_desde is None


async def test_sis_con_05_alerta_al_superar_t_zona_por_bombero(bd):
    """La alerta corre por bombero: Soto, que entró 30 min después, la recibe 30 min más tarde. "Supera"
    es estricto: justo en T_zona todavía no alerta."""
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
        await cuadrillas.agregar_miembro(tx, ids["C1"], ids["J. Soto"], ts=t(40), perfil="ci")
    reloj = Reloj(t(10 + T_ZONA_MIN))
    registro = Registro()
    pr = await _foto(bd, reloj)
    pr.al_cambiar = registro
    assert not _fila(pr.foto, "P. Rojas").alerta_t_zona and not pr.foto.cuadrillas[0].alerta_t_zona

    reloj.avanzar(0.001)
    foto = pr.evaluar()
    assert _fila(foto, "P. Rojas").alerta_t_zona and foto.cuadrillas[0].alerta_t_zona
    assert not _fila(foto, "J. Soto").alerta_t_zona
    assert ("sin_reporte", "sin_reporte+t_zona") in registro.de(f"bombero:{ids['P. Rojas']}:")
    assert ("desplegada", "desplegada+rotar") in registro.de(f"cuadrilla:{ids['C1']}")

    reloj.t = t(40 + T_ZONA_MIN) + timedelta(milliseconds=1)
    assert _fila(pr.evaluar(), "J. Soto").alerta_t_zona


async def test_d58_cada_despliegue_parte_de_cero(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
        await cuadrillas.replegar(tx, ids["C1"], ts=t(10 + T_ZONA_MIN + 5), perfil="ci")  # pasó T_zona
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(100), perfil="ci")
    pr = await _foto(bd, Reloj(t(110)))
    rojas = _fila(pr.foto, "P. Rojas")
    assert rojas.desplegado_desde == t(100) and not rojas.alerta_t_zona
    assert pr.foto.cuadrillas[0].desplegada_desde == t(100)


async def test_sis_con_05_cambiar_t_zona_cambia_la_alerta(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
    reloj = Reloj(t(50))
    pr = await _foto(bd, reloj)
    assert not pr.foto.cuadrillas[0].alerta_t_zona
    async with bd.escribir() as tx:
        await incidentes.cambiar_parametros(tx, ids["inc"], ts=t(50), perfil="ci", t_zona_min=30)
    assert (await pr.refrescar()).cuadrillas[0].alerta_t_zona


# --- D58: registro de despliegues ------------------------------------------------------------


async def test_d58_registro_de_despliegues_con_integrantes_y_tiempo_total(bd):
    ids = await preparar(bd)
    rojas, diaz, munoz, soto = (ids[n] for n in ("P. Rojas", "M. Díaz", "F. Muñoz", "J. Soto"))
    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
        await cuadrillas.retirar_miembro(tx, ids["C1"], munoz, ts=t(30), perfil="ci")  # vuelve al PM
        await cuadrillas.agregar_miembro(tx, ids["C1"], soto, ts=t(40), perfil="ci")  # se suma en terreno
        await cuadrillas.replegar(tx, ids["C1"], ts=t(70), perfil="ci")
        await cuadrillas.cambiar_tarea(tx, ids["C1"], "Liquidación", ts=t(80), perfil="ci")
        await cuadrillas.agregar_miembro(tx, ids["C1"], munoz, ts=t(85), perfil="ci")
        await cuadrillas.retirar_miembro(tx, ids["C1"], diaz, ts=t(88), perfil="ci")  # no sale la 2.ª vez
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(90), perfil="ayudante_general")
    reg = await cuadrillas.registro_despliegues(bd.lector, ids["inc"])
    assert len(reg) == 2

    primero, segundo = reg
    assert (primero.cuadrilla.nombre, primero.tarea, primero.despliegue.desde, primero.despliegue.hasta) == (
        "C1", "Línea de contención norte", t(10), t(70))
    assert primero.duracion_s == 3600
    assert [(i.nombre, i.desde, i.hasta) for i in primero.integrantes] == [
        ("P. Rojas", t(10), t(70)),
        ("M. Díaz", t(10), t(70)),
        ("F. Muñoz", t(10), t(30)),
        ("J. Soto", t(40), t(70)),
    ]
    assert (segundo.tarea, segundo.despliegue.perfil_desde, segundo.duracion_s) == ("Liquidación", "ayudante_general", None)
    assert [(i.bombero_id, i.desde, i.hasta) for i in segundo.integrantes] == [
        (rojas, t(90), None), (soto, t(90), None), (munoz, t(90), None)]


# --- D59: cuadrillas desplegadas al cerrar el incidente o disolver una cuadrilla --------------


async def test_d59_cerrar_el_incidente_con_una_cuadrilla_desplegada_exige_confirmar(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        c2 = await cuadrillas.crear(tx, incidente_id=ids["inc"], nombre="C2", miembros=[ids["J. Soto"]], ts=t(2), perfil="ci")
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
        await cuadrillas.desplegar(tx, c2, ts=t(12), perfil="ci")
    for confirmadas in ([], [ids["C1"]]):
        with pytest.raises(CuadrillasDesplegadas) as e:
            async with bd.escribir() as tx:
                await incidentes.cerrar(tx, ids["inc"], ts=t(200), perfil="ci", replegar=confirmadas)
        assert e.value.cuadrilla_ids == [ids["C1"], c2]
    assert (await incidentes.obtener(bd.lector, ids["inc"])).fin is None  # nada cambió

    async with bd.escribir() as tx:
        await incidentes.cerrar(tx, ids["inc"], ts=t(200), perfil="ayudante_general", replegar=[ids["C1"], c2, 999])
    assert (await incidentes.obtener(bd.lector, ids["inc"])).fin == t(200)
    reg = await cuadrillas.registro_despliegues(bd.lector, ids["inc"])
    assert [(r.despliegue.hasta, r.despliegue.perfil_hasta) for r in reg] == [(t(200), "ayudante_general")] * 2
    assert all(i.hasta == t(200) for r in reg for i in r.integrantes)
    replegadas = await _bitacora(bd, ids["inc"], TipoBitacora.CUADRILLA_REPLEGADA)
    assert [e.detalle["motivo"] for e in replegadas] == ["cierre del incidente"] * 2
    (cierre,) = await _bitacora(bd, ids["inc"], TipoBitacora.INCIDENTE_CERRADO)
    assert cierre.detalle["cuadrillas_replegadas"] == [ids["C1"], c2]


async def test_d59_cerrar_sin_cuadrillas_desplegadas_no_pide_confirmar(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
        await cuadrillas.replegar(tx, ids["C1"], ts=t(20), perfil="ci")
        await incidentes.cerrar(tx, ids["inc"], ts=t(30), perfil="ci")
    assert (await incidentes.obtener(bd.lector, ids["inc"])).fin == t(30)


async def test_d59_disolver_una_cuadrilla_desplegada_exige_confirmar(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
    with pytest.raises(CuadrillasDesplegadas):
        async with bd.escribir() as tx:
            await cuadrillas.disolver(tx, ids["C1"], ts=t(20), perfil="ci")
    async with bd.escribir() as tx:
        await cuadrillas.disolver(tx, ids["C1"], ts=t(20), perfil="ci", replegar=True)
    (r,) = await cuadrillas.registro_despliegues(bd.lector, ids["inc"])
    assert r.despliegue.hasta == t(20)
    (e,) = await _bitacora(bd, ids["inc"], TipoBitacora.CUADRILLA_REPLEGADA)
    assert e.detalle["motivo"] == "cuadrilla disuelta"
