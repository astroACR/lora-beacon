# Acta de Prueba de Banco — Firmware / Radio (`B-XX`)

> Guardar los registros crudos (CSV/JSON/logs) en `data/banco/` (ignorado por Git) y registrar el resumen aprobado en la base **Bitácora de Pruebas** en Notion. Si participan personas (`N4`), nunca incluir nombres reales.

## 1. Identificación
- **ID de prueba:** `B-XX` *(ver tabla `B-01` a `B-11` en `docs/plan-firmware.md`)*
- **Fecha y hora:** `YYYY-MM-DD HH:MM`
- **Responsable:**
- **Fase / Hito asociado:** *(ej. `FW1 / T1.1`, `FW3`, `FW7 / G1`)*
- **Requisitos trazados:** *(ej. `SIS-CON-02`, `D28`, `SIS-REG-01`)*

## 2. Configuración bajo prueba
- **Versión de firmware:** `2.7.26-lb.N` (commit: `_______`)
- **Versión de servidor:** commit `_______`
- **Hardware utilizado:** *(ej. 6× Rev A WisBlock RAK4631, antenas, atenuadores/cajas blindadas)*
- **Parámetros radio:** Región `ANZ`, Preset `ShortSlow` (`D98`), Potencia configurada `___ dBm`, Canal privado (sí/no)

## 3. Procedimiento ejecutado
1. *(Describir pasos exactos y condiciones del banco: distancia, atenuación, saltos forzados, reloj de referencia).*

## 4. Resultados medidos

| Métrica | Criterio de aceptación | Valor medido | Pasa / Falla |
|---|---|---|---|
| *(ej. Paquetes entregados)* | *(ej. ≥ 95 %)* | | |
| *(ej. Latencia p100 Mayday)* | *(ej. < 10 s)* | | |
| *(ej. Uso de canal)* | *(ej. < 25 %)* | | |

- **Archivo de evidencia local:** `data/banco/YYYYMMDD_B-XX_...`

## 5. Conclusión y desviaciones
- **Veredicto:** `[ ] APROBADA` · `[ ] RECHAZADA` · `[ ] APROBADA CON OBSERVACIONES`
- **Hallazgos / Desviaciones:** *(anotar en `docs/plan-firmware.md` §11 si afectan arquitectura o decisiones).*
- **Acciones correctivas / Próximo paso:**
