"""Desenlazar y cambiar de equipo (D63): motivo obligatorio, salida de la cuadrilla, rechazo con un
mayday abierto, aviso y confirmación, continuidad al cambiar de equipo y último usuario en la
alarma. Repositorios y foto con reloj inyectado; API con TestClient."""

from __future__ import annotations

import pytest
from conftest import t
from test_api import CI, NODOS, RF, abrir, bitacora, cliente, de_tipo, enlazar, entidades, ev, falla, ok, radio  # noqa: F401
from test_despliegue import _fila, _foto, preparar
from test_procesador import Reloj

from lora_beacon.db import alarmas, cuadrillas, incidentes
from lora_beacon.db.conexion import ErrorDatos
from lora_beacon.db.incidentes import MaydayAbierto
from lora_beacon.db.modelos import TipoBitacora

MAYDAY_ID = 0x5EED_0060


async def _bitacora(bd, inc, tipo):
    from lora_beacon.db import bitacora as b

    return [e for e in await b.listar(bd.lector, inc) if e.tipo == tipo]


# --- Repositorios ----------------------------------------------------------------------------


@pytest.mark.anyio
async def test_d60_desenlazar_saca_de_la_lista_y_de_la_cuadrilla_con_motivo(bd):
    ids = await preparar(bd)  # Rojas (LB-01, líder), Díaz (LB-02) y Muñoz (LB-03) en C1
    async with bd.escribir() as tx:
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
        r = await incidentes.desenlazar(tx, ids["inc"], "LB-01", motivo="sale_del_incidente", detalle="fin de turno",
                                        ts=t(70), perfil="ayudante_general")
    assert r == (ids["P. Rojas"], ids["C1"])
    pr = await _foto(bd, Reloj(t(71)))
    assert "P. Rojas" not in [b.nombre for b in pr.foto.bomberos]
    (c,) = pr.foto.cuadrillas
    assert c.cuadrilla.lider_bombero_id is None and ids["P. Rojas"] not in c.miembros  # salió el líder
    (reg,) = await cuadrillas.registro_despliegues(bd.lector, ids["inc"])
    rojas = next(i for i in reg.integrantes if i.nombre == "P. Rojas")
    assert (rojas.desde, rojas.hasta) == (t(10), t(70))
    (e,) = await _bitacora(bd, ids["inc"], TipoBitacora.ASIGNACION_CERRADA)
    assert (e.perfil, e.detalle["motivo"], e.detalle["detalle"], e.detalle["cuadrilla_id"]) == (
        "ayudante_general", "sale_del_incidente", "fin de turno", ids["C1"])
    (m,) = await _bitacora(bd, ids["inc"], TipoBitacora.MIEMBRO_RETIRADO)
    assert m.detalle["motivo"] == "desenlazado: sale_del_incidente"


@pytest.mark.anyio
@pytest.mark.parametrize("motivo", ["", "se_perdio", None])
async def test_d60_motivo_obligatorio(bd, motivo):
    ids = await preparar(bd)
    with pytest.raises(ErrorDatos, match="motivo"):
        async with bd.escribir() as tx:
            await incidentes.desenlazar(tx, ids["inc"], "LB-01", motivo=motivo, ts=t(5), perfil="ci")


