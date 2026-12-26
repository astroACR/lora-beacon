# Política de Privacidad y Ciclo de Vida de Datos — LoRa Beacon

Documento operativo para el cumplimiento de la **Ley 21.719** (Protección de Datos Personales en Chile, vigente desde el 15-10-2027 según Ley 21.855) y los requisitos del **Comité de Ética** (`G0` / `T0.2`) y la Comandancia del Cuerpo de Bomberos.

---

## 1. Inventario de datos personales procesados

| Dato | Tabla / Archivo | Sensibilidad | Finalidad operativa |
|---|---|---|---|
| Nombre, número de servicio, compañía, rango, especialidades | `voluntarios`, `bombero`, `data/padron_*.csv` | Dato personal identificable (PII) | Contabilidad de personal desplegado y emisión de formularios SCI 211 / SCI 204 |
| Posiciones GNSS, tiempos de despliegue, alertas y bitácora | `evento`, `alarma`, `despliegue`, `bitacora` | Trazabilidad operativa asociada a persona | Seguridad del voluntario en emergencia y registro oficial del incidente |
| **Datos médicos / salud** | **No se almacenan** | Dato sensible (**excluido**) | Prohibido registrar fichas médicas, alergias o datos de salud en el sistema (`D90`) |
| Inventario de equipos (`etiqueta ↔ node_id`) | `config/nodos/inventario.csv` | Sin PII | Mantenimiento técnico de hardware |

---

## 2. Principios de almacenamiento y frontera

1. **100 % local y sin nube (`SIS-INT-01`):** ningún dato de voluntarios sale de la red local del Puesto de Mando.
2. **Prohibido en Git y Notion:** `data/` está ignorado en `.gitignore`. Nunca subir bases de datos (`.db`), exportaciones SCI reales, padrones reales ni registros de pruebas con personas (`N4` / `T1.6` / `T6.2`) al repositorio ni a Notion.
3. **Datos sintéticos en el repositorio:** `config/padron_cbp.csv` y el modo `--demo` utilizan únicamente datos ficticios para desarrollo y demostración.

---

## 3. Ciclo de vida: respaldo, anonimización y purga

### A. Durante pruebas de tesis (con autorización `G0`)
- **Consentimiento informado:** todo voluntario participante en pruebas (`T1.6`, `T2.2`, `T6.1`, `T6.2`) debe contar con consentimiento aprobado por el Comité de Ética y la Comandancia.
- **Anonimización para análisis académico:** antes de procesar datos de entrega (`H1`), latencia (`G1`) o usabilidad (`SUS`/`NASA-TLX`), los identificadores personales se reemplazan por códigos anónimos (`VOL-01`, `VOL-02`, ...). La tabla de correspondencia se destruye al finalizar la validación.

### A2. Paquete anónimo para compartir fuera del Cuerpo (`D101`, `D106`)
- `--exportar-anonimo DIR --llave RUTA` genera CSV con `VOL-001…N` en lugar de bomberos y **sin texto libre**: de la bitácora solo pasan ids y códigos fijos (`motivo`, `tipo`, `estado`, `modo`, `confirmado_por`).
- La llave de pareo (`VOL-xxx` → bombero) se escribe en `--llave`, fuera de la carpeta del paquete (por ejemplo `data/llave_pareo.local.json`). Sin la llave el paquete no se puede volver a nombrar.
- `--parear-anonimo DIR --llave RUTA --padron XLSX` vuelve a nombrar un paquete para uso institucional; el reporte nominal queda junto a la llave, no en el paquete.

### B. En operación de incidentes reales (tras superar modo sombra)
- **Respaldo al cerrar el incidente:** las cuatro exportaciones (`SCI 211`, `SCI 204`, registro y despliegues) son **nominales** (`D106`): el Cuerpo maneja los datos en sus equipos, con el consentimiento firmado de cada voluntario. Se entregan solo al oficial a cargo o al archivo oficial de la Compañía o Comandancia. Llevan la marca de modo sombra cuando corresponde (`D107`).
- **Retención (`SIS-DAT-01`):** los registros cerrados permanecen en `data/lora_beacon.db` mientras se requiera consulta o reproducción post-incidente. El plazo máximo de retención en la laptop del PM se fija junto con la Comandancia y el Comité de Ética (`T0.2`).
- **Purga (`--purgar-dias N`, `D116`):** borra los incidentes cerrados y los eventos y alarmas cerradas sin incidente anteriores al corte, y compacta la base. Se niega a correr con el servidor encendido (candado `<bd>.servidor.lock`).
- **Purga segura:** cumplido el plazo de retención (o al finalizar el periodo de pruebas de la tesis), los archivos `.db`, `.db-wal`, `.db-shm` y exportaciones temporales en `data/` se eliminan de la laptop tras confirmar el respaldo institucional o su anonimización.

---

## 4. Control de acceso físico
- La laptop del Puesto de Mando y la tablet Android deben contar con bloqueo de pantalla con PIN/contraseña institucional y cifrado de disco completo (BitLocker en Windows / cifrado nativo Android).
- La llave de firma de la APK (`*.jks`) y la clave PSK del canal LoRa (`config/canal.local.toml`) se custodian bajo control de la Comandancia / administrador del sistema.
