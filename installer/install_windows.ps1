#!/usr/bin/env pwsh
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONDONTWRITEBYTECODE = "1"

$ScriptPath = Join-Path $PSScriptRoot "install.py"

$PythonExe = $null
$ExtraFlag = $null
if (Get-Command python -ErrorAction SilentlyContinue) {
    & python -c "import sys; assert sys.version_info >= (3, 8)" 2>$null
    if ($LASTEXITCODE -eq 0) { $PythonExe = "python" }
}
if (-not $PythonExe -and (Get-Command py -ErrorAction SilentlyContinue)) {
    & py -3 -c "import sys; assert sys.version_info >= (3, 8)" 2>$null
    if ($LASTEXITCODE -eq 0) { $PythonExe = "py"; $ExtraFlag = "-3" }
}
if (-not $PythonExe -and (Get-Command python3 -ErrorAction SilentlyContinue)) {
    & python3 -c "import sys; assert sys.version_info >= (3, 8)" 2>$null
    if ($LASTEXITCODE -eq 0) { $PythonExe = "python3" }
}

if (-not $PythonExe) {
    Write-Error "Python 3.8+ not found in PATH. Please install Python 3.8+ first."
    exit 1
}

if ($ExtraFlag) {
    & $PythonExe $ExtraFlag -B $ScriptPath @args
} else {
    & $PythonExe -B $ScriptPath @args
}
exit $LASTEXITCODE
