"""Exporta el esquema OpenAPI de FastAPI a docs/api/openapi.json.

Uso (desde la raíz del repositorio):
    uv run --project server python scripts/exportar_openapi.py
"""

from __future__ import annotations

import json
from pathlib import Path

from lora_beacon import config
from lora_beacon.main import crear_app

RAIZ = Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "docs" / "api" / "openapi.json"


def main() -> None:
    app = crear_app(config.cargar())
    esquema = app.openapi()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(esquema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Escrito {SALIDA.relative_to(RAIZ)} ({len(esquema.get('paths', {}))} rutas)")


if __name__ == "__main__":
    main()
