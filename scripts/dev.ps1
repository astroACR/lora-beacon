# Desarrollo: servidor local con recarga + Vite con recarga en caliente.
#
#   .\scripts\dev.ps1
#
# Abre la interfaz en http://localhost:5173 (Vite). Vite reenvía /api al servidor local,
# que escucha en el puerto de config/parametros.toml ([servidor].puerto).
# Ctrl+C detiene ambos.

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
if (-not (Test-Path "$raiz\web\node_modules")) {
    Push-Location "$raiz\web"; try { npm install } finally { Pop-Location }
}

$servidor = Start-Process -FilePath 'uv' -ArgumentList 'run', 'lora-beacon', '--recargar' `
    -WorkingDirectory "$raiz\server" -NoNewWindow -PassThru
try {
    Push-Location "$raiz\web"
    npm run dev
}
finally {
    Pop-Location
    # uv lanza python como proceso hijo: se cierra el árbol completo.
    if (-not $servidor.HasExited) { taskkill /PID $servidor.Id /T /F | Out-Null }
}
