# Handoff: PCB Rev B de LoRa Beacon (librería KiCad lista)

Actualizado: 04-12-2026. Ante cualquier diferencia manda la ERS Viva en Notion (https://app.notion.com/p/42c7541cea5981fdab49d326dbe65407; decisiones en `Decisiones (Anexo F)`, pendientes en `Pendientes y Validación GTO`). No cambies decisiones ni alcance sin preguntar. Español chileno con "tú". Marca la confianza: verificado, inferencia o por verificar.

## Versión de este diseño
- **Rev B (ficha A.2 de la ERS):** placa base propia que recibe los módulos WisBlock (RAK4631 en el slot Core; RAK12501, RAK1904 y RAK1902 en slots de sensores de 24 pines). Suma energía LiFePO4 3,6 V (BQ25170 + TPS63802 buck-boost a 3,3 V + MAX17260 como medidor) y UWB con DWM3001C. Es la plataforma final de la tesis (D23). Tarea T5.1, fase F6 (meses 8–10). Criterio de salida: 3 placas pasan las pruebas de F1.
- **No es la Rev C** (PCB con todos los chips integrados). La Rev C queda como trabajo futuro.
- Criterios de diseño: se definen en la ficha A.3 y la ficha A.2 (Rev B) los toma por referencia ("Aplican los criterios PCB-01, PCB-05, PCB-06, PCB-07 y PCB-08 de la ficha A.3"): PCB-01 (punto de prueba de 50 Ω para medir la potencia LoRa), PCB-05 (el MCU corta la alimentación del UWB y del GNSS), PCB-06 (batería por conteo de coulomb), PCB-07 (componentes de −40 a +85 °C), PCB-08 (puentes para medir corriente por riel y SWD para ambos MCU).

## Decisiones de componentes (29/30-11-2026)
- Buck-boost: TPS63802DLAR. Cargador: BQ25170DSGR.
- Medidor: **MAX17260SETD+T** (TDFN-14 de 3 × 3 mm, soldable con aire caliente). Reemplaza al MAX17260BEWL+T (WLP de 1,5 mm, solo reflujo). Las variantes B y S solo difieren en la dirección I²C: la S usa 0x6C (hoja de datos de ADI). Soporta LiFePO4.
- Antena LoRa: conector MHF4 (CONMHF4-SMD-G-T), para poder medir y ajustar con VNA.
- Antena BLE: chip Johanson 2450AT18B0100001E (número vigente del ex 2450AT18B100E).
- Batería: **JST PH de 2 pines (`D102`: decisión del autor, mantenido con protocolo de etiquetado obligatorio)**. En la placa base Rev B (`v2.0` comercial/título) se integran **`DRV2605L` (háptico) y sensor térmico SMD**, liberando los 3 slots WisBlock de sensores para GNSS, `LIS3DH` y barómetro. Ver los riesgos más abajo.
- USB: Molex 2130830005 (USB-C 2.0, IPX8, SMD en ángulo recto).
- Botón de mayday: pulsador genérico momentáneo (se descartó el slide lock).
- Selector de modo (**D37**, ya registrada en la ERS): switch genérico de 2 posiciones, **nodo** (wearable) e **infraestructura**. En infraestructura el equipo actúa como gateway mientras tenga conexión USB de datos con el servidor local, y como repetidor si no la tiene; la sola alimentación por USB no lo hace gateway (HW-INT-01, SW-INT-01, CAP-MODO).

## Riesgos aceptados y mitigaciones
- **Conector de batería PH de 2 pines:** es el mismo conector de la RAK19007 (JST PHR-2), cuyo cargador corta en 4,2 V. Una LiFePO4 (máximo 3,65 V) enchufada por error a un kit de la Rev A quedaría sobrecargada. Mitigación: etiquetar las baterías LiFePO4 y los equipos Rev B, y no mezclarlos con las baterías de la Rev A. Además, con 2 pines el NTC del BQ25170 (pin TS) no queda en la celda: mide la temperatura de la placa. Ponerlo junto al conector de batería.

## Librería KiCad (ya instalada)
Ruta: `C:\Users\diego\OneDrive\Documentos\KiCad\10.0\`
- `symbols\LoRaBeacon.kicad_sym`: TPS63802DLAR, BQ25170DSGR, MAX17260SETD, CONMHF4-SMD-G-T, 2130830005 (USB-C, con pin SHIELD), 2450AT18B0100001E, WisBlock_Core_Slot_40 (pinout estándar de RAK con nombres).
- `footprints\LoRaBeacon.pretty`: huellas de esas piezas (salvo el MAX17260SETD, que usa la oficial `Package_DFN_QFN:TDFN-14-1EP_3x3mm_P0.4mm_EP1.78x2.35mm`, basada en el plano Maxim T1433-2C), más WisBlock_Socket_F24_P0.4mm y WisBlock_Socket_F40_P0.4mm.
- `3dmodels\LoRaBeacon.3dshapes`: STEP ya alineados (TPS, BQ, MHF4, F24, F40).
- Los modelos 3D usan la variable **`${LORABEACON_3D}`**. Defínela una vez en KiCad: Preferencias → Configurar rutas → `LORABEACON_3D` = `C:\Users\diego\OneDrive\Documentos\KiCad\10.0\3dmodels\LoRaBeacon.3dshapes`.
- Registrar la librería (si aún no está): Preferencias → Gestionar librerías de símbolos y de huellas, con apodo exacto `LoRaBeacon`.
- Restos sin uso que se pueden borrar: `BGA9N40P3X3_144X146X69N.kicad_mod` (huella del MAX17260 WLP), `3dmodels\LoRaBeacon.3dshapes\MAX17260BEWL_T.step` y la carpeta `RAK_WisBlock.pretty` (macho del módulo).
- Formato KiCad 7 (KiCad 10 lo abre).

Piezas de la librería oficial de KiCad:
- Mayday: `Switch:SW_Push` + `Button_Switch_SMD:SW_Push_1TS009xxxx-xxxx-xxxx_6x6x5mm`
- Selector: `Switch:SW_SPDT` + `Button_Switch_SMD:SW_SPDT_PCM12`
- Slots de sensores: `Connector_Generic:Conn_02x12_Odd_Even` + `LoRaBeacon:WisBlock_Socket_F24_P0.4mm`
- Batería: `Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal`

Notas técnicas:
- La base lleva sockets **hembra** (RAK FBB04004-F24S1003K6M y F40S1003K6M, equivalentes a Panasonic A4S AXE5xx127). El A4S-40 de `RAK_WisBlock.pretty` es el macho del módulo y NO sirve para la base.
- Los sockets F24 y F40 se crearon desde el STEP de RAK y el catálogo Panasonic A4S (pads 0,23 × 0,90 mm, paso 0,40, patrón de 2,90 mm de ancho, lengüetas de retención sin número). La numeración es el espejo del macho de RAK (el macho va en B.Cu del módulo), verificada por código para los 40 pines. Por verificar con la hoja de datos e impresión a escala 1:1 antes de fabricar.
- El pinout del slot de 40 pines sale de la documentación Zephyr del RAK19007: por verificar contra la hoja de datos RAK19007. El pinout del slot de sensores de 24 pines varía por slot y la tabla encontrada tenía errores: usar el símbolo genérico y asignar las señales según la hoja de datos de RAK.
- USB-C de SnapEDA: en el esquemático hay que unir GND_2/3/4 con GND, VBUS_2/3/4 con VBUS y D+_2/D-_2 con D+/D-.
- BQ25170: las vías térmicas ya están unidas al pad 9 (EP).
- MAX17260SETD: el EP va conectado directo al pin GND (guía de layout de ADI). Los pines 2 a 5 son NC.
- DWM3001C: módulo de 27,1 × 19,13 mm con 48 pines castellated a paso de 1 mm (hoja de datos Qorvo, rev F). Es casi tan grande como la base RAK19007, así que va a definir el tamaño de la placa.

## Pendientes antes del layout
1. DWM3001C: falta su símbolo, su huella y su 3D (Qorvo los publica vía SamacSys).
2. Modelos 3D faltantes: USB-C Molex y antena Johanson.
3. Registrar en el Anexo F y en las fichas A.2/A.3 las decisiones de componentes de este documento (TPS63802, MAX17260SETD TDFN, MHF4, antena Johanson, USB-C Molex, JST PH 2 pines con su riesgo aceptado). La ficha A.3 todavía lista "elegir el buck-boost de 3,3 V" como pendiente. La D37 (modos) ya está registrada.
4. Confirmar en el esquemático del RAK4631 qué alimentan los pines VBAT del slot Core. Si el RAK4631 regula internamente desde VBAT, el TPS63802 solo alimenta el DWM3001C y los sensores, y cambia el bloque de energía.
5. Definir la asignación de slots: qué módulo va en cada slot de 24 pines (el GNSS necesita UART) y qué GPIO leen el selector, el mayday y el LED.
6. Comparar el pad expuesto de la huella TDFN oficial con el plano de paquete de la hoja de datos del MAX17260.

## Pasos a seguir
1. Esquemático por bloques:
   a) Energía: JST PH → BQ25170 (VSET para LiFePO4 3,6 V, NTC en TS junto al conector) → TPS63802 a 3,3 V (según el pendiente 4). MAX17260SETD con resistencia de sensado; EP a GND.
   b) Slot Core de 40 pines: VBAT, 3V3, USB_P/N, VBUS, RESET, BOOT0, I2C, SPI, UART, IO.
   c) Slots de sensores de 24 pines según la asignación del pendiente 5.
   d) USB-C con CC1/CC2 a GND por 5,1 kΩ (modo dispositivo), protección ESD y unión de pines duplicados. Las líneas de datos van al nRF52840 para que el firmware detecte la conexión de datos con el servidor local (SW-INT-01, D37).
   e) DWM3001C por UART o SPI, con alimentación cortable desde el MCU (PCB-05) y SWD propio (PCB-08).
   f) Mayday con pull-up y antirrebote, selector de 2 posiciones (nodo / infraestructura) a GPIO, LED de estado, puentes de medición de corriente por riel.
   g) RF: MHF4 para LoRa con punto de prueba de 50 Ω y red π de ajuste (PCB-01 y PCB-02). Antena BLE con red π y zona sin cobre según Johanson.
2. Correr ERC y revisar que todos los símbolos tengan huella de LoRaBeacon o de la librería oficial.
3. Layout: contorno según la caja IP67 forestal (D25, aún por elegir) y el tamaño del DWM3001C. Ubicar los slots con la geometría de la RAK19007 (STEP en `Escritorio\Footprints\stp files\3D_RAK19007.stp`). Líneas de 50 Ω coplanares y antenas en bordes opuestos (PCB-03).
4. Revisar en el visor 3D la alineación de los modelos y el ajuste en la caja.
5. DRC, impresión 1:1 de los sockets con piezas reales, y recién después pedir las placas.
