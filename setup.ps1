[CmdletBinding()]
param([switch]$SkipLabelStudio)

$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

if (!(Get-Command py -ErrorAction SilentlyContinue)) {
    throw 'Python launcher "py" was not found. Install 64-bit Python 3.10, then run this script again.'
}
& py -3.10 --version
if ($LASTEXITCODE -ne 0) { throw 'Python 3.10 is required.' }

function Install-Environment([string]$EnvironmentName, [string]$LockFile) {
    $environment = Join-Path $root $EnvironmentName
    $python = Join-Path $environment 'Scripts\python.exe'
    if (!(Test-Path -LiteralPath $python)) {
        & py -3.10 -m venv $environment
        if ($LASTEXITCODE -ne 0) { throw "Could not create $EnvironmentName" }
    }
    & $python -m pip install --disable-pip-version-check -r (Join-Path $root $LockFile)
    if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed for $EnvironmentName" }
    & $python -m pip check
    if ($LASTEXITCODE -ne 0) { throw "Dependency check failed for $EnvironmentName" }
}

Install-Environment '.venv-ocr' 'requirements-ocr.lock.txt'
if (!$SkipLabelStudio) { Install-Environment '.venv-labelstudio' 'requirements-labelstudio.lock.txt' }
Write-Host 'Setup complete. Run .\demo\run_batch.ps1 for OCR and .\start-label-studio.ps1 for Label Studio.'
