# Especificación Hardware — Primer Prototipo Rev A (Bloque D1 Cerrado)

> **Estado:** Cerrado y confirmado (`10-12-2026`). Sirve como referencia única para el firmware (`FW0–FW7`) y para el diseño mecánico de la carcasa 3D *watertight* en `sculta` (`hardware/rev-a/cad/`).
> **Convención de confianza:** **Ver.** (verificado en datasheets, WisMAP v0.7.1 o archivos del repo), **Inf.** (inferencia de ingeniería), **PV** (por verificar físicamente con el componente real en mano).

---

## 1. Alcance y nota de gobernanza (Notion)

- **Escenario de esta primera instancia (`Rev A`, Ficha A.1):** **solo entrenamientos V1 Forestal sin fuego real**, operando en carcasa 3D *watertight* diseñada e impresa a medida con `sculta`. **Ver.**
- **Frontera con `D24` / `D25` (`D102`, ya registrada en Notion):** el uso de carcasa 3D propia en **ASA** aplica únicamente a banco y entrenamientos sin fuego real. Para **modo sombra en incidentes reales (`T6.1`, `D24`)** o **fuego real/estructural**, sigue vigente `D25` (caja comercial IP67 de policarbonato/nylon en forestal y ULTEM 9085 en estructural; prohibido PETG/ASA fuera de banco/entrenamiento sin fuego).
- **Botón y señalización (`D102`):** el anillo LED del botón IP67 Ø16 mm queda desconectado en Rev A (`RAK19007` no tiene GPIO adicional libre y ahorra 5–15 mA); se usa doble *light-pipe* para `LED1`/`LED2` + motor háptico `DRV2605L`.

---

## 2. Topología WisBlock verificada (`WisMAP v0.7.1`: 0 errores, 0 warnings)

Configuración validada contra la instancia local de `RAKWireless/wismap` (`core = RAK4631`, `base = RAK19007`). **Ver.**

| Slot `RAK19007` | Módulo | Chip / Función | Pines / Buses ocupados | Notas |
|---|---|---|---|---|
| **Base** | `RAK19007` | Base 2nd Gen (30 × 60 mm) | `USB-C`, cargador LiPo 4,2 V (`JST PH-2`), `IO2` (`P1.02` = `EN` de `3V3_S`), `AIN0` (`P0.05` = `ADC_VBAT`) | 4 agujeros M2.5; headers `J10`, `J11`, `J12`. **Ver.** |
| **Core** | `RAK4631` | `nRF52840` + `SX1262` (915 MHz) | LoRa por `SPI1`, `LED1` (`P1.03` verde), `LED2` (`P1.04` azul), `RESET`, `BOOT0` | IPEX/MHF1 para antena LoRa + antena BLE en PCB. **Ver.** |
| **`SENSOR_D`** *(cara inferior, 23 mm)* | `RAK12501` | GNSS `Quectel L76K` | `UART1_TX` (`P0.16`), `UART1_RX` (`P0.15`), `3V3_S` (`IO2`/`P1.02`), `1PPS` (`IO5`/`P0.09`) | Conector IPEX/MHF1 para antena GNSS externa (puck). **Ver.** |
| **`SENSOR_C`** *(cara inferior, 10 mm)* | `RAK1904` | Acelerómetro 3 ejes `LIS3DH` | `I2C1` (`P0.13` SDA / `P0.14` SCL, dir. `0x18`), `INT1` (`IO3`/`P0.21`), `INT2` (`IO4`/`P0.04`) | Detección de inmovilidad (`T_inmóvil = 150 s`, `D55`). **Ver.** |
| **`SENSOR_B`** *(cara superior, 10 mm)* | `RAK1901` | Temp. y Humedad `SHTC3` | `I2C1` (`P0.13` SDA / `P0.14` SCL, dir. `0x70`) | Temp. `±0,2 °C` (`CAP-TEMP` / `U_term = 60 °C`) + humedad interior (detección temprana de filtración de agua). **Ver.** |
| **`SENSOR_A` e `IO_A`** | **Libres** *(sin `RAK13002`)* | — | — | Ahorra altura en Z y elimina conflictos de breakout. **Ver.** |

---

## 3. Mapa de pines externos (`J11`, `J12`) y requisito obligatorio de firmware

Al colocar `RAK12501` en `SENSOR_D` y `RAK1904` en `SENSOR_C`, los dos GPIOs del header `J11` quedan **100 % libres** en la `RAK19007`: **Ver.**

