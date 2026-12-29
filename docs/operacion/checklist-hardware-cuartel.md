# Checklist de Hardware en Cuartel — Inspección, Carga y Retiro

Procedimiento de mantenimiento preventivo y verificación pre-despliegue para wearables, repetidores y gateway de **LoRa Beacon**.

---

## 1. Seguridad de baterías y carga (Regla crítica `FMEA-01`)

> [!CAUTION]
> **Rev A usa ion de litio (4,2 V)**: celda cilíndrica Li-ion con fusible térmico en serie (`D118`) o LiPo en equipos de banco. **Rev B usa LiFePO4 (3,65 V)**. El conector puede ser el mismo (JST PH de 2 pines). **Nunca conectes una batería LiFePO4 en una placa o cargador de Rev A.** Verifica siempre la etiqueta de química y revisión antes de cargar o reemplazar celdas.

- [ ] Cargar todos los equipos en superficie no combustible y con supervisión en cuartel.
- [ ] Verificar nivel de batería ≥ 90 % antes de guardar en maleta de despliegue.
- [ ] Si una batería presenta hinchazón, golpe profundo, olor anómalo o calentamiento > 45 °C en carga: **retirar de servicio inmediatamente** y aislar en contenedor seguro.

---

## 2. Inspección pre-despliegue (antes de salir a ejercicio o incidente)

### Por cada Wearable (`LB-XX`)
- [ ] **Carcasa y sellado:** sin fisuras, tornillos firmes, goma/o-ring íntegro, tapón USB cerrado.
- [ ] **Etiqueta impresa:** legible y coincide con `config/nodos/inventario.csv`.
- [ ] **Antena LoRa:** firme, sin dobleces ni conector flojo (nunca encender sin antena).
- [ ] **Selector de modo (`D37`):** en posición **Nodo** y con su tapa/seguro puesto.
- [ ] **Encendido y latido:** enciende correctamente, aparece `OK` en la laptop del PM con `clave_gateway` presente y batería ≥ 80 %.
- [ ] **Montaje EPP:** clip/arnés íntegro, sin modificar ni perforar el chaquetón ni el casco (`NEC-08`).

### Por cada Repetidor (`LB-RP-XX`) y Gateway (`LB-GW-01`)
- [ ] **Selector de modo:** en posición **Infraestructura**.
- [ ] **Antena de 5,8 dBi y pigtail:** conectores limpios y apretados a mano (sin forzar).
- [ ] **Gateway:** probar con cable USB **de datos** contra la laptop; verificar que aparezca en modo `Gateway` (y que desconectado o con cargador de pared reporte `Repetidor`).
- [ ] **Cable USB de repuesto** incluido en el bolso del PM.

---

## 3. Criterios de retiro de servicio (Cuarentena)

Marcar el equipo como **FUERA DE SERVICIO** (etiqueta roja) y anotar en la bitácora de mantenimiento si presenta cualquiera de las siguientes condiciones:
1. Exposición directa a llama, deformación térmica o **apagado por calor** (`D118`, `D126`) en incidente real. Si el fusible térmico de la batería se abrió, no lo puentees ni reutilices la celda.
2. Ingreso de humedad o condensación visible dentro de la carcasa.
3. Botón de Mayday atascado, sin clic táctil claro o con falsos disparos.
4. Pérdida reiterada de paquetes (RSSI/SNR anómalamente bajo frente a otros nodos en la misma ubicación — posible daño de antena o etapa RF).
5. Autonomía medida inferior a **12 horas** con batería completamente cargada (`SIS-ENE-01`).
