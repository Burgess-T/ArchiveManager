$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$entryFile = Join-Path $projectRoot "ArchiveManager.py"
$exeName = "ArchiveManager"
$venvPython = Join-Path $projectRoot "venv\Scripts\python.exe"

if (Test-Path $venvPython) {
    $pythonExe = $venvPython
} else {
    $pythonExe = "python"
}

if (-not (Test-Path $entryFile)) {
    throw "Entry file not found: $entryFile"
}

Push-Location $projectRoot
try {
    Write-Host "[1/5] Checking PyInstaller..."
    & $pythonExe -m pip show pyinstaller *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "PyInstaller not found, installing..."
        & $pythonExe -m pip install --upgrade pyinstaller
        if ($LASTEXITCODE -ne 0) {
            throw "Failed to install PyInstaller"
        }
    }

    Write-Host "[2/5] Cleaning old artifacts..."
    Remove-Item -Path "build", "dist", "$exeName.spec", "$exeName.exe" -Recurse -Force -ErrorAction SilentlyContinue

    Write-Host "[3/5] Building EXE..."
    & $pythonExe -m PyInstaller --noconfirm --clean --onefile --windowed --name $exeName $entryFile
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller build failed"
    }

    $builtExe = Join-Path $projectRoot "dist\$exeName.exe"
    if (-not (Test-Path $builtExe)) {
        throw "Built EXE not found: $builtExe"
    }

    Write-Host "[4/5] Keeping only final EXE artifact..."
    Move-Item -Path $builtExe -Destination (Join-Path $projectRoot "$exeName.exe") -Force

    Write-Host "[5/5] Removing all non-EXE build artifacts..."
    Remove-Item -Path "build", "dist", "$exeName.spec" -Recurse -Force -ErrorAction SilentlyContinue

    $finalExe = Join-Path $projectRoot "$exeName.exe"
    Write-Host "Build complete: $finalExe"
}
finally {
    Pop-Location
}
