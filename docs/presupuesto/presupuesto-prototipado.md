# Presupuesto de prototipado (LoRa Beacon)

Planilla editable con fórmulas (Claude Sheet): https://claude.ai/artifact/HM77QhHeYNyTrwANenDZCx
Exportación de su tabla (valores al 26-11-2026): [`presupuesto.csv`](presupuesto.csv)

**Supuestos (26-11-2026):** dólar ~1.000 CLP; factor IVA + envío 1,35 (IVA 19 % incluido en compras online al extranjero hasta US$500; arancel 6 % solo sobre US$500). En la planilla se ajustan en B1 y B2.

**Fuentes de fondos:** personal $500.000; fondo universidad $2.000.000; otros fondos $500.000. Total $3.000.000.

| Etapa | Contenido | Estimado CLP |
|---|---|---|
| 1. Ahora (fondo personal) | 4 kits WisBlock (RAK19007 + RAK4631) + 4 GNSS RAK12501 + 3 acelerómetros RAK1904, antena 915 MHz del gateway, programador RAKDAP1, 2 T1000-E, baterías LiPo, filamento PETG/ASA, kit laboratorio WisBlock (RAK19001) | ~508.086 |
| 2. Fondo universidad | 3 kits WisBlock más, 4 T1000-E (completa 6), 2 barómetros RAK1902, medidor PPK2, reserva PCB propia (5 armadas); kits UWB por cotizar | ~1.065.380 + UWB |
| 3. Otros fondos | Raspberry Pi 5, tablet del CI; ULTEM, termocuplas y LiFePO4 por cotizar | ~432.000 + por cotizar |
| **Total** | | **~2.005.466; saldo ~994.535 para lo por cotizar** |

Decisiones:
- Prototipo inicial: wearables + módulo de ingesta para georreferenciar en forestal.
- Plataforma de desarrollo: RAK WisBlock (nRF52840 + SX1262, mismos chips que la PCB final) en vez de más T1000-E. Kit compacto para forestal; RAK19001 (con UWB y barómetro) para estructural.
- GNSS: RAK12501 (Quectel L76K), probando una unidad antes de comprar todas.
- Recomendado (pendiente de confirmar): módulo RAK4630 en la PCB, DWM3001C como coprocesador UWB, laptop como host en Fase 2 y Raspberry Pi 5 en modo sombra.
- WisBlock solo admite LiPo 3,7–4,2 V; LiFePO4 queda para la PCB propia con cargador de 3,6 V.

Precios marcados "Por verificar" o "Por cotizar" deben confirmarse antes de postular a fondos.
