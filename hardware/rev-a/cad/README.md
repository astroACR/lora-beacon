# CAD 3D — Carcasa Watertight LoRa Beacon Rev A v4 (Exterior Blender + Núcleo 2 Pisos)

Diseño mecánico híbrido **Blender + Sculta** ([`lorabeacon_rev_a.sculta`](lorabeacon_rev_a.sculta)) que integra la piel exterior táctica de [`mockup_carcasa_blender.obj`](mockup_carcasa_blender.obj) (`81,59 × 113,92 × 32,68 mm`, esquinas con *bumpers*, flancos acanalados y 6× M3 en nueva disposición) sobre el núcleo *watertight* compacto de 2 pisos (`WT=ok NM=0` en los 27 sólidos, `0` hallazgos de *lint* y `0` colisiones), con cotas de PCB verificadas directamente desde el STEP oficial de `RAK19007`.

> [!WARNING]
> **Alcance (`D24` / `D25`):** esta carcasa impresa en 3D es válida **únicamente para entrenamientos V1 Forestal sin fuego real**. Para modo sombra en incidentes reales o exposición a fuego real/estructural rige `D25` (caja comercial IP67 de policarbonato/nylon en forestal y ULTEM 9085 en estructural).

---

## 1. Arquitectura v4 — Exterior Blender + 2 Pisos Internos Adaptados

- **Exterior táctico fiel al mockup Blender:** cubeta + tapa de **`81,59 × 113,92 × 32,68 mm`** (`exterior_mockup.stl` extraído y validado *watertight* desde [`mockup_carcasa_blender.obj`](mockup_carcasa_blender.obj)) con *bumpers* en las 4 esquinas, cintura acanalada en ambos flancos y **6× tornillos M3 avellanados al ras** reubicados según el mockup en `(±28,17, ±44,17)` y `(±27,46, 0,00)`.
- **Cavidad estanca interior adaptada (`41,0 × 91,0 × 25,68 mm`):** canal O-ring silicona `Ø2,0 mm` (`2,4 × 1,5 mm`) trazado 100 % por dentro del anillo de 6 tornillos M3 (`>= 1,16 mm` de pared sólida entre ranura e insertos).
- **Piso trasero (`Z = 2,8 .. 13,8 mm`, `11,0 mm` libres):** bahía abierta detrás de `bandeja_pcb` sostenida por 4 repisas angulares mínimas en los extremos `Y`, compatible con la LiPo `103450` actual (`34 × 50 × 10 mm`) o celdas mayores (`~39 × 56 × 10,6 mm` o `35 × 66 × 10,6 mm`). Motor **ERM (`Ø10 × 2,7 mm`)** en bolsillo superior derecho (`Y = 38,0 mm`).
- **Piso frontal (`Z = 13,8 .. 28,6 mm`):** `bandeja_pcb` removible (`1,8 mm` + bolsillo local `0,9 mm` bajo `RAK12501`/`RAK1904` + 4 postes M2.5 asimétricos), apilando **`RAK19007` + `RAK4631` + `RAK1901`** al centro y **`DRV2605L`** (`18 × 18 mm`) arriba a la derecha (`(7,5, 30,0)`).
- **Tapa frontal despejada + *light-pipe* cuadrado:** panel frontal rebajado (`42 × 68 × 1,0 mm`) reservado para futuro display OLED, más ducto cuadrado **`3,2 × 3,2 mm`** en la esquina inferior izquierda alineado a `LED1`/`LED2`.
- **Botón Mayday (`-X`, mirando de frente):** pulsador IP65/IP67 Ø16 mm cuerpo corto en el flanco izquierdo (`Y = +26,5 mm, Z = 15,5 mm`) con guarda perimetral anti-disparo (`FMEA-04`, `6,0 mm` de altura) cuyo cuerpo trasero queda completamente fuera de la PCB y batería (`>= 2,3 mm` de holgura).
- **Borde superior (`+Y`):** **1 antena externa** LoRa 915 MHz (pasamuros SMA *D-hole* Ø6,5 mm) a la izquierda (`X = -13,0`) y **prensaestopas PG7** (Ø12,5 mm) a la derecha (`X = +13,0`) para el cable del puck GNSS remoto, con tuercas embutidas dentro de la pared superior; antena BLE adhesiva pegada en la pared interna derecha.
- **Bahía de servicio inferior embutida al ras (`-Y`):** `tapa_servicio` (`47,2 × 16,2 × 3,6 mm`) con O-ring Ø2,0 mm, 2× insertos M3 ciegos y acceso a **USB-C**, **`RESET`** y micro-switch **`D37`** grabado **`NODO | INFRA`**.