| Conexión externa | Pin físico `RAK19007` | GPIO `nRF52840` | Dirección / Configuración | Función |
|---|---|---|---|---|
| **Botón Mayday** | `J11.AIN1` (Pin 1) | `P0.31` | `INPUT_PULLUP` (cierra a `GND`, NA) | Pulsación `T_mayday = 2 s`; cancelación `T_cancel = 5 s` tras `T_bloqueo = 5 s` y soltar (`D31`). **Ver.** |
| **Selector `D37`** | `J11.IO1` (Pin 2) | `P0.17` | `INPUT_PULLUP` (SPDT a `GND`) | Posición 1: **Nodo (Wearable)** · Posición 2: **Infraestructura** (Gateway si hay USB CDC datos; Repetidor si no). **Ver.** |
| **Driver háptico `DRV2605L`** | `J12` (`VDD`, `GND`, `SCL`, `SDA`) | `I2C1` (`P0.14`/`P0.13`) | Bus `I2C1`, dir. **`0x5A`** | Controla motor vibrador moneda ERM Ø10 × 2,7 mm. Cero colisión con `0x18` (`RAK1904`) ni `0x70` (`RAK1901`). **Ver.** |
| **Pines prohibidos** | `J11.IO2`, `AIN0`, `IO5` | `P1.02`, `P0.05`, `P0.09` | Reservados por hardware | `P1.02` = `EN` de `3V3_S`; `P0.05` = `ADC_VBAT`; `P0.09` = `1PPS` de `RAK12501`. **Ver.** |

> **Cambio obligatorio para `FW0` / `FW3` (Meshtastic `rak4631_lorabeacon`):**
> En `variants/nrf52840/rak4631/variant.h`, Meshtastic asigna por defecto `BUTTON_PIN` a `WB_IO5` (`P0.09`). Como `1PPS` del `RAK12501` en `SENSOR_D` ocupa `IO5` (`P0.09`), el entorno `rak4631_lorabeacon` **debe redefinir `BUTTON_PIN` a `31` (`P0.31` / `AIN1`)** para evitar falsos disparos de botón cada 1 Hz. **Ver.**

---

## 4. Inventario mecánico para diseño CAD 3D (`sculta`)

### 4.1 Elementos EXTERIORES obligatorios de la carcasa *watertight*

Todos los elementos de esta lista deben quedar modelados con sus calces, cortes, sellos y holguras en el diseño 3D:

1. **Antena GNSS tipo puck (exterior / cara superior):** **Inf. / PV**
   - Debe ir en la **cara superior orientada al cielo** cuando el wearable está montado en pechera, arnés o mochila de hidratación, **sin planos metálicos ni batería LiPo encima**.
   - **Separación RF:** ubicar lo más alejada posible de la antena LoRa 915 MHz (borde opuesto de la tapa/cuerpo) para minimizar desensibilización/acoplamiento.
   - **Interfaz mecánica y estanqueidad:** alojamiento plano o biselado superior con paso coaxial estanco (prensaestopas/O-ring para cable RG174/RG178 hacia IPEX del `RAK12501`, o conector pasamuros SMA/RP-SMA según modelo del puck).
   - **Cotas paramétricas iniciales (`PV` con el puck físico elegido):** `PUCK_DIA` (típico 28–46 mm según carcasa comercial del puck), `PUCK_H` (típico 10–15 mm), diámetro de cable/pasacable `PUCK_CABLE_D` (~3,0 mm).
2. **Antena LoRa 915 MHz (exterior):** **Ver. / Inf.**
   - Conector pasamuros **SMA hembra** (corte *D-hole* Ø6,5 mm + cara plana antirotación de ~5,9 mm + arandela/O-ring + tuerca hexagonal) conectado por pigtail corto **IPEX (MHF1) → SMA hembra** al `RAK4631`.
   - Ubicado en el borde superior de la carcasa, en el extremo opuesto a la antena GNSS puck.
3. **Botón físico de Mayday (cara frontal):** **Inf. / PV**
   - Pulsador momentáneo de panel **IP67 Ø12 mm cuerpo corto** (alternativa **Ø16 mm**, `PV` según repuesto comprado): corte circular Ø12,2 mm, asiento plano para tuerca y O-ring, profundidad interna libre tras la pared ≥ 15–18 mm (`BTN_DEPTH`).
   - **Guarda perimetral anti-disparo accidental (`FMEA-04`):** collarín protector impreso en 3D alrededor del botón (altura 6–8 mm sobre la cara del botón, diámetro interior amplio con chaflán para accionamiento cómodo con **guantes forestales**).
