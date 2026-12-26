# Especificación de Confiabilidad Embebida — Firmware LoRa Beacon (V1)

Complementa [plan-firmware.md](plan-firmware.md) y [handoff-firmware.md](handoff-firmware.md) con los requisitos operativos de seguridad, recuperación ante fallos y cumplimiento de licencia exigidos antes de las fases `FW2–FW7`.

---

## 1. Máquinas de estado críticas

### 1.1 Ciclo de botón y Mayday (`D28`, `D31`, `D50`, `D52`)

```mermaid
stateDiagram-v2
    [*] --> Inactivo
    Inactivo --> ActivoSinACK : Pulsación >= T_mayday (2 s)\n[generar mayday_id RNG != 0,\nguardar en NVM, TX directo+difusión]
    ActivoSinACK --> ActivoSinACK : Cada T_latido (60 s) sin ACK\n[n_envio++, reenviar]
    ActivoSinACK --> Confirmado : Llega Confirmacion (puerto 300, D99)\n[guardar flag confirmado en NVM,\nvibración/tono confirmación]
    ActivoSinACK --> Cancelando : Soltó botón + t >= T_bloqueo (5 s)\n+ nueva pulsación >= T_cancel (5 s)\n[guardar flag cancelado en NVM,\nTX Cancelacion directo+difusión]
    Confirmado --> Cancelando : Soltó botón + t >= T_bloqueo (5 s)\n+ nueva pulsación >= T_cancel (5 s)\n[guardar flag cancelado en NVM,\nTX Cancelacion directo+difusión]
    Cancelando --> Cancelando : Cada T_latido sin ACK\n[n_envio++, reenviar Cancelacion]
    Cancelando --> Inactivo : Llega ACK Cancelacion\n[limpiar estado NVM,\nvibración/tono cancelado]
```

> **Invariante de seguridad:** la pulsación que activó el Mayday **nunca** lo cancela, aunque se sostenga más de `T_cancel`.

### 1.2 Selector de modo y USB de datos (`D37`, `SW-INT-01`)

```mermaid
flowchart TD
    BOOT["Arranque del nodo"] --> SEL{"Selector físico\n(GPIO pull-up)"}
    SEL -- "Posición: NODO" --> W["Modo WEARABLE\nRol: CLIENT_MUTE (D100)\nLatido modo=WEARABLE"]
    SEL -- "Posición: INFRAESTRUCTURA" --> USB{"¿Enumeración USB CDC\ncon host de datos?"}
    USB -- "Sí (datos activos)" --> GW["Modo GATEWAY\nRol: CLIENT por serie\nLatido modo=GATEWAY"]
    USB -- "No (batería o solo VBUS carga)" --> RP["Modo REPETIDOR\nRol: ROUTER\nrebroadcast_mode=ALL\nLatido modo=REPETIDOR"]
```

---

## 2. Resiliencia de hardware y recuperación ante fallos

| Mecanismo | Requisito operativo | Verificación |
|---|---|---|
| **Watchdog (WDT nRF52840)** | Mantener habilitado el Watchdog de Meshtastic; el hilo `LoraBeaconModule` nunca debe ejecutar bucles bloqueantes ni esperas activas (`delay()`). Si un sensor I²C/UART (GNSS, acelerómetro) no responde, aplicar timeout y continuar enviando latidos/Mayday. | Prueba de fallo inducido en banco (`N2`). |
| **Brown-out y reinicio en Mayday (`D52`)** | Persistir en memoria no volátil (LittleFS de Meshtastic / registro dedicado) una estructura compacta: `{ mayday_id, estado_mayday, confirmado, cancelado, crc32 }`. Al arrancar, si `estado_mayday != INACTIVO`, retomar inmediatamente la repetición con el mismo `mayday_id` y `contador = 0` en el primer latido. | Prueba `B-05` (`plan-firmware.md`). |
| **Presupuesto de desgaste de Flash** | Solo se escribe en NVM ante **transición de estado del Mayday** (activación, confirmación, cancelación, cierre), **nunca** en cada latido ni en cada tick. Estima < 10 escrituras por incidente (< 0,01 % de la vida útil de 10.000 ciclos de la flash del nRF52840). | Revisión de código + contador de escrituras en prueba nativa `N1`. |
| **Aleatoriedad (`D50`)** | Generar `mayday_id` con `HardwareRNG::fill` del nRF52840, repitiendo si el resultado es `0`. Prohibido usar semillas fijas o `millis()`. | Revisión de código + prueba `N2`. |
| **Dato volátil (`D91`)** | `numero_servicio` vive **exclusivamente en RAM** (inicializado en `0` en cada arranque). No se persiste en flash para evitar que un equipo prestado a otro voluntario herede la identidad anterior. | Prueba de reinicio en `N2`. |
| **Tope regulatorio de potencia (`SIS-REG-01`)** | El módulo fija `tx_power <= 22 dBm` en el arranque (respaldando el límite del driver SX1262) y jamás habilita el canal por defecto (`LongFast` / AQ==). | Prueba `B-01`, `B-11` y prueba nativa `N1`. |

---

## 3. Cumplimiento de licencia GPL-3.0 (`D69`)

El firmware propio vive en un fork separado de `meshtastic/firmware` (licencia **GPL-3.0**), integrado como submódulo `firmware/`:
1. **Separación limpia:** el código del servidor/web/hardware de este repositorio no se enlaza con el código GPL-3.0 del firmware.
2. **Obligación al entregar equipos físicos:** al entregar nodos flasheados a Bomberos o a la Comandancia (pruebas `T1.6`, `T2.2`, `T6.1`), debe estar disponible el código fuente exacto del commit compilado (`2.7.26-lb.N`) junto con las instrucciones de compilación (PlatformIO) y el texto íntegro de la licencia GPL-3.0.