---

## 2. Archivos generados

### Modelos imprimibles y referencia Blender (unidades en `mm`)
- [`cuerpo.stl`](cuerpo.stl) — Cubeta principal monolítica con exterior Blender (`86,13 × 113,92 × 33,90 mm` incl. guarda Mayday y pad trasero).
- [`tapa_frontal.stl`](tapa_frontal.stl) — Tapa frontal Blender con rebaje para display, 6× M3 avellanados y *light-pipe* cuadrado `3,2 × 3,2 mm`.
- [`tapa_servicio.stl`](tapa_servicio.stl) — Tapa inferior de servicio embutida al ras (`47,2 × 16,2 × 3,6 mm`).
- [`bandeja_pcb.stl`](bandeja_pcb.stl) — Bandeja interna desmontable (`39,8 × 82,5 mm`) con 4 postes M2.5 asimétricos (`RAK19007`), bolsillo sensores inferiores y cuna `DRV2605L`.
- [`clip_trasero.stl`](clip_trasero.stl) — Clip trasero modular atornillable provisorio (`4,8 mm` de luz, desmontable).
- [`exterior_mockup.stl`](exterior_mockup.stl) · [`mockup_carcasa_blender.obj`](mockup_carcasa_blender.obj) — Envolvente exterior limpia (*watertight*) y archivo fuente Blender de referencia.
- [`ensamble_completo.stl`](ensamble_completo.stl) · [`ensamble_completo.glb`](ensamble_completo.glb) — Ensamble mecánico de referencia (5 piezas).

### Ensamble completo con electrónica (`RAK19007` + módulos + periféricos)
- [`ensamble_con_electronica.sculta`](ensamble_con_electronica.sculta) · [`ensamble_con_electronica.glb`](ensamble_con_electronica.glb) · [`ensamble_con_electronica.step`](ensamble_con_electronica.step) — Ensamble completo de **27 sólidos** con tapa frontal translúcida y todos los componentes dimensionales.
- [`lorabeacon_rev_a.FCStd`](lorabeacon_rev_a.FCStd) — Proyecto nativo **FreeCAD** (`Carcasa/` + `Electronica/` con los 27 sólidos B-Rep importados desde [`step/`](step/)).
- [`ensamble_con_electronica_4vistas.png`](ensamble_con_electronica_4vistas.png) · [`explosionado_con_electronica_4vistas.png`](explosionado_con_electronica_4vistas.png) — Vistas ortográficas/isométricas armada y en explosión con electrónica.

### Vistas y planos mecánicos
- [`ensamble_4vistas.png`](ensamble_4vistas.png) · [`explosionado_4vistas.png`](explosionado_4vistas.png) — Renders de 4 vistas de la carcasa armada y en explosión.
- Planos acotados SVG: [`plano_ensamble.svg`](plano_ensamble.svg), [`plano_cuerpo.svg`](plano_cuerpo.svg), [`plano_tapa_frontal.svg`](plano_tapa_frontal.svg), [`plano_tapa_servicio.svg`](plano_tapa_servicio.svg), [`plano_bandeja_pcb.svg`](plano_bandeja_pcb.svg), [`plano_clip_trasero.svg`](plano_clip_trasero.svg).

---

## 3. Recomendación de impresión FDM y BOM mecánico

- **Impresión:** ASA o PETG oscuro mate, ≥ 5 perímetros (paredes 100 % sólidas), altura de capa `0,16–0,20 mm`, relleno ≥ 35 % gyroid. `cuerpo` imprime con la cara trasera abajo; `clip_trasero` imprime de canto para que las capas sigan el brazo flexible.
- **Ferretería:** 10× insertos térmicos M3 (`Ø4,6 × 5,7 mm`), 10× tornillos M3×8 mm inox., 4× insertos/tornillos M2.5, ~310 mm cordón silicona Ø2,0 mm (O-ring principal) + ~105 mm (servicio), 1× prensaestopas PG7, 1× pigtail IPEX→SMA hembra (*D-hole* Ø6,5 mm), 1× pulsador metálico momentáneo Ø16 mm cuerpo corto, varilla acrílica/PETG transparente `3,0 × 3,0 mm` sellada con resina y espuma/EVA amortiguadora en bahía LiPo según celda instalada.
