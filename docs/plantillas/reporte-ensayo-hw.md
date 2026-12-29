# Reporte de Ensayo de Hardware — LoRa Beacon

> Plantilla estándar para ensayos regulatorios y de calificación (`SIS-REG-01`, `T5.3`, `T5.4`, `B-10`, `B-11`). Archivar datos crudos/capturas en `data/ensayos-hw/` y registrar el resumen en **Bitácora de Pruebas** en Notion.

## 1. Identificación
- **Tipo de ensayo:** `[ ] RF / EIRP (SUBTEL)` · `[ ] VNA / S11` · `[ ] Autonomía` · `[ ] Cámara térmica` · `[ ] Sellado IP67`
- **Fecha:** `YYYY-MM-DD`
- **Responsable / Laboratorio:** *(ej. Laboratorio UNAB)*
- **Unidad bajo prueba (DUT):** Etiqueta `LB-___` · Revisión HW: `[ ] Rev A` `[ ] Rev B` · Firmware: `2.7.26-lb.__`

## 2. Instrumentación utilizada (trazabilidad)

| Instrumento | Marca / Modelo | N.º de serie | Última calibración |
|---|---|---|---|
| *(ej. Analizador de espectro / VNA / PPK2 / Horno)* | | | |

## 3. Condiciones ambientales y configuración
- **Temperatura ambiente / Humedad:** `___ °C` / `___ % HR`
- **Banda / Frecuencia / Preset:** `915–928 MHz (ANZ)` · `ShortSlow` (`D98`) · Potencia configurada: `___ dBm`
- **Antena / Cable / Atenuadores:** *(modelo, ganancia nominal dBi, pérdida medida dB)*

## 4. Mediciones y criterio de aceptación

| Parámetro medido | Criterio ERS | Valor medido | Margen | Pasa / Falla |
|---|---|---|---|---|
| Potencia conducida TX (dBm) | ≤ 22 dBm (RAK4631) | | | |
| EIRP calculado con potencia medida (dBm) | ≤ 27 dBm (`SIS-REG-01`) | | | |
| Pérdida de retorno S11 a 915–928 MHz (dB) | ≤ −10 dB | | | |
| Autonomía con perfil operativo (h) | ≥ 12 h (`SIS-ENE-01`) | | | |
| Desfase sensor interno vs. termocupla (°C) | Según `CAP-TEMP` y escalones térmicos de `D118` (`T5.3`) | | | |
| Inspección post-ensayo (sellos / funcionamiento) | Sin daño ni ingreso | | | |

## 5. Evidencia y veredicto
- **Archivos de evidencia (capturas/CSV):** `data/ensayos-hw/YYYYMMDD_...`
- **Veredicto:** `[ ] CUMPLE` · `[ ] NO CUMPLE` · `[ ] CONDICIONAL`
- **Observaciones y acciones correctivas:**
