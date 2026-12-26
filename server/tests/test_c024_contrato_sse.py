"""C-024: `docs/api/sse-eventos.md` tiene que decir lo mismo que el servidor envía. Las tablas de
eventos y entidades se comparan, campo por campo, con lo que publica una demo."""

from __future__ import annotations

import re
import time
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

from lora_beacon import config
from lora_beacon.api.difusion import Difusor
from lora_beacon.main import crear_app

DOC = config.RAIZ_REPO / "docs" / "api" / "sse-eventos.md"


def _tabla_del_doc() -> dict[str, set[str]]:
    """Filas `| `clave` | `campo`, `campo` | ... |` → {clave sin el sufijo: {campos}}."""
    filas: dict[str, set[str]] = {}
    for linea in DOC.read_text(encoding="utf-8").splitlines():
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if len(celdas) < 3 or not celdas[0].startswith("`"):
            continue
        clave = celdas[0].strip("`").split(":")[0]
        filas[clave] = set(re.findall(r"`([^`]+)`", celdas[1]))
    return filas


def test_c024_eventos_foto_cambios_y_pantallas_como_el_documento():
    doc = _tabla_del_doc()
    d = Difusor()
    assert set(d.foto()) == doc["foto"]
    m = d.publicar({"x": {"tipo": "x"}}, datetime.now().astimezone())
    assert m is not None and set(m.datos) == doc["cambios"]
    s = d.suscribir("secundaria")
    aviso = s.cola.get_nowait()
    assert aviso.evento == "pantallas" and set(aviso.datos) == doc["pantallas"]


def test_c024_entidades_como_el_documento(tmp_path: Path):
    doc = _tabla_del_doc()
    with TestClient(crear_app(config.cargar(), tmp_path, ruta_bd=tmp_path / "demo.db", demo=True)) as c:
        h = {"X-Perfil": "ci"}
        assert c.post("/api/demo/nodo-tardio", headers=h).status_code == 200
        assert c.post("/api/demo/no-identificado", headers=h).status_code == 200
        assert c.put("/api/clima", json={"temp_c": 24.0}, headers=h).status_code in (200, 201)
        vistos: dict[str, set[str]] = {}
        for _ in range(40):  # el simulador entrega las inyecciones en el paso siguiente
            vistos = {}
            for clave, ent in c.get("/api/estado").json()["entidades"].items():
                vistos.setdefault(clave.split(":")[0], set()).update(ent)
            if {"sin_enlazar", "no_identificado", "clima"} <= set(vistos):
                break
            time.sleep(0.25)
    faltan = {"incidente", "salud", "pm", "clima", "bombero", "cuadrilla", "alarma", "infra", "sin_enlazar", "no_identificado"} - set(vistos)
    assert not faltan, f"la demo no publicó {faltan}"
    for tipo, campos in vistos.items():
        assert tipo in doc, f"la entidad {tipo} no está en sse-eventos.md"
        assert campos == doc[tipo], f"{tipo}: sobran en el doc {doc[tipo] - campos}, faltan {campos - doc[tipo]}"
