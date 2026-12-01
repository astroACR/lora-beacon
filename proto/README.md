# proto/: contrato de los mensajes propios del puerto privado

Fuente única del formato que comparten el firmware y el servidor (D51, D60–D62 de la ERS).

| Archivo | Qué es |
|---|---|
| `lorabeacon.proto` | Formato 1: sobre `Paquete` (versión, hora de envío y un cuerpo) con mayday, cancelación, latido, inmovilidad y térmica. Puerto Meshtastic 300 |
| `vectores/formato1.json` | 20 vectores de prueba: payload en hexadecimal, lo esperado con los nombres y unidades de `EventoRadio` del servidor y la regla que aplica el servidor |
| `vectores/generar.py` | Genera y verifica los vectores compilando el `.proto` real |

## Uso

```powershell
uv run proto/vectores/generar.py              # regenera formato1.json
uv run proto/vectores/generar.py --verificar  # falla si formato1.json no coincide
```

`uv` instala `grpcio-tools` solo para el script (dependencias en línea, PEP 723). No es una dependencia del servidor ni del firmware.

## Quién los usa

- **Servidor (P8):** `server/lora_beacon/ingest/puerto_privado.py` decodifica cada `hex` y compara con `esperado`. Los dos vectores `robustez_*` no tienen el comportamiento decidido: el campo `servidor` trae una propuesta.
- **Firmware:** la prueba nativa codifica cada vector con nanopb y exige los mismos bytes (docs/plan-firmware.md).

## Reglas

- Cambiar un campo o su significado exige subir `formato`, una decisión nueva en el Anexo F de la ERS y regenerar los vectores.
- El `hex` es `Data.payload` del paquete Meshtastic, sin cifrado ni encabezado. El campo `paquete_meshtastic` solo da el contexto (destino y `want_ack`).
- Las posiciones y las horas de los vectores son ficticias.
