# proto/ — ICD (Interface Control Document) del Puerto Privado 300

Fuente única del contrato binario compartido entre el firmware (`firmware/`, nanopb) y el servidor local (`server/`, protobuf). Decisiones aplicables: `D50`, `D51`, `D53`, `D55`, `D60–D62`, `D67` y `D91` en **Decisiones (Anexo F)** (Notion).

| Archivo | Contenido |
|---|---|
| `lorabeacon.proto` | Formato 2 (`D99`, retrocompatible con el 1; `syntax = "proto3"`): sobre `Paquete` (versión, `ts_tx` UTC y cuerpo `oneof`: `Mayday`, `Cancelacion`, `Latido`, `Inmovilidad`, `Termica`, `Confirmacion`). El latido lleva la batería (`bat_pct`) y `Confirmacion` es la bajada del servidor al wearable. Puerto Meshtastic **300** (`D60`). |
| `vectores/formato1.json` | **24 vectores de prueba deterministas**: payload en hexadecimal, salida esperada en unidades de `EventoRadio` y regla del servidor (incluye `latido_con_numero_servicio`, `formato_futuro` y casos de robustez). |
| `vectores/generar.py` | Compila `lorabeacon.proto` con `protoc`, regenera y verifica byte a byte `formato1.json`. |

---

## 1. Presupuesto de bytes y tiempo en aire (ShortSlow, SF8, 250 kHz; `D98`)

Tiempos con la fórmula de Semtech, preámbulo de 16 símbolos y CR 4/5 (recalculados el 22-12-2026; antes, con MediumFast, eran casi el doble).

| Mensaje | Transporte Meshtastic | Tamaño típico en aire | Tiempo en aire aprox. | Notas |
|---|---|---|---|---|
| `Mayday` | Directo al gateway (`want_ack=true`, `want_response=false`) + difusión de respaldo (`D28`) | 57 B (difusión) / 69 B (directo) | ~0,11 s / ~0,12 s | `mayday_id` uint32 aleatorio ≠ 0; se repite cada `T_latido` hasta recibir `Confirmacion` (`D99`) |
| `Cancelacion` | Igual que `Mayday` (`D28`, `D31`) | 57–69 B | ~0,11–0,12 s | Repite `mayday_id` + última posición conocida (`D51`) |
| `Latido` | Difusión en canal privado cada `T_latido = 60 s` (el gateway no emite latido periódico; `D123`) | 40–54 B | ~0,09–0,10 s | Incluye `modo`, `estado`, `contador`, `clave_gateway`, `mayday_activo`, `temp_dc` (`optional`), `numero_servicio` (varint, 0 si no asignado; `D91`) y `bat_pct` (`optional`, 101 = externa; `D99`) |
| `Inmovilidad` | Difusión al cumplir `T_inmóvil = 150 s` | ~38 B | ~0,08 s | `seg_quieto` + `ts_inicio` (0 si sin hora) |
| `Termica` | Difusión al superar `U_term = 60 °C` | ~34 B | ~0,08 s |
| `Confirmacion` | Bajada del servidor por el gateway USB al canal privado (`D99`, `D111`) | ~27 B | ~0,07 s | Repite el `mayday_id`; si el gateway está caído, queda en cola y sale al reconectar | `temp_dc` en décimas de °C |

---

## 2. Reglas de evolución y compatibilidad hacia atrás

1. **Extensiones retrocompatibles (mantienen el `formato` vigente, hoy 2):** agregar campos opcionales con nuevo número de tag proto3 cuyo valor por defecto (`0` / ausente) preserve el comportamiento anterior (ej. `uint32 numero_servicio = 7`, `D91`). Requiere decisión nueva en `Anexo F` y regeneración de vectores.
2. **Cambios incompatibles (exigen subir `formato`):** renombrar semántica, cambiar unidades, reutilizar tags o alterar tipos de campos existentes obliga a incrementar `formato` (ej. `formato = 2`), registrar decisión en `Anexo F` y agregar nuevos vectores.
3. **Resiliencia en recepción (`D62`):** si el servidor recibe un `formato` mayor que el suyo (hoy 2), **nunca descarta un Mayday por la versión**; intenta decodificarlo con el esquema conocido y registra advertencia en logs.
4. **Horas sin sincronía (`D51`, `D67`):** `0` significa "sin hora válida" (`None` en el servidor). `ts_tx` y `ts_fix` deben provenir siempre del mismo reloj del nodo.

---

## 3. Verificación automatizada (Servidor y Firmware)

```powershell
uv run proto/vectores/generar.py              # regenera formato1.json
uv run proto/vectores/generar.py --verificar  # falla si formato1.json difiere del .proto
```

- **Servidor:** `server/tests/test_p8a_puerto_privado.py` valida todos los vectores de `formato1.json` contra `puerto_privado.py`.
- **Firmware:** el fork guarda una copia sincronizada de `lorabeacon.proto` y `formato1.json` en `src/modules/lorabeacon/proto/` y valida cada vector byte a byte con nanopb en `pio test -e native` (`D71`).
- **CI:** `.github/workflows/ci.yml` ejecuta `--verificar` en cada push/PR.
