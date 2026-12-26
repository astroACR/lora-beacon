# SOP — Flasheo, Aprovisionamiento y Gestión de Claves de Nodos

Procedimiento estándar para cargar firmware, aplicar configuración versionada (`SIS-MNT-02`, `D72`) y registrar nodos LoRa Beacon antes de cualquier prueba de banco o despliegue en terreno.

> [!CAUTION]
> **Nunca** conectes ni enciendas un nodo RAK4631 sin su antena LoRa conectada. Transmitir sin carga de 50 Ω puede dañar permanentemente el transceptor SX1262.

---

## 1. Prerrequisitos

- Binario compilado `.uf2` del tag o commit aprobado (`2.7.26-lb.N`) con su hash SHA-256 verificado.
- Archivo local de clave privada `config/canal.local.toml` (o variable de entorno `LORA_BEACON_PSK`) obtenido del custodio del canal. **Nunca** subir esta clave a Git ni a Notion.
- Cable USB **de datos** confiable.
- Etiqueta física impresa en la carcasa del equipo (ej. `LB-01`, `LB-RP-01`, `LB-GW-01`).

---

## 2. Flasheo del binario (RAK4631 / nRF52840)

1. Verificar que la antena LoRa esté conectada.
2. Conectar el nodo por USB a la laptop.
3. Hacer **doble toque rápido** en el botón `RESET` del RAK4631 hasta que aparezca la unidad USB de bootloader (`RAK4631` / `NRF52BOOT`).
4. Copiar el archivo `firmware.uf2` dentro de la unidad USB. El equipo se reiniciará automáticamente al completar la copia.
5. Verificar la versión instalada:
   ```powershell
   uv run --project server meshtastic --info
   ```
   Confirmar que informa `2.7.26-lb.N` (no el firmware stock sin cambios).

---

## 3. Aprovisionamiento y verificación de configuración (`T1.1`)

1. Ejecutar el script de configuración versionada (a implementar en `FW1`):
   ```powershell
   uv run --project server python scripts/configurar_nodo.py --modo wearable --etiqueta LB-01
   ```
   *(Usar `--modo repetidor` o `--modo gateway` según corresponda).*
2. El script aplica en dos pasos:
   - Paso 1: Región `ANZ`, preset `ShortSlow` (`D98`), rol (`CLIENT_MUTE` en el wearable, `ROUTER` en el repetidor, `CLIENT` en el gateway; `D100`), telemetría por radio apagada (`D99`), canal privado con PSK desde `config/canal.local.toml` (eliminando el canal por defecto) y potencia calculada según antena (`EIRP ≤ 27 dBm`; repetidor y gateway siempre en modo normativo, `D114`).
   - Paso 2 (solo repetidor): fija `rebroadcast_mode = ALL` para retransmitir el puerto privado `300`.
3. **Verificación obligatoria post-carga:** releer la configuración desde el equipo y confirmar:
   - [ ] Región = `ANZ` y Preset = `ShortSlow`.
   - [ ] Canal primario ≠ canal por defecto (`AQ==` prohibido).
   - [ ] Potencia + ganancia de antena − pérdida de cable **≤ 27 dBm EIRP**.
   - [ ] En repetidores: `rebroadcast_mode = ALL`.
   - [ ] Etiqueta física y `node_id` (`!xxxxxxxx`) registrados en `config/nodos/inventario.csv`.

---

## 4. Rollback (vuelta atrás ante fallo de versión)

Si una compilación `2.7.26-lb.N` presenta anomalías en banco o antes de salir a terreno:
1. Descargar el binario `.uf2` de la última versión estable etiquetada (`2.7.26-lb.(N-1)`).
2. Repetir la Sección 2 (doble toque `RESET` + copia `.uf2`) y la Sección 3 (reaplicar configuración versionada).
3. Si el `node_id` cambió tras el reflasheo, actualizar `config/nodos/inventario.csv` (el servidor conservará el `node_id` previo en `nodo_historial`, `D27`).
4. Registrar el incidente y la causa en la **Bitácora de Pruebas** en Notion.
