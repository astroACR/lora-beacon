# Presupuesto de prototipado (LoRa Beacon)

Planilla editable con fórmulas (fuente principal): https://claude.ai/artifact/HM77QhHeYNyTrwANenDZCx (revisión 13, 29-11-2026)
Responde a la Especificación de Requerimientos (documento maestro, v0.2): https://claude.ai/artifact/7TfjRgabELhv2z3Sk7zFhD. Ante diferencias, manda el documento maestro.

Supuestos (28-11-2026): precios en CLP sin IVA; total = precio × (1 + IVA 19 %) × (1 + envío estimado 15 %). Ambos porcentajes se ajustan en la planilla (B1 y B2). Los precios en dólares se convierten a ~1.000 CLP/USD (dólar observado ~1.000 a mediados de noviembre de 2026). No incluye aranceles de importación (por verificar). La laptop del servidor local y sus cargadores ya existen en el puesto de mando, así que no se compran (29-11-2026).

Revisiones de hardware (D18, D23): Rev A = kit WisBlock con LiPo (ficha A.1); Rev B = base propia con los módulos WisBlock, energía LiFePO4 y DWM3001C, plataforma final de la tesis (ficha A.2); Rev C = PCB con los mismos chips (ficha A.3), trabajo futuro.

Nodo base (ficha A.1): kit WisBlock de AliExpress (tienda oficial RAK), variante "900MHz None" + "Base Board n Mods 3": RAK19007 + RAK4631 915 MHz + GNSS RAK12501 + acelerómetro RAK1904 + antena 2 dBi, $47.500 sin IVA. El mismo kit cumple los modos nodo e infraestructura (D10, D37).

| Etapa | Contenido | Estimado CLP | Fondo |
|---|---|---|---|
| 1. Ahora (Rev A) | 4 kits (3 wearables + 1 gateway), antena 5,8 dBi con conector N, RAKDAP1, LiPo, filamento; componentes de interfaz por cotizar | ~461.000 + componentes | Personal 500.000 |
| 2. Universidad (Rev A extendida y Rev B) | 5 kits (3 wearables + 2 repetidores), 2 antenas 5,8 dBi, 2 barómetros, PPK2, 2 DWM3001CDK, QM33120WDK1, tinySA Ultra+ y LiteVNA 64 (por verificar), LiFePO4 + cargador; por cotizar: base propia Rev B, interfaz, energía y montaje de repetidores, atenuador | ~2.048.000 + por cotizar | Universidad 2.000.000 |
| 3. Otros | Tablet del CI (opcional; Android que permita instalar una app a mano, D40), 4 nodos de carga con sus LiPo (D26); por cotizar: 6 cajas IP67 forestales (D25), ULTEM 9085 solo estructural, termocuplas | ~471.000 + por cotizar | Otros 500.000 |
| Fuera de la tesis | PCB propia Rev C (D23) | ~547.000 (no suma) | — |
| **Total** | | **~2.980.000; saldo ~+20.000 antes de lo por cotizar** | 3.000.000 |

Cambios del 29-11-2026 (resolución de conflictos con la ERS):
- 4 nodos de carga (kit básico RAK4631 sin GNSS, US$27,99 de lista) + 4 LiPo en la Etapa 3 (D22, D26): ~197.000. El saldo baja de +217.155 a +20.146.
- Caja comercial IP67 para el wearable forestal (D25), por cotizar. El ULTEM 9085 queda solo para la carcasa estructural (Clase II).
- Repetidor protegido dentro del carro en V1 (D29): la caja IP65 de su fila se necesita desde V2.
- Referencias a fichas renumeradas: la Rev C es ahora la ficha A.3.

Pendientes:
- Lo por cotizar (componentes de interfaz, base Rev B, cajas IP67, energía de repetidores, atenuador, ULTEM, termocuplas) ya no cabe en el saldo de ~20.000: hay que conseguir fondos adicionales o recortar. Lo más caro: QM33120WDK1 (~684.000) e instrumentos de RF (~506.000).
- La Etapa 2 supera el fondo universidad en ~48.000.
- En diciembre, preguntar al laboratorio si tiene analizador de espectro, VNA y medidor de consumo: si los tiene, se liberan ~628.000.
- La tienda de Qorvo muestra el DWM3001CDK a US$29,50 (29-11-2026); la planilla usa US$49 de Crowd Supply. Comparar con envío antes de comprar.
- Precios marcados "Por verificar" o "Por cotizar" deben confirmarse antes de postular a fondos.
