# Operación: el servidor local sirve la interfaz compilada (web/dist) y la API.
#
#   .\scripts\start.ps1              # compila la interfaz solo si falta web/dist
#   .\scripts\start.ps1 -Compilar    # la recompila siempre
#
# La laptop abre http://localhost:<puerto> (puerto en config/parametros.toml, [servidor].puerto).
# No pide nada a internet: las dependencias ya están instaladas y la interfaz va empaquetada.

param([switch]$Compilar)

$ErrorActionPreference = 'Stop'
$raiz = Split-Path -Parent $PSScriptRoot

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    # Una terminal abierta antes de instalar uv (por ejemplo, la de VS Code) no ve el PATH nuevo:
    # se relee del registro antes de rendirse.
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
                [Environment]::GetEnvironmentVariable('Path', 'User')
}
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw 'Falta uv. Instálalo con: winget install astral-sh.uv'
}

if ($Compilar -or -not (Test-Path "$raiz\web\dist\index.html")) {
    Push-Location "$raiz\web"
    try {
        if (-not (Test-Path 'node_modules')) { npm install }
        npm run build
        if ($LASTEXITCODE -ne 0) { throw 'Falló npm run build' }
    }
    finally { Pop-Location }
}

Push-Location "$raiz\server"
try { uv run lora-beacon }
finally { Pop-Location }
