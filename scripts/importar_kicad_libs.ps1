# Copia las librerías locales de KiCad (LoRaBeacon) hacia hardware/kicad-libs/ para versionarlas en Git.
# Excluye explícitamente los archivos sin uso indicados en docs/handoff-pcb-revb.md.

param(
    [string]$Origen = "$env:USERPROFILE\OneDrive\Documentos\KiCad\10.0"
)

$ErrorActionPreference = "Stop"
$RaizRepo = Split-Path -Parent $PSScriptRoot
$Destino = Join-Path $RaizRepo "hardware\kicad-libs"

if (-not (Test-Path $Origen)) {
    Write-Error "No se encontró la carpeta de origen: $Origen"
    exit 1
}

New-Item -ItemType Directory -Force -Path (Join-Path $Destino "symbols") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Destino "footprints\LoRaBeacon.pretty") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $Destino "3dmodels\LoRaBeacon.3dshapes") | Out-Null

$Simbolo = Join-Path $Origen "symbols\LoRaBeacon.kicad_sym"
if (Test-Path $Simbolo) {
    Copy-Item $Simbolo (Join-Path $Destino "symbols\LoRaBeacon.kicad_sym") -Force
}

$Huellas = Join-Path $Origen "footprints\LoRaBeacon.pretty"
if (Test-Path $Huellas) {
    Get-ChildItem $Huellas -File | Where-Object { $_.Name -ne "BGA9N40P3X3_144X146X69N.kicad_mod" } | ForEach-Object {
        Copy-Item $_.FullName (Join-Path $Destino "footprints\LoRaBeacon.pretty\$($_.Name)") -Force
    }
}

$Modelos = Join-Path $Origen "3dmodels\LoRaBeacon.3dshapes"
if (Test-Path $Modelos) {
    Get-ChildItem $Modelos -File | Where-Object { $_.Name -ne "MAX17260BEWL_T.step" } | ForEach-Object {
        Copy-Item $_.FullName (Join-Path $Destino "3dmodels\LoRaBeacon.3dshapes\$($_.Name)") -Force
    }
}

Write-Host "OK: Librerías KiCad copiadas a $Destino"
