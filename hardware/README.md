# hardware/: Diseño Electrónico, Mecánico y BOM Versionado

Control de versiones de los archivos de hardware de **LoRa Beacon** (`Rev A` WisBlock y `Rev B` base propia). Las fichas maestras de plataforma (`Anexo A.1–A.3`) y el presupuesto consolidado viven en **Notion** (`LoRa Beacon — Centro de Proyecto`).

```text
hardware/
├── kicad-libs/           # Librerías KiCad del proyecto (símbolos, huellas, modelos STEP)
├── rev-a/                # Documentación de cableado, pines y montaje del kit WisBlock (V1)
└── rev-b/                # Plataforma final de tesis: base propia + LiFePO4 + DWM3001C (T5.1)
    ├── bom.csv           # mBOM estructurada con MPN, encapsulado, ciclo de vida y alternates
    ├── kicad/            # Esquemático (.kicad_sch) y PCB (.kicad_pcb) — por crear en T5.1
    ├── gerbers/          # Paquete de fabricación congelado por tag de revisión
    └── cad/              # Planos mecánicos y ajuste en carcasa IP67 / ULTEM
```

## Importar librerías KiCad locales al repositorio

Las librerías iniciales fueron instaladas en `C:\Users\diego\OneDrive\Documentos\KiCad\10.0\` (ver [docs/handoff-pcb-revb.md](../docs/handoff-pcb-revb.md)). Para traerlas bajo control de versiones y usar rutas relativas de proyecto (`${KIPRJMOD}`):

```powershell
.\scripts\importar_kicad_libs.ps1
```

Una vez importadas:
1. En KiCad, configura `${LORABEACON_3D}` apuntando a `<ruta_repo>\hardware\kicad-libs\3dmodels\LoRaBeacon.3dshapes` (o usa `${KIPRJMOD}/../kicad-libs/3dmodels/LoRaBeacon.3dshapes` dentro del proyecto `rev-b/kicad/`).
2. Elimina los restos sin uso indicados en `docs/handoff-pcb-revb.md` (`BGA9N40P3X3_144X146X69N.kicad_mod`, `MAX17260BEWL_T.step`, `RAK_WisBlock.pretty`).

## Documentos de ingeniería asociados
- Traspaso de diseño PCB Rev B: [docs/handoff-pcb-revb.md](../docs/handoff-pcb-revb.md)
- Análisis de modos de fallo (FMEA): [docs/hardware-fmea.md](../docs/hardware-fmea.md)
- Checklist de inspección en cuartel: [docs/operacion/checklist-hardware-cuartel.md](../docs/operacion/checklist-hardware-cuartel.md)
- Plantilla de reportes de ensayo (RF/VNA, térmico, autonomía, IP67): [docs/plantillas/reporte-ensayo-hw.md](../docs/plantillas/reporte-ensayo-hw.md)