4. **Visor óptico (*light-pipe*) para LEDs de estado (cara frontal):** **Inf.**
   - Ducto pasante Ø3,2 mm alineado exactamente sobre `LED1` (`P1.03`) y `LED2` (`P1.04`) del `RAK4631`, diseñado para alojar una varilla acrílica/PETG transparente sellada con resina/adhesivo estanco (sin contacto eléctrico expuesto).
5. **Tapa / tapón de servicio estanco con O-ring (USB-C + Selector `D37`):** **Inf.**
   - Acceso único sellado (tapa de servicio atornillada con 2× M3 + O-ring perimetral, o tapón roscado con O-ring) que deja protegidos en su interior:
     - El puerto **USB-C** de la `RAK19007` (para carga LiPo y conexión de datos USB en modo Gateway) con holgura suficiente para un conector USB-C macho estándar (~12 × 7 mm de bota).
     - El **micro-switch SPDT `D37`** (tapado y marcado `NODO | INFRA` en relieve/bajo relieve en la carcasa), evitando cualquier cambio accidental en terreno.
6. **Sello principal *watertight* de 2 piezas (cuerpo + tapa):** **Inf.**
   - Ranura perimetral en la brida de unión dimensionada para **O-ring de silicona Ø2,0 mm** (compresión axial ~20–25 % → profundidad de ranura ~1,5 mm, ancho ~2,4 mm).
   - **4–6 insertos roscados térmicos M3** en esquinas/orejas reforzadas con tornillos M3 inoxidables.
   - Espesor de pared mínimo **≥ 3,0 mm** (recomendado 3,2–3,5 mm para garantizar estanqueidad en impresión FDM con ≥ 5 perímetros).
7. **Montaje externo sin modificar EPP (`NEC-08`):** **Inf.**
   - Pasacorreas integrados reforzados en la cara posterior o flancos laterales para cinta/arnés/MOLLE de **25–38 mm** de ancho (pechera, arnés o mochila de hidratación), con bordes redondeados para no dañar cintas ni chaquetón.

### 4.2 Volúmenes y fijaciones INTERNAS requeridas

- **Stack PCB WisBlock (`RAK19007` + módulos):** 30 × 60 mm, montado sobre **4 postes con insertos/tornillos M2.5** (respetando posiciones de montaje oficiales de `RAK19007`). Altura total del sándwich (`RAK12501`/`RAK1904` abajo + `RAK19007` + `RAK4631`/`RAK1901` arriba) ≈ 16–18 mm + holgura de doblez para pigtails IPEX (mín. +6 mm sobre `RAK4631` y +5 mm bajo `RAK12501`). **Ver. / Inf.**
- **Batería LiPo 3,7 V (`JST PH-2`):** cuna interna dedicada separada de la PCB por tabique/espuma de EVA (evita perforación por pines o tornillos). Cota paramétrica por defecto: celda **`103450` (2000 mAh, ~50 × 34 × 10 mm)** — **`PV` según batería real adquirida**. **Inf. / PV**
- **Driver háptico `DRV2605L` + motor vibrador moneda ERM (Ø10 × 2,7 mm):** bolsillo circular plano Ø10,4 mm × 2,8 mm en la pared interna frontal/trasera para pegar el motor y maximizar transmisión táctil al cuerpo, más espacio para breakout `DRV2605L` (~18 × 18 × 4 mm). **Inf.**
- **Micro-switch SPDT `D37`:** alojamiento/soporte (~9 × 4 × 4 mm) adyacente al acceso USB-C dentro del compartimento de servicio estanco. **Inf.**

---

## 5. Siguientes pasos en el roadmap

1. **Fork CAD (`sculta`):** confirmar cotas físicas reales del puck GNSS, batería LiPo y botón IP67 (Ø12 vs Ø16 mm) y generar los `.stl`, vistas `.png` y planos `.svg` en `hardware/rev-a/cad/`.
2. **Firmware `FW0` (`docs/plan-firmware.md`):** crear fork de `meshtastic/firmware` (`v2.7.26.54e0d8d`), agregar submódulo `firmware/`, definir `rak4631_lorabeacon` con `BUTTON_PIN = 31` (`P0.31`) y compilar en CI.
3. **Firmware `FW1` + Servidor `P8b`:** implementar `scripts/configurar_nodo.py`, ejecutar pruebas `B-01`, `B-02` y `B-11` y conectar el gateway real por USB.
4. **Reemplazo de Presupuesto y BOM en Notion:** al cerrar el roadmap técnico, actualizar `Presupuesto y BOM` con las compras reales acordadas con Comandancia/oficialidad y registrar la decisión de carcasa 3D de entrenamiento en `Decisiones (Anexo F)`.