@pytest.mark.anyio
async def test_d60_con_un_mayday_abierto_no_se_desenlaza_ni_se_cambia_el_equipo(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        alarma = (await alarmas.registrar_mayday(tx, node_id=0x1B00_0001, mayday_id=MAYDAY_ID, ts=t(5),
                                                 incidente_id=ids["inc"])).alarma_id
        await alarmas.reconocer(tx, alarma, ts=t(6), perfil="ci")
    for accion in (
        lambda tx: incidentes.desenlazar(tx, ids["inc"], "LB-01", motivo="sale_del_incidente", ts=t(7), perfil="ci"),
        lambda tx: incidentes.cambiar_equipo(tx, ids["inc"], "LB-01", "LB-04", ts=t(7), perfil="ci"),
    ):
        with pytest.raises(MaydayAbierto) as e:
            async with bd.escribir() as tx:
                await accion(tx)
        assert e.value.alarma_ids == [alarma]
    async with bd.escribir() as tx:  # cerrado con "Emergencia superada", ya se puede
        await alarmas.cerrar(tx, alarma, confirmado_por="visual", ts=t(8), perfil="ci")
        await incidentes.desenlazar(tx, ids["inc"], "LB-01", motivo="sale_del_incidente", ts=t(9), perfil="ci")


@pytest.mark.anyio
async def test_d60_cambiar_equipo_conserva_cuadrilla_lider_y_tiempo_desplegado(bd):
    ids = await preparar(bd)  # LB-04 es de Soto: el equipo nuevo debe estar libre
    async with bd.escribir() as tx:
        await incidentes.desenlazar(tx, ids["inc"], "LB-04", motivo="sale_del_incidente", ts=t(2), perfil="ci")
        await cuadrillas.desplegar(tx, ids["C1"], ts=t(10), perfil="ci")
        await incidentes.cambiar_equipo(tx, ids["inc"], "LB-01", "LB-04", ts=t(100), perfil="ci", detalle="batería agotada")
    reloj = Reloj(t(10 + 61))  # T_zona = 60 min
    pr = await _foto(bd, reloj)
    rojas = _fila(pr.foto, "P. Rojas")
    assert (rojas.dispositivo_id, rojas.lider, rojas.cuadrilla) == ("LB-04", True, "C1")
    assert rojas.desplegado_desde == t(10) and rojas.alerta_t_zona  # el tiempo no vuelve a cero
    assert sum(b.nombre == "P. Rojas" for b in pr.foto.bomberos) == 1
    (reg,) = await cuadrillas.registro_despliegues(bd.lector, ids["inc"])
    assert [i.nombre for i in reg.integrantes].count("P. Rojas") == 1  # una sola persona en el registro
    (e,) = await _bitacora(bd, ids["inc"], TipoBitacora.EQUIPO_CAMBIADO)
    assert (e.detalle["antes"], e.detalle["despues"], e.detalle["nombre"], e.detalle["detalle"]) == (
        "LB-01", "LB-04", "P. Rojas", "batería agotada")
    assert not await _bitacora(bd, ids["inc"], TipoBitacora.MIEMBRO_RETIRADO)


@pytest.mark.anyio
async def test_d60_cambiar_equipo_rechaza_un_equipo_ocupado_o_que_no_es_wearable(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        from lora_beacon.db import personal

        await personal.registrar_dispositivo(tx, "REP-01", "repetidor", t(0), node_id=0x1B00_0101)
    for nuevo, mensaje in (("LB-02", "ya está enlazado"), ("REP-01", "solo se enlazan wearables"), ("LB-99", "desconocido")):
        with pytest.raises(ErrorDatos, match=mensaje):
            async with bd.escribir() as tx:
                await incidentes.cambiar_equipo(tx, ids["inc"], "LB-01", nuevo, ts=t(5), perfil="ci")
    with pytest.raises(ErrorDatos, match="usa cambiar_equipo"):
        async with bd.escribir() as tx:
            await incidentes.desenlazar(tx, ids["inc"], "LB-04", motivo="error_de_enlace", ts=t(5), perfil="ci")
            await incidentes.asignar(tx, incidente_id=ids["inc"], bombero_id=ids["P. Rojas"], dispositivo_id="LB-04",
                                     ts=t(5), perfil="ci")


@pytest.mark.anyio
async def test_d60_la_alarma_de_un_equipo_desenlazado_muestra_su_ultimo_usuario(bd):
    ids = await preparar(bd)
    async with bd.escribir() as tx:
        await incidentes.desenlazar(tx, ids["inc"], "LB-01", motivo="sale_del_incidente", ts=t(20), perfil="ci")
        await alarmas.registrar_mayday(tx, node_id=0x1B00_0001, mayday_id=MAYDAY_ID, ts=t(30), incidente_id=ids["inc"])
    pr = await _foto(bd, Reloj(t(31)))
    (v,) = pr.foto.alarmas
    assert (v.nombre, v.cuadrilla, v.ultimo_usuario, v.desenlazado) == (None, None, "P. Rojas", t(20))


# --- API -------------------------------------------------------------------------------------


def _desenlazar(c, etiqueta, headers=CI, **cuerpo):
    return c.post(f"/api/enlaces/{etiqueta}/desenlazar", json={"motivo": "sale_del_incidente", **cuerpo}, headers=headers)


def test_d60_api_aviso_y_confirmacion_si_esta_desplegado_o_sin_reporte(cliente):
    abrir(cliente)
    rojas = enlazar(cliente, "LB-01", "P. Rojas")["bombero_id"]
    enlazar(cliente, "LB-02", "M. Díaz")
    radio(cliente, ev(NODOS["LB-01"], "pos", lat=-33.3205, lon=-70.6452), ev(NODOS["LB-02"], "latido"))
    c1 = ok(cliente.post("/api/cuadrillas", json={"nombre": "C1", "miembros": [rojas], "tarea": "Cortafuego"}, headers=CI), 201)["id"]
    ok(cliente.post(f"/api/cuadrillas/{c1}/desplegar", headers=CI))

    assert cliente.post("/api/enlaces/LB-01/desenlazar", json={}, headers=CI).status_code == 422  # sin motivo
    assert cliente.post("/api/enlaces/LB-01/desenlazar", json={"motivo": "otro"}, headers=CI).status_code == 422
    d = falla(_desenlazar(cliente, "LB-01"), 409, "confirmar_desenlace")
    a = d["aviso"]
    assert a["condiciones"] == ["cuadrilla_desplegada"] and (a["nombre"], a["cuadrilla"]) == ("P. Rojas", "C1")
    assert a["desplegado_desde"] is not None and a["posicion"]["utm"]["zona"] == 19
    assert "bombero:%d" % rojas in entidades(cliente)  # nada cambió

    r = ok(_desenlazar(cliente, "LB-01", confirmar=True, detalle="relevo"))
    assert r["cuadrilla_id"] == c1
    e = entidades(cliente)
    assert f"bombero:{rojas}" not in e and e[f"cuadrilla:{c1}"]["miembros"] == []
    assert "sin_enlazar:LB-01" in e  # el equipo sigue encendido: queda libre

    # SIN REPORTE también pide confirmar; un bombero que reporta y no está desplegado, no.
    ok(_desenlazar(cliente, "LB-02"))
    enlazar(cliente, "LB-03", "F. Muñoz")
    d = falla(_desenlazar(cliente, "LB-03", motivo="error_de_enlace"), 409, "confirmar_desenlace")
    assert d["aviso"]["condiciones"] == ["sin_reporte"]


def test_d60_api_con_mayday_abierto_rechaza_desenlazar_reasignar_y_cambiar(cliente):
    abrir(cliente)
    enlazar(cliente, "LB-01", "J. Soto")
    radio(cliente, ev(NODOS["LB-01"], "mayday", mayday_id=MAYDAY_ID))
    (alarma,) = de_tipo(cliente, "alarma")
    for r in (
        _desenlazar(cliente, "LB-01", confirmar=True),
        cliente.post("/api/enlaces", json={"dispositivo_id": "LB-01", "nombre": "X", "reasignar": True}, headers=CI),
        cliente.post("/api/enlaces/LB-01/cambiar", json={"nuevo_dispositivo_id": "LB-02"}, headers=CI),
    ):
        assert falla(r, 409, "mayday_abierto")["alarmas"] == [alarma["id"]]
    assert [b["nombre"] for b in de_tipo(cliente, "bombero")] == ["J. Soto"]

    ok(cliente.post(f"/api/alarmas/{alarma['id']}/cerrar", json={"confirmado_por": "radiofrecuencia"}, headers=CI))
    ok(_desenlazar(cliente, "LB-01"))
    # Un mayday posterior de ese equipo muestra a su último usuario (D63).
    radio(cliente, ev(NODOS["LB-01"], "mayday", mayday_id=MAYDAY_ID + 1))
    (a,) = de_tipo(cliente, "alarma")
    assert (a["nombre"], a["ultimo_usuario"]) == (None, "J. Soto") and a["desenlazado"] is not None


def test_d60_api_cambiar_equipo_mantiene_la_fila(cliente):
    abrir(cliente)
    rojas = enlazar(cliente, "LB-01", "P. Rojas")["bombero_id"]
    c1 = ok(cliente.post("/api/cuadrillas", json={"nombre": "C1", "miembros": [rojas], "lider_bombero_id": rojas}, headers=CI), 201)["id"]
    ok(cliente.post(f"/api/cuadrillas/{c1}/desplegar", headers=CI))
    antes = entidades(cliente)[f"bombero:{rojas}"]
    falla(cliente.post("/api/enlaces/LB-01/cambiar", json={"nuevo_dispositivo_id": "LB-99"}, headers=CI), 404, "equipo_desconocido")
    r = ok(cliente.post("/api/enlaces/LB-01/cambiar", json={"nuevo_dispositivo_id": "LB-02", "detalle": "carcasa dañada"}, headers=RF))
    assert "sin_reporte" in r["avisos"]  # el equipo nuevo aún no reporta (D54)
    despues = entidades(cliente)[f"bombero:{rojas}"]  # misma clave: la fila no cambia de identidad
    assert (despues["dispositivo_id"], despues["lider"], despues["cuadrilla_id"]) == ("LB-02", True, c1)
    assert despues["desplegado_desde"] == antes["desplegado_desde"]
    (e,) = [x for x in bitacora(cliente) if x["tipo"] == TipoBitacora.EQUIPO_CAMBIADO]
    assert (e["perfil"], e["detalle"]["antes"], e["detalle"]["despues"]) == ("operador_rf", "LB-01", "LB-02")
